"""Local menu search. Search and get_menu enforce the authenticated profile."""
from .constraints import extract_constraints
from ..services.tools import execute
from ..services.guardrails import normalize

# Explicit classifications for the bundled menu. Light is a heuristic.
GROUPS = {
    "dessert": {"fruit custard", "chocolate brownie", "gulab jamun", "rasmalai", "peanut chikki"},
    "light": {"quinoa salad", "sprouts chaat", "paneer tikka salad", "idli sambar", "millet khichdi"},
}
# Restaurant tags alone are insufficient for mixed menus.
CHINESE = {"veg hakka noodles", "veg manchurian", "schezwan fried rice",
           "egg fried rice", "chilli paneer", "kung pao chicken"}
KNOWN = {"prawn curry": {"shellfish"}, "egg fried rice": {"egg","soy"},
         "peanut chikki": {"peanut"}, "egg biryani": {"egg"}}


def recommend(db, user, message, memory=None):
    new = extract_constraints(message)
    if memory is not None:
        memory.save_recommendations([])
        # A new subject replaces the previous dish and portion count.
        if any(k in new for k in ("dish","category","restaurant","cuisine","alternatives")):
            for key in ("dish","category","restaurant","cuisine","alternatives"):
                memory.constraints.pop(key, None)
            if not new.get("alternatives"):
                memory.constraints.pop("quantity", None)
        c = memory.update_constraints(message)
    else:
        c = new
    qty = c.get("quantity",1)
    limit = min(user.budget,c.get("limit",user.budget))
    if not 1 <= qty <= 100 or limit < qty or c.get("eta",1)<1:
        return []
    avoid = {normalize(x) for x in [*(user.allergens or []),*c.get("avoid",[])]}
    diet = c.get("diet")
    filters = dict(max_price=limit//qty, min_spice=c.get("spice"),
                   max_eta=c.get("eta"), veg_only=diet in ("veg","jain"), cuisine=c.get("cuisine"))
    hits = []
    for r in execute(db,user,"search_restaurants",filters):
        if c.get("restaurant") and r["name"].casefold()!=c["restaurant"].casefold():
            continue
        if c.get("cuisine") and r["cuisine"].casefold()!=c["cuisine"].casefold():
            continue
        menu = execute(db,user,"get_menu",{"restaurant_id":r["id"]})
        for d in menu["dishes"]:
            name = d["name"].split(" (")[0].casefold()
            if c.get("dish","") not in name:
                continue
            if c.get("category") and name not in GROUPS[c["category"]]:
                continue
            if c.get("cuisine")=="Chinese" and name not in CHINESE:
                continue
            total = qty*d["price"]
            if total>limit or d["eta_minutes"]>c.get("eta",float("inf")):
                continue
            if not c.get("spice",0)<=d["spice_level"]<=c.get("max_spice",5):
                continue
            if diet in ("veg","jain") and d["veg_type"]!="veg":
                continue
            if diet=="jain" and not d["jain_friendly"]:
                continue
            if diet=="nonveg" and d["veg_type"]!="nonveg":
                continue
            if d["allergens"] is None or avoid & ({normalize(a) for a in d["allergens"]}|KNOWN.get(name,set())):
                continue
            hits.append(dict(dish_id=d["id"],name=d["name"],restaurant=r["name"],
                             restaurant_id=r["id"],cuisine=r["cuisine"],price=d["price"],
                             quantity=qty,total_price=total,eta=d["eta_minutes"],
                             rating=d["rating"],spice=d["spice_level"]))
    hits.sort(key=lambda x:(-x["rating"],x["eta"],x["total_price"],x["dish_id"]))
    if memory is not None:
        memory.save_recommendations(hits[:5])
    return hits[:5]


def search_reply(db,user,text,memory):
    dishes = recommend(db,user,text,memory)
    c = memory.constraints.copy()
    if dishes:
        n=len(dishes)
        msg=f"I found {n} matching "+("dish." if n==1 else "dishes.")
        if c.get("quantity",1)>1:
            msg+=f" Each choice adds {c['quantity']} portions. Totals include all portions."
        return dict(type="recommendations",message=msg,dishes=dishes,constraints=c)
    dish=c.get("dish","")
    avoid={normalize(x) for x in [*(user.allergens or []),*c.get("avoid",[])]}
    conflict = KNOWN.get(dish,set()) & avoid
    if conflict:
        msg=f"I excluded {dish} because the menu lists {', '.join(sorted(conflict))}. Say 'show alternatives' to search with the same exclusions."
    elif not 1<=c.get("quantity",1)<=100:
        msg="Choose between 1 and 100 portions."
    else:
        subject=dish or c.get("category") or c.get("cuisine") or "food"
        where=" at "+c["restaurant"] if c.get("restaurant") else ""
        cap=min(user.budget,c.get("limit",user.budget))
        msg=f"No match for {subject}{where} in {user.city} within ₹{cap} for the requested quantity and filters. Try a different dish?"
    return dict(type="no_results",message=msg,constraints=c)
