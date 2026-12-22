"""Streamable HTTP MCP. Authentication is enforced by the parent ASGI middleware."""
from contextvars import ContextVar
from mcp.server.fastmcp import FastMCP
from fastapi import HTTPException
from ..database import SessionLocal
from ..models import User
from ..services.tools import execute

current_uid=ContextVar('mcp_user_id',default=None)
mcp=FastMCP('Twiggy Genie',stateless_http=True,json_response=True,streamable_http_path='/mcp')

def call(name,args):
    uid=current_uid.get()
    if uid is None: raise ValueError('Authentication required')
    with SessionLocal() as db:
        user=db.get(User,uid)
        if not user: raise ValueError('Unknown user')
        try: return execute(db,user,name,args)
        except HTTPException as e: raise ValueError(str(e.detail)) from e

@mcp.tool()
def search_restaurants(cuisine: str | None=None,max_price: int | None=None,min_rating: float=0,veg_only: bool=False,max_eta: int | None=None,min_spice: int | None=None) -> list[dict]:
    """Search open restaurants in the user's city for safe matching dishes. ETA is approximate."""
    return call('search_restaurants',locals())
@mcp.tool()
def get_menu(restaurant_id: str) -> dict:
    """Get diet- and allergen-filtered menu and estimated delivery times."""
    return call('get_menu',locals())
@mcp.tool()
def add_to_cart(dish_id: str,quantity: int=1,request_budget: int | None=None) -> dict:
    """Add a safe dish. Use request_budget for the user's stated total limit."""
    return call('add_to_cart',locals())
@mcp.tool()
def view_cart() -> dict:
    """View the authenticated user's cart."""
    return call('view_cart',{})
@mcp.tool()
def preview_order(request_budget: int | None=None) -> dict:
    """Preview cart and obtain a short-lived, single-use confirmation ID. Show preview to user."""
    return call('preview_order',locals())
@mcp.tool()
def place_order(confirmation_id: str,confirm_over_2000: bool=False) -> dict:
    """Place only after the user explicitly confirms the preview; above 2000 requires extra confirmation."""
    return call('place_order',locals())
@mcp.tool()
def track_order(order_id: int) -> dict:
    """Get order status, advancing the simulated lifecycle."""
    return call('track_order',locals())
@mcp.tool()
def cancel_order(order_id: int) -> dict:
    """Cancel an eligible order at the user's request."""
    return call('cancel_order',locals())
@mcp.tool()
def update_cart(dish_id: str,quantity: int,request_budget: int | None=None) -> dict:
    """Set quantity of an existing cart item; zero removes it."""
    return call('update_cart',locals())
@mcp.tool()
def clear_cart() -> dict:
    """Clear the current cart when requested."""
    return call('clear_cart',{})
