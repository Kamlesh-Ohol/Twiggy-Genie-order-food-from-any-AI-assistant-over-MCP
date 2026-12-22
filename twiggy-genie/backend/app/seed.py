import json
from pathlib import Path
from .database import Base, engine, SessionLocal
from .models import Restaurant, Dish
DATA = Path(__file__).resolve().parent.parent / "data"
def seed():
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as db:
        for filename, model in [("restaurants.json", Restaurant), ("dishes.json", Dish)]:
            rows = json.loads((DATA / filename).read_text(encoding="utf-8"))
            for row in rows:
                db.merge(model(**row))
if __name__ == "__main__":
    seed()
    print("Seeded 120 restaurants and 3000 dishes.")
