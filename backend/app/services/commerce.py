import math
from fastapi import HTTPException
from ..models import Restaurant, Dish, Cart, CartItem
from .guardrails import validate_dish, validate_total, GuardrailError

# City centres are a documented fallback when an address has no coordinates.
CENTRES = {'mumbai': (19.076,72.8777), 'bengaluru': (12.9716,77.5946),
           'delhi': (28.6139,77.209), 'hyderabad': (17.385,78.4867),
           'chennai': (13.0827,80.2707), 'pune': (18.5204,73.8567)}

def eta(d, r, user):
    lat, lng = CENTRES.get(user.city.lower(), (r.lat, r.lng))
    a, b = math.radians(lat), math.radians(r.lat)
    h = math.sin((b-a)/2)**2 + math.cos(a)*math.cos(b)*math.sin(math.radians(r.lng-lng)/2)**2
    km = 12742 * math.asin(math.sqrt(min(1, max(0,h))))
    return d.prep_minutes + math.ceil(km / 20 * 60)

def dish_data(d, user, r):
    return {k: getattr(d,k) for k in ('id','restaurant_id','name','veg_type','jain_friendly','spice_level','allergens','price','prep_minutes','rating')} | {'eta_minutes': eta(d,r,user)}

def restaurant_data(r):
    # Never pass free-text descriptions to the model.
    return {k:getattr(r,k) for k in ('id','name','city','cuisine','rating','is_open','open_hours','price_band')}

def safe(user,d):
    try:
        validate_dish(user,d)
    except GuardrailError as e:
        raise HTTPException(400,str(e)) from e

def budget(user,total,limit=None):
    try:
        validate_total(user,total,limit)
    except GuardrailError as e:
        raise HTTPException(400,str(e)) from e

def restaurant(db,user,rid, require_open=False):
    r=db.get(Restaurant,rid)
    if not r or r.city.lower()!=user.city.lower():
        raise HTTPException(404,'Restaurant not found in your city')
    if require_open and not r.is_open:
        raise HTTPException(400,'Restaurant is closed')
    return r

def search(db,user,cuisine=None,max_price=None,min_rating=0,veg_only=False,max_eta=None, min_spice=None):
    rows=[]
    for r in db.query(Restaurant).filter(Restaurant.city.ilike(user.city),Restaurant.is_open.is_(True),Restaurant.rating>=min_rating).all():
        if cuisine and cuisine.lower() not in r.cuisine.lower(): continue
        matches=[]
        for d in db.query(Dish).filter_by(restaurant_id=r.id).all():
            try: validate_dish(user,d)
            except GuardrailError: continue
            if veg_only and d.veg_type!='veg': continue
            if max_price is not None and d.price>max_price: continue
            if max_eta is not None and eta(d,r,user)>max_eta: continue
            if min_spice is not None and d.spice_level<min_spice: continue
            matches.append(d)
        if matches:
            rows.append(restaurant_data(r)|{'min_price':min(d.price for d in matches),'min_eta':min(eta(d,r,user) for d in matches)})
    return sorted(rows,key=lambda x:(-x['rating'],x['min_eta']))

def menu(db,user,rid):
    r=restaurant(db,user,rid)
    out=[]
    for d in db.query(Dish).filter_by(restaurant_id=rid).all():
        try: validate_dish(user,d)
        except GuardrailError: continue
        out.append(dish_data(d,user,r))
    return {'restaurant':restaurant_data(r),'dishes':out}

def cart(db,user):
    return db.query(Cart).filter_by(user_id=user.id).first()

def view(db,user):
    c=cart(db,user)
    if not c: return {'items':[],'total':0,'restaurant_id':None}
    items=[]
    for i in db.query(CartItem).filter_by(cart_id=c.id).order_by(CartItem.dish_id).all():
        d=db.get(Dish,i.dish_id)
        items.append({'dish_id':d.id,'name':d.name,'quantity':i.quantity,'price':d.price})
    return {'restaurant_id':c.restaurant_id,'items':items,'total':sum(i['price']*i['quantity'] for i in items)}

def add(db,user,dish_id,quantity=1,request_budget=None):
    if not 1<=quantity<=100: raise HTTPException(400,'Invalid quantity')
    d=db.get(Dish,dish_id)
    if not d: raise HTTPException(404,'Dish not found')
    restaurant(db,user,d.restaurant_id,True)
    safe(user,d)
    c=cart(db,user)
    if c and c.restaurant_id!=d.restaurant_id: raise HTTPException(409,'Clear cart before changing restaurant')
    budget(user,view(db,user)['total']+d.price*quantity,request_budget)
    if not c:
        c=Cart(user_id=user.id,restaurant_id=d.restaurant_id); db.add(c); db.flush()
    i=db.query(CartItem).filter_by(cart_id=c.id,dish_id=d.id).first()
    if i:
        if i.quantity+quantity>100: raise HTTPException(400,'Quantity too large')
        i.quantity+=quantity
    else: db.add(CartItem(cart_id=c.id,dish_id=d.id,quantity=quantity))
    db.commit()
    return view(db,user)

def clear(db,user):
    c=cart(db,user)
    if c:
        db.query(CartItem).filter_by(cart_id=c.id).delete()
        db.delete(c); db.commit()
    return view(db,user)

def update(db,user,dish_id,quantity,request_budget=None):
    if not 0<=quantity<=100: raise HTTPException(400,'Invalid quantity')
    c=cart(db,user)
    i=db.query(CartItem).filter_by(cart_id=c.id,dish_id=dish_id).first() if c else None
    if not i: raise HTTPException(404,'Cart item not found')
    d=db.get(Dish,dish_id)
    if quantity:

    # Validate only when increasing quantity
        if quantity > i.quantity:

            restaurant(db, user, d.restaurant_id, True)

            safe(user, d)

            current_total = view(db, user)["total"]

            new_total = (
                current_total
                - d.price * i.quantity
                + d.price * quantity
            )   

            budget(user, new_total, request_budget)

        i.quantity = quantity
    else:
        db.delete(i); db.flush()
        if not db.query(CartItem).filter_by(cart_id=c.id).first(): db.delete(c)
    db.commit()
    return view(db,user)
