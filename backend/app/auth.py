import os, uuid
from datetime import datetime, timedelta, timezone
import jwt
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pwdlib import PasswordHash
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from .database import get_db
from .models import User
from .schemas import Profile, Register, Login
router = APIRouter(prefix="/api")
security = HTTPBearer()
hasher = PasswordHash.recommended()
SECRET = os.environ["JWT_SECRET"]
if len(SECRET) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters")
def token_for(uid):
    return jwt.encode({"sub": str(uid), "exp": datetime.now(timezone.utc)+timedelta(hours=24)}, SECRET, algorithm="HS256")
def current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET, algorithms=["HS256"], options={"require":["sub","exp"]})
        uid = int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(401, "Invalid token")
    user = db.get(User, uid)
    if not user:
        raise HTTPException(401, "Unknown user")
    return user
@router.post("/register")
def register(data: Register, db: Session = Depends(get_db)):
    user = User(**data.model_dump(exclude={"password","email"}), email=data.email.strip().lower(), password_hash=hasher.hash(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email already registered")
    return {"token":token_for(user.id)}
@router.post("/login")
def login(data: Login, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=data.email.strip().lower()).first()
    if not user or not user.password_hash or not hasher.verify(data.password, user.password_hash):
        raise HTTPException(401, "Invalid credentials")
    return {"token":token_for(user.id)}
@router.post("/eval/token")
def eval_token(data: Profile, response: Response, db: Session = Depends(get_db)):
    if os.getenv("ENABLE_EVAL_TOKENS") != "true":
        raise HTTPException(403, "Eval tokens disabled")
    user = User(**data.model_dump(), email=f"eval_{uuid.uuid4().hex}@twiggy.test", password_hash=None)
    db.add(user)
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return {"token":token_for(user.id)}
@router.get("/profile")
def profile(user: User = Depends(current_user)):
    return {k:getattr(user,k) for k in ["id","email","diet","allergens","city","address","budget"]}
