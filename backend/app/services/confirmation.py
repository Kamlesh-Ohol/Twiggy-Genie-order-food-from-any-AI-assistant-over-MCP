import hashlib, json, secrets
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from sqlalchemy import update
from ..models import Confirmation, Order, CartItem, Dish
from . import commerce as c


def digest(s): 
    return hashlib.sha256(s.encode()).hexdigest()
def fingerprint(cart): 
    return digest(json.dumps(cart, sort_keys=True, separators=(',', ':')))
def utc(dt): 
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt

def checked_cart(db,user,limit=None):
    cart=c.view(db,user)
    if not cart['items']: raise HTTPException(400,'Cart is empty')
    c.restaurant(db,user,cart['restaurant_id'],True)
    for item in cart['items']:
        d=db.get(Dish,item['dish_id'])
        c.safe(user,d)
    c.budget(user,cart['total'],limit)
    return cart

def preview(db,user,request_budget=None):
    cart=checked_cart(db,user,request_budget)
    token=secrets.token_urlsafe(32)
    expires=datetime.now(timezone.utc)+timedelta(minutes=5)
    db.add(Confirmation(token_hash=digest(token),user_id=user.id,cart_hash=fingerprint(cart),
                        expires_at=expires,request_budget=request_budget))
    db.commit()
    return {'cart':cart,'confirmation_id':token,'expires_at':expires.isoformat(),
            'requires_extra_confirmation':cart['total']>2000}

def place(db,user,confirmation_id,confirm_over_2000=False):

    # Step 1: Retrieve confirmation record
    rec = (
        db.query(Confirmation)
        .filter_by(
            token_hash=digest(confirmation_id),
            user_id=user.id
        )
        .first()
    )

    # Step 2: Validate confirmation
    if (
        not rec
        or rec.used
        or utc(rec.expires_at) <= datetime.now(timezone.utc)
    ):
        raise HTTPException(
            400,
            "Invalid, expired or used confirmation"
        )

    # Step 3: Validate cart and budget
    cart = checked_cart(db, user, rec.request_budget)

    if fingerprint(cart) != rec.cart_hash:
        raise HTTPException(
            409,
            "Cart changed; preview again"
        )

    # Step 4: Require explicit second confirmation
    if rec.extra_confirmed and not confirm_over_2000:
        raise HTTPException(
            400,
            "Explicit confirmation above 2000 required"
        )

    # Step 5: Prevent skipping the first stage
    if (
        cart["total"] > 2000
        and not rec.extra_confirmed
        and confirm_over_2000
    ):
        raise HTTPException(
            400,
            "Confirm the first stage separately"
        )

    # Step 6: Mark confirmation as used
    result = db.execute(
        update(Confirmation)
        .where(
            Confirmation.id == rec.id,
            Confirmation.used.is_(False)
        )
        .values(used=True)
    )

    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(
            409,
            "Confirmation already used"
        )

    # Step 7: Generate second confirmation
    if cart["total"] > 2000 and not rec.extra_confirmed:

        token = secrets.token_urlsafe(32)

        db.add(
            Confirmation(
                user_id=user.id,
                token_hash=digest(token),
                cart_hash=rec.cart_hash,
                expires_at=rec.expires_at,
                request_budget=rec.request_budget,
                extra_confirmed=True
            )
        )

        db.commit()

        return {
            "status": "SECOND_CONFIRMATION_REQUIRED",
            "confirmation_id": token,
            "total": cart["total"]
        }

    # Step 8: Create order
    order = Order(
        user_id=user.id,
        restaurant_id=cart["restaurant_id"],
        total=cart["total"],
        items=cart["items"],
        status="PLACED"
    )

    db.add(order)

    # Step 9: Clear cart
    current = c.cart(db, user)

    db.query(CartItem).filter_by(
        cart_id=current.id
    ).delete()

    db.delete(current)

    # Step 10: Save order
    db.commit()
    db.refresh(order)

    return order_data(order)
    
    # rec=db.query(Confirmation).filter_by(token_hash=digest(confirmation_id),user_id=user.id).first()
    # if not rec or rec.used or utc(rec.expires_at)<=datetime.now(timezone.utc):
    #     raise HTTPException(400,'Invalid, expired or used confirmation')
    # cart=checked_cart(db,user,rec.request_budget)
    # if fingerprint(cart)!=rec.cart_hash: raise HTTPException(409,'Cart changed; preview again')
    # if cart['total']>2000 and not confirm_over_2000:
    #     raise HTTPException(400,'Explicit confirmation above 2000 required')
    # # Conditional update makes a confirmation single-use, even on concurrent requests.
    # result=db.execute(update(Confirmation).where(Confirmation.id==rec.id,Confirmation.used.is_(False)).values(used=True))
    # if result.rowcount!=1:
    #     db.rollback(); raise HTTPException(409,'Confirmation already used')
    # order=Order(user_id=user.id,restaurant_id=cart['restaurant_id'],total=cart['total'],items=cart['items'],status='PLACED')
    # db.add(order)
    # current=c.cart(db,user)
    # db.query(CartItem).filter_by(cart_id=current.id).delete()
    # db.delete(current)
    # db.commit(); db.refresh(order)
    # return order_data(order)

def order_data(o):
    return {'order_id':o.id,'restaurant_id':o.restaurant_id,'items':o.items,'total':o.total,'status':o.status,'created_at':o.created_at.isoformat()}

def track(db,user,order_id):
    o=db.query(Order).filter_by(id=order_id,user_id=user.id).first()
    if not o: raise HTTPException(404,'Order not found')
    if o.status!='CANCELLED':
        elapsed=(datetime.now(timezone.utc)-utc(o.created_at)).total_seconds()
        stages=['PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED']
        status=stages[min(4,max(0,int(elapsed//15)))]
        if stages.index(status)>stages.index(o.status): o.status=status; db.commit()
    return order_data(o)

def cancel(db,user,order_id):
    track(db,user,order_id)
    o=db.query(Order).filter_by(id=order_id,user_id=user.id).first()
    if o.status not in ('PLACED','ACCEPTED'): raise HTTPException(400,'Order can no longer be cancelled')
    o.status='CANCELLED'; db.commit()
    return order_data(o)
