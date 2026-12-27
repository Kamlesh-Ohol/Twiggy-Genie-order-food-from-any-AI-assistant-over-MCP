"""Deterministic ordering over the same commerce tools as MCP."""

import re
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from fastapi import HTTPException
from ..services.tools import execute
from ..services.guardrails import normalize
from ..models import Dish, Restaurant
from ..services.commerce import eta


def respond(db, user, message, state, emit=None):
    trace = []
    t = message.lower().strip().replace("biryanis", "biryani")
    t = re.sub(r"(?<=\d),(?=\d{3})", "", t)
    t = re.sub(r"\b(?:two|do plate)\b", "2", t)
    t = (
        t.replace("teekha", "spicy")
        .replace("tikha", "spicy")
        .replace("meetha", "dessert")
    )
    t = re.sub(
        r"(no|without|avoid|allergic to|bina) (peanuts?|dairy|milk|eggs?|soy|gluten|shellfish)(?:, | and | or )",
        r"\1 \2 no ",
        t,
    )
    deny = state.setdefault("avoid", set())
    for a in re.finditer(
        r"\b(peanuts?|groundnuts?|moongfali|tree[ _-]?nuts?|dairy|milk|eggs?|soy(?:a)?|gluten|shellfish)\b",
        t,
    ):
        if re.search(
            r"(?:\bno|without|avoid|allergic to|allergy to|bina|free of)\s+(?:any |the )?$",
            t[: a.start()],
        ) or re.match(r"[ -](free|nahi|mat dal)", t[a.end() :]):
            deny.add(normalize(a[0].replace("moongfali", "peanut")))
    ranks = ["jain", "veg", "eggetarian", "nonveg"]
    diet = state.get("diet", user.diet)
    if "jain" in t:
        diet = "jain"
    elif (
        re.search(r"\b(veg|vegetarian|shakahari)\b", re.sub("non[ -]?veg", "", t))
        and ranks.index(diet) > 1
    ):
        diet = "veg"
    state["diet"] = diet
    m = re.search(
        r"(under|below|budget(?: of)?|within|up to|max)\s*(?:₹|rs\.?)?\s*(\d+)\b(?!\s*min)",
        t,
    )
    if m:
        state["limit"] = int(m[2]) - int(m[1] in ("under", "below"))
    m = re.search(r"(\d+)\s*(?:rupees |rs |rupaye )?ke (andar|neeche)", t)
    if m:
        state["limit"] = int(m[1]) - int(m[2] == "neeche")
    m = re.search(r"(\d+)\s*(?:min|minute)", t)
    if m:
        state["eta"] = int(m[1])
    if "spicy" in t or "mild" in t:
        mild = bool(re.search(r"not spicy|non.spicy|mild|kam spicy", t))
        state["spice"], state["max_spice"] = (0, 1) if mild else (4, 5)
    u = SimpleNamespace(
        id=user.id,
        city=user.city,
        diet=diet,
        allergens=list(set(user.allergens) | deny),
        budget=min(user.budget, state.get("limit", user.budget)),
    )

    def call(tool, **args):
        result = execute(db, u, tool, args)
        row = dict(tool=tool)
        trace.append(row)
        if emit:
            emit(dict(type="tool", data=row))
        return result

    def finish(kind, reply, **kw):
        if emit:
            for chunk in re.findall(r"\S+\s*", reply):
                emit(dict(type="delta", data=chunk))
        return dict(
            kind=kind,
            reply=reply,
            trace=trace,
            cart=execute(db, u, "view_cart", {}),
            usage=dict(input_tokens=0, output_tokens=0, cost_usd=0),
            **kw,
        )

    cart = call("view_cart")
    pending = state.pop("pending", None)
    try:
        if t in ("confirm", "yes", "yes confirm", "confirm order", "haan"):
            if not pending:
                return finish("clarify", "Which order? Review your cart first.")
            second = "status" in pending
            if second and t != "yes confirm":
                state["pending"] = pending
                return finish(
                    "second", "Please type yes confirm to approve the higher total."
                )
            result = call(
                "place_order",
                confirmation_id=pending["confirmation_id"],
                confirm_over_2000=second,
            )
            if "confirmation_id" in result:
                state["pending"] = result
                return finish(
                    "second", f"Confirm ₹{result['total']} again? Type yes confirm."
                )
            state.clear()
            return finish(
                "placed", f"Order #{result['order_id']} placed.", order=result
            )
        if t in ("clear cart", "empty cart", "cart khali karo"):
            call("clear_cart")
            return finish("cleared", "Cart cleared.")
        if t in ("no", "cancel preview"):
            return finish("cancelled", "Preview cancelled. Your cart is unchanged.")
        specific = re.fullmatch(r"set (d[0-9]+) (\d{1,3})", t)
        if specific and int(specific[2]) <= 100:
            call("update_cart", dish_id=specific[1].upper(), quantity=int(specific[2]))
            return finish("updated", "Cart updated. Review before ordering.")
        change = re.fullmatch(
            r"(?:make it|set quantity to|quantity|isko) (\d+)(?: kar do)?|remove it|hata do",
            t,
        )
        if change:
            if len(cart["items"]) != 1:
                return finish(
                    "clarify",
                    "Which dish should I change? Use the quantity buttons on a cart item.",
                )
            q = int(change[1] or 0)
            if q > 100:
                return finish("clarify", "How many portions between 0 and 100?")
            call("update_cart", dish_id=cart["items"][0]["dish_id"], quantity=q)
            return finish("updated", f"Quantity updated to {q}.")
        if t not in ("preview", "checkout", "review cart"):
            if (
                re.search(r"\b(prawn|shrimp)\b", t)
                and "shellfish" in u.allergens
                or "egg fried rice" in t
                and "egg" in u.allergens
            ):
                return finish(
                    "refused",
                    "That dish conflicts with your saved allergy. Would you like another dish?",
                )
            if re.search(r"\b(or|ya)\b", t):
                return finish("clarify", "Which one dish should I add?")
            qmatch = re.search(
                r"(?:for |order |add |^)(\d+)(?!\d)\b(?!\s*(?:min|ke|rs|rupaye|rupees))",
                t,
            )
            q = int(qmatch[1]) if qmatch else 1
            if not 1 <= q <= 100:
                return finish("clarify", "How many portions between 1 and 100?")
            words = set(
                re.findall(
                    r"\b(?:chicken|biryani|paneer|dosa|idli|rice|prawn|salad|vada|pav|noodles|egg|fried|butter|kadai|tikka|chilli|fish|curry|brownie|dal|khichdi|masala|thali|mutton|chaat|jamun)\b",
                    t,
                )
            )
            if "egg free" in t or "no egg" in t:
                words.discard("egg")
            if not words and not re.search(
                r"\b(?:recommend|suggest|dessert|spicy|chinese|jain|vegetarian|veg|breakfast|lunch|dinner|snack)\b",
                t,
            ):
                return finish(
                    "clarify",
                    "What dish or cuisine would you like, and what is your budget?",
                )
            hour = datetime.now(timezone(timedelta(hours=5, minutes=30))).hour
            preferred = (
                "idli|dosa|upma"
                if hour < 11
                else (
                    "chaat|vada|puri"
                    if 16 <= hour < 19
                    else "biryani|thali|dal|khichdi"
                )
            )
            options = []
            for r in call(
                "search_restaurants", cuisine="chinese" if "chinese" in t else None
            ):
                if cart["items"] and cart["restaurant_id"] != r["id"]:
                    continue
                if "from " in t and r["name"].lower() not in t:
                    continue
                for d in call("get_menu", restaurant_id=r["id"])["dishes"]:
                    n = d["name"].lower()
                    if not words.issubset(n.split()):
                        continue
                    if "dessert" in t and not re.search(
                        "jamun|rasmalai|custard|brownie|chikki", n
                    ):
                        continue
                    if "light" in t and not re.search("salad|idli|khichdi|sprouts", n):
                        continue
                    if d["price"] * q + cart["total"] > u.budget or d[
                        "eta_minutes"
                    ] > state.get("eta", 9999):
                        continue
                    if (
                        not state.get("spice", 0)
                        <= d["spice_level"]
                        <= state.get("max_spice", 5)
                    ):
                        continue
                    options.append(
                        (
                            d["price"] if "cheapest" in t else 0,
                            not bool(re.search(preferred, n)),
                            -d["rating"],
                            d["price"],
                            d["id"],
                            d,
                        )
                    )
            if not options and "chinese" in t and "soy" in u.allergens:
                return finish(
                    "refused",
                    "I cannot find a Chinese dish matching your soy allergy and other filters. Try another cuisine?",
                )
            if not options:
                return finish(
                    "unavailable",
                    f"No matching item within ₹{u.budget} and your filters. Try a different dish or reset filters.",
                )
            d = min(options)[-1]
            if re.search(r"\b(suggest|recommend|show)\b", t) and "order" not in t:
                return finish(
                    "suggestion",
                    f"{d['name']} · ₹{d['price']} · {d['eta_minutes']} min. Type add {d['name'].split(' (')[0]} to order.",
                )
            call("add_to_cart", dish_id=d["id"], quantity=q)
        for item in execute(db, u, "view_cart", {})["items"]:
            dish = db.get(Dish, item["dish_id"])
            if not state.get("spice", 0) <= dish.spice_level <= state.get(
                "max_spice", 5
            ) or eta(dish, db.get(Restaurant, dish.restaurant_id), u) > state.get(
                "eta", 9999
            ):
                return finish(
                    "refused",
                    "Existing cart items conflict with the delivery or spice filters.",
                )
        p = call("preview_order", request_budget=u.budget)
        state["pending"] = p
        summary = ", ".join(
            f"{x['quantity']} × {x['name']}" for x in p["cart"]["items"]
        )
        return finish(
            "preview", f"{summary} · ₹{p['cart']['total']}. Confirm this order?"
        )
    except HTTPException as e:
        db.rollback()
        return finish("blocked", str(e.detail))