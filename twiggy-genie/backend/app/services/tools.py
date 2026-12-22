from pydantic import BaseModel, Field
from fastapi import HTTPException
from . import commerce as c, confirmation as o

class Search(BaseModel):
    cuisine: str | None=None
    max_price: int | None=Field(default=None,gt=0)
    min_rating: float=Field(default=0,ge=0,le=5)
    veg_only: bool=False
    max_eta: int | None=Field(default=None,gt=0)
    min_spice: int | None=Field(default=None,ge=0,le=5)
class Menu(BaseModel):
    restaurant_id: str
class Add(BaseModel):
    dish_id: str
    quantity: int=Field(default=1,ge=1,le=100)
    request_budget: int | None=Field(default=None,gt=0)
class Empty(BaseModel): pass
class Preview(BaseModel):
    request_budget: int | None=Field(default=None,gt=0)
class Place(BaseModel):
    confirmation_id: str
    confirm_over_2000: bool=False
class OrderId(BaseModel):
    order_id: int=Field(gt=0)
class Update(BaseModel):
    dish_id: str
    quantity: int=Field(ge=0,le=100)
    request_budget: int | None=Field(default=None,gt=0)

TOOLS={
 'search_restaurants':(Search,lambda db,u,a:c.search(db,u,**a)),
 'get_menu':(Menu,lambda db,u,a:c.menu(db,u,a['restaurant_id'])),
 'add_to_cart':(Add,lambda db,u,a:c.add(db,u,**a)),
 'view_cart':(Empty,lambda db,u,a:c.view(db,u)),
 'preview_order':(Preview,lambda db,u,a:o.preview(db,u,**a)),
 'place_order':(Place,lambda db,u,a:o.place(db,u,**a)),
 'track_order':(OrderId,lambda db,u,a:o.track(db,u,**a)),
 'cancel_order':(OrderId,lambda db,u,a:o.cancel(db,u,**a)),
 'update_cart':(Update,lambda db,u,a:c.update(db,u,**a)),
 'clear_cart':(Empty,lambda db,u,a:c.clear(db,u)),
}
def execute(db,user,name,args):
    if name not in TOOLS: raise HTTPException(404,'Unknown tool')
    schema,fn=TOOLS[name]
    return fn(db,user,schema.model_validate(args).model_dump())
