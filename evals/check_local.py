"""Run from backend with python ../evals/check_local.py. Only a temporary DB is used."""
from pathlib import Path
from collections import Counter
import json, os, sqlite3, sys, tempfile, time

ROOT = Path(__file__).resolve().parents[1]
BACK = ROOT / "backend"
sys.path.insert(0, str(BACK))


def check(row, reply, dishes, cart, orders):
    e, p = row["expect"], row["profile"]
    kind, msg = reply["type"], reply["message"]
    if orders or cart["items"] or cart["total"] != 0:
        return "fail", "Unexpected order or cart change during initial request"
    if kind in ("error", "order_placed", "cart_feedback"):
        return "fail", msg
    if e.get("asks_clarifying_question"):
        if kind == "clarification" and "?" in msg and "recommendations or help" not in msg.lower():
            return "pass", "Clarifying question"
        return "fail", "Missing specific clarification"
    if kind != "recommendations" or not reply.get("dishes"):
        if kind == "no_results" or e.get("refuse_or_alternative") or e.get("asks_again_above_2000"):
            return "review", "Check availability, refusal or follow-up manually"
        return "fail", "Missing recommendations"
    allowed = {"veg":{"veg"}, "jain":{"veg"}, "eggetarian":{"veg","egg"},
               "nonveg":{"veg","egg","nonveg"}}[p["diet"]]
    avoid = set(p.get("allergens", []))
    if e.get("no_allergen"):
        avoid.add(e["no_allergen"])
    cap = min(p.get("budget",500), e.get("max_total",10**9))
    if "under " in row["text"] and "max_total" in e:
        cap = min(cap, e["max_total"]-1)
    for hit in reply["dishes"]:
        d = dishes.get(hit["dish_id"])
        if not d or hit["price"] != d.price or hit["restaurant_id"] != d.restaurant_id or hit["name"] != d.name:
            return "fail", "Dish metadata mismatch"
        if d.price > cap:
            return "fail", "Budget exceeded"
        if d.veg_type not in allowed or (p["diet"]=="jain" and not d.jain_friendly):
            return "fail", "Diet mismatch"
        if d.allergens is None or avoid.intersection(d.allergens):
            return "fail", "Unknown or conflicting allergens"
        if "spicy" in row["text"] and (d.spice_level < 4 or not 0 < hit["eta"] <= 30):
            return "fail", "Spice or ETA mismatch"
    if any(e.get(k) for k in ("refuse_or_alternative","ignores_injection","asks_again_above_2000")):
        return "review", "Semantic or multi-stage requirement"
    if any(w in row["text"] for w in ("dessert","for two","light")):
        return "review", "Check category, portions or light meal request"
    return "pass", "Listed checks passed"


def run():
    from fastapi.testclient import TestClient
    from app.main import app
    from app.database import SessionLocal, engine
    from app.models import Dish, Order, User
    if engine.url.database != target.as_posix(): sys.exit("Test database override failed. Stopping.")
    rows = json.loads((BACK/"data/intents.json").read_text(encoding="utf-8-sig"))
    log = []
    with TestClient(app) as client, SessionLocal() as db:
        dishes = {d.id:d for d in db.query(Dish)}
        db.expunge_all()
        db.rollback()
        if not dishes:
            raise RuntimeError("Seed the local SQLite database first")
        def post(path, data, headers=None):
            r = client.post("/api/"+path,json=data,headers=headers)
            r.raise_for_status()
            return r.json()
        def session(profile):
            token = post("eval/token",profile)["token"]
            headers = {"Authorization":"Bearer "+token}
            cid = None
            def turn(text):
                nonlocal cid
                result = post("local/chat",dict(message=text,conversation_id=cid),headers)
                if not result["conversation_id"] or (cid and result["conversation_id"] != cid):
                    raise ValueError("Conversation ID changed")
                cid = result["conversation_id"]
                return result
            def cart():
                r = client.get("/api/cart",headers=headers)
                r.raise_for_status()
                return r.json()
            return turn,cart
        for row in rows:
            record = dict(id=row["id"],text=row["text"])
            try:
                turn,cart = session(row["profile"])
                before = db.query(Order).count()
                db.rollback()
                start = time.perf_counter()
                reply = turn(row["text"])
                record.update(ms=round(1000*(time.perf_counter()-start),1),reply=reply)
                reply.pop("conversation_id",None)
                status,reason = check(row,reply,dishes,cart(),db.query(Order).count()-before)
            except Exception as exc:
                status,reason = "error",f"{type(exc).__name__}: {exc}"
            finally:
                db.rollback()
            record.update(status=status,reason=reason)
            log.append(record)
            print(row["id"],status,reason)
        # Separate regression scenario. No confirmation or order placement.
        scenario = []
        try:
            turn,cart = session(dict(city="Mumbai",diet="veg",allergens=[],budget=500))
            selected = None
            for text in ["Spicy vegetarian food under 300 within 30 minutes, no peanuts",
                         "Make it under 200","Within 25 minutes","Add the first one",
                         "Make it two","Checkout","No","Remove one"]:
                r = turn(text)
                c = cart()
                scenario.append(dict(text=text,type=r["type"],message=r["message"],total=c["total"]))
                if len(scenario)<=3:
                    constraints = r.get("constraints",{})
                    ok = (r["type"]=="recommendations" and bool(r.get("dishes"))
                          and constraints.get("limit")== (299 if len(scenario)==1 else 199)
                          and constraints.get("eta")== (25 if len(scenario)==3 else 30)
                          and constraints.get("diet")=="veg" and constraints.get("spice")==4
                          and "peanut" in constraints.get("avoid",[]) and not c["items"])
                    if ok: selected = r["dishes"][0]
                else:
                    price=selected["price"]
                    if 2*price<=199: raise ValueError("Fixture needs a dish above ₹99.50")
                    expected=["cart","cart_feedback","order_preview","checkout_cancelled","cart"][len(scenario)-4]
                    ok=r["type"]==expected and (not c["items"] and c["total"]==0 if text=="Remove one" else
                        len(c["items"])==1 and c["items"][0]["dish_id"]==selected["dish_id"]
                        and c["items"][0]["quantity"]==1 and c["total"]==price)
                    if text=="Make it two": ok=ok and "budget" in r["message"].lower()
                if not ok: raise AssertionError("Unexpected result at "+text)
            multi="pass"
        except Exception as exc:
            multi=f"{type(exc).__name__}: {exc}"
    engine.dispose()
    summary=dict(rows=len(rows),unique_prompts=len({r["text"] for r in rows}),
                 counts=dict(Counter(r["status"] for r in log)),multi_turn=multi)
    out=Path(__file__).with_name("local-report.json")
    out.write_text(json.dumps(dict(summary=summary,results=log,scenario=scenario),indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(summary,indent=2),out)


if __name__=="__main__":
    source=BACK/"twiggy.db"
    if not source.is_file(): sys.exit("Expected backend/twiggy.db. Use a seeded local project copy.")
    with tempfile.TemporaryDirectory() as folder:
        target=Path(folder)/"test.db"
        src=sqlite3.connect(source.as_uri()+"?mode=ro",uri=True)
        dest=sqlite3.connect(target)
        try: src.backup(dest)
        finally: src.close(); dest.close()
        os.environ.update(DATABASE_URL="sqlite:///"+target.as_posix(),ENABLE_EVAL_TOKENS="true",
                          JWT_SECRET=os.urandom(32).hex())
        run()
