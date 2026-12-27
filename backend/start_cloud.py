"""Single-process cloud entry point. Run from backend/."""
import os
from pathlib import Path
import uvicorn

def build():
    env = os.environ
    env["ENABLE_EVAL_TOKENS"] = "false"
    secret = env.get("JWT_SECRET", "").strip()
    if len(secret) < 32 or secret.startswith("replace_with"):
        raise RuntimeError("Provide a randomly generated JWT_SECRET.")
    url = env.get("DATABASE_URL", "").strip()
    if not url:
        raise RuntimeError("Set DATABASE_URL to the hosted database connection string.")
    if url.startswith(("postgres://", "postgresql://")):
        url = "postgresql+psycopg://" + url.split("://",1)[1]
    env["DATABASE_URL"] = url
    host = env.get("RENDER_EXTERNAL_HOSTNAME") or env.get("PUBLIC_HOST")
    if host:
        env["PUBLIC_HOST"] = host
    from app.main import app, mcp
    from app.database import Base, engine, SessionLocal
    from app.models import Restaurant, Dish
    from app.seed import seed
    if not (Path(__file__).resolve().parents[1]/"frontend/index.html").is_file():
        raise RuntimeError("Missing frontend/index.html")
    if host:
        guard = mcp.settings.transport_security
        if guard is None or not guard.enable_dns_rebinding_protection:
            raise RuntimeError("Enable FastMCP transport security before exposing the service.")
        for key, value in (("allowed_hosts",host),("allowed_origins","https://"+host)):
            allowed = getattr(guard,key)
            if value not in allowed:
                allowed.append(value)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        empty = db.query(Restaurant).first() is None and db.query(Dish).first() is None
    if empty:
        seed()
    with SessionLocal() as db:
        if not db.query(Restaurant).first() or not db.query(Dish).first():
            raise RuntimeError("Incomplete seed data. Check backend/data and app.seed.")
    return app

if __name__ == "__main__":
    uvicorn.run(build(), host="0.0.0.0", port=int(os.getenv("PORT","10000")),workers=1)
