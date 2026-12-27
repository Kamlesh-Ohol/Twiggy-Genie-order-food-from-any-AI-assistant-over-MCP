from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from fastapi.responses import RedirectResponse
import jwt
from .database import Base, engine, get_db
from .models import User
from .auth import router, current_user, SECRET
from .mcp.server import mcp, current_uid
from .services.tools import execute, TOOLS
from .agent.genie import router as agent_router
from .agent.local_api import router as local_router
mcp_app=mcp.streamable_http_app()

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    async with mcp.session_manager.run():
        yield

app=FastAPI(title='Twiggy Genie',lifespan=lifespan)

@app.middleware('http')
async def authenticate_mcp(request,call_next):
    if request.url.path.rstrip('/')=='/mcp':
        header=request.headers.get('authorization','')
        try:
            scheme,token=header.split(' ',1)
            if scheme.lower()!='bearer': raise ValueError()
            payload=jwt.decode(token,SECRET,algorithms=['HS256'],options={'require':['sub','exp']})
            uid=int(payload['sub'])
            from .database import SessionLocal
            with SessionLocal() as db:
                if not db.get(User,uid): raise ValueError()
        except (ValueError,TypeError,jwt.InvalidTokenError):
            return JSONResponse({'detail':'Valid bearer token required'},status_code=401,headers={'WWW-Authenticate':'Bearer'})
        ctx=current_uid.set(uid)
        try: return await call_next(request)
        finally: current_uid.reset(ctx)
    return await call_next(request)

app.include_router(router)
app.include_router(agent_router)
app.include_router(local_router)
@app.get('/health')
def health(): return {'status':'healthy'}

# REST endpoints use the exact same service functions as MCP.
from .services.tools import Search, Menu, Add, Update, Preview, Place, OrderId
from sqlalchemy.orm import Session
@app.get('/api/restaurants')
def restaurants(cuisine: str|None=None,max_price: int|None=None,min_rating: float=0,veg_only: bool=False,max_eta: int|None=None,min_spice: int|None=None,db: Session=Depends(get_db),user: User=Depends(current_user)):
    return execute(db,user,'search_restaurants',Search(cuisine=cuisine,max_price=max_price,min_rating=min_rating,veg_only=veg_only,max_eta=max_eta,min_spice=min_spice).model_dump())
@app.get('/api/restaurants/{rid}/menu')
def menu(rid: str,db: Session=Depends(get_db),user: User=Depends(current_user)):
    return execute(db,user,'get_menu',{'restaurant_id':rid})
@app.get('/api/cart')
def cart(db: Session=Depends(get_db),user: User=Depends(current_user)):
    return execute(db,user,'view_cart',{})
@app.post('/api/cart')
def add(data: Add,db: Session=Depends(get_db),user: User=Depends(current_user)):
    return execute(db,user,'add_to_cart',data.model_dump())
@app.put('/api/cart/items/{dish_id}')
def update_item(dish_id: str,data: Update,db: Session=Depends(get_db),user: User=Depends(current_user)):
    return execute(db,user,'update_cart',data.model_dump()|{'dish_id':dish_id})
@app.delete('/api/cart')
def clear(db: Session=Depends(get_db),user: User=Depends(current_user)):
    return execute(db,user,'clear_cart',{})
@app.post('/api/orders/preview')
def preview(data: Preview,db: Session=Depends(get_db),user: User=Depends(current_user)):
    return execute(db,user,'preview_order',data.model_dump())
@app.post('/api/orders')
def place(data: Place,db: Session=Depends(get_db),user: User=Depends(current_user)):
    return execute(db,user,'place_order',data.model_dump())
@app.get('/api/orders/{order_id}')
def track(order_id: int,db: Session=Depends(get_db),user: User=Depends(current_user)):
    return execute(db,user,'track_order',{'order_id':order_id})
@app.post('/api/orders/{order_id}/cancel')
def cancel(order_id: int,db: Session=Depends(get_db),user: User=Depends(current_user)):
    return execute(db,user,'cancel_order',{'order_id':order_id})

frontend=Path(__file__).resolve().parents[2]/'frontend'
if frontend.exists(): app.mount('/ui',StaticFiles(directory=frontend,html=True),name='ui')

@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse(url="/ui/")

app.mount('/',mcp_app)
