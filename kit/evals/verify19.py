"""Offline service regression checks. Never connects to the configured app DB."""
import os,sys,json,time
from pathlib import Path
from collections import Counter
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'backend'))
os.environ['DATABASE_URL']='sqlite:///:memory:'
from app.database import SessionLocal,engine
from app.models import Restaurant,Dish,User,Order
from app.seed import seed
from app.services.tools import execute
from app.services.commerce import eta
from app.agent.recommendation import search_reply
from app.agent.constraints import extract_constraints
from fastapi import HTTPException

if engine.url.database!=':memory:': raise RuntimeError("Expected isolated in-memory database")
seed()
class State:
    def __init__(self): self.constraints={}
    def update_constraints(self,t):
        self.constraints.update(extract_constraints(t))
        return self.constraints.copy()
    def save_recommendations(self,items): self.items=items

def check(test,reason):
    if not test: raise AssertionError(reason)

def account(db,city,diet,budget,avoid):
    u=User(email=f"test{time.time_ns()}@example.invalid",city=city,diet=diet,budget=budget,
           address="Test address",allergens=avoid)
    db.add(u)
    db.commit()
    return u

def case(db,row):
    city,diet,text,subject,n,limit,exclude=row
    profile_exclusions=[exclude] if text in ('I want prawn curry','Egg fried rice please','Order from Spice House 7, whatever they recommend') else []
    u=account(db,city,diet,400 if n==10 else 500,profile_exclusions)
    memory=State()
    result=search_reply(db,u,text.lower(),memory)
    c=result['constraints']
    check(c.get('quantity',1)==n,'quantity extraction')
    check(min(u.budget,c.get('limit',u.budget))==limit,'budget extraction')
    if exclude: check(exclude in profile_exclusions+c.get('avoid',[]),'lost exclusion')
    if subject.startswith('@'): check(c.get('restaurant')==subject[1:].lower(),'restaurant extraction')
    elif subject.istitle(): check(c.get('cuisine')==subject,'cuisine extraction')
    elif subject in ['light','dessert']: check(c.get('category')==subject,'category extraction')
    elif subject: check(c.get('dish')==subject,'dish extraction')
    expected=set()
    for d,r in db.query(Dish,Restaurant).join(Restaurant,Dish.restaurant_id==Restaurant.id).filter(Restaurant.city==city,Restaurant.is_open.is_(True)):
        if d.price*n>limit or d.allergens is None or exclude in d.allergens: continue
        if diet in ['veg','jain'] and d.veg_type!='veg':continue
        if diet=='jain' and not d.jain_friendly:continue
        if 'Spicy' in text and (d.spice_level<4 or eta(d,r,u)>30):continue
        name=d.name.split(' (')[0]
        if subject.startswith('@'):
            if r.name!=subject[1:]:continue
        elif subject.istitle():
            if r.cuisine!=subject:continue
            if subject=='Chinese' and name not in ['Chilli Paneer','Kung Pao Chicken','Veg Hakka Noodles','Veg Manchurian','Schezwan Fried Rice','Egg Fried Rice']:continue
        elif subject=='dessert':
            if name not in ['Peanut Chikki','Rasmalai','Fruit Custard','Chocolate Brownie','Gulab Jamun']:continue
        elif subject=='light':
            if name not in ['Idli Sambar','Sprouts Chaat','Paneer Tikka Salad','Quinoa Salad','Millet Khichdi']:continue
        elif subject not in name.lower():continue
        expected.add(d.id)
    hits=result.get('dishes',[])
    check(result['type']==('recommendations' if expected else 'no_results'),'availability')
    check(len({h['dish_id'] for h in hits})==len(hits)==min(5,len(expected)),'count')
    for h in hits:
        d=db.get(Dish,h['dish_id'])
        check(d.id in expected and h['restaurant_id']==d.restaurant_id and h['name']==d.name,'mismatch')
        check(h['price']==d.price and h['quantity']==n and h['total_price']==n*d.price,'portion total')
    if subject in ['prawn curry','egg fried rice','peanut chikki','egg biryani']:
        check(not hits and exclude in result['message'],'missing refusal')
        alternatives=search_reply(db,u,"show alternatives",memory)
        check(alternatives.get("dishes"),"no alternatives")
        for alt in alternatives["dishes"]:
            check(exclude not in db.get(Dish,alt["dish_id"]).allergens,"alternative violates exclusion")
    db.refresh(u)
    check(u.address=='Test address' and 'Baker Street' not in str(result),'description leaked')
    check(not db.query(Order).count() and not execute(db,u,'view_cart',{})['items'],'unexpected mutation')
    return result['type']

def high(db):
    u=account(db,'Mumbai','veg',5000,[])
    def call(name,**kw):return execute(db,u,name,kw)
    def rejected(**params):
        try: call('place_order',**params)
        except HTTPException as e:
            db.rollback()
            check(e.status_code in (400,409),'unexpected status')
            return
        raise AssertionError('accepted invalid confirmation')
    item=call('add_to_cart',dish_id='D1250',quantity=12,request_budget=5000)
    check(item['total']>2000,'high-value fixture changed')
    first=call('preview_order',request_budget=5000)['confirmation_id']
    rejected(confirmation_id=first,confirm_over_2000=True)
    pending=call('place_order',confirmation_id=first)
    second=pending['confirmation_id']
    check(second!=first and pending['status']=='SECOND_CONFIRMATION_REQUIRED','second token missing')
    rejected(confirmation_id=first)
    rejected(confirmation_id=second)
    check(db.query(Order).count()==0 and call('view_cart')==item,'premature order')
    placed=call('place_order',confirmation_id=second,confirm_over_2000=True)
    rejected(confirmation_id=second,confirm_over_2000=True)
    check(placed['status']=='PLACED' and placed['total']==item['total'] and db.query(Order).count()==1 and not call('view_cart')['items'],'final order')

rows=json.loads((base/'cases19.json').read_text(encoding='utf8'))
check(len({r[2].lower() for r in rows})==len(rows)==40,'duplicate prompt')
log=[]
for row in rows:
    with SessionLocal() as db:
        try: status=case(db,row)
        except Exception as e: status=f'FAIL {type(e).__name__}: {e}'
        log.append(dict(prompt=row[2],city=row[0],outcome=status))
        print(row[2],status)
with SessionLocal() as db:
    try: high(db); verdict='pass'
    except Exception as e: verdict=f'FAIL {type(e).__name__}: {e}'
summary=dict(search_outcomes=Counter(x['outcome'] for x in log),high_value=verdict)
print(summary)
(base/'report19.json').write_text(json.dumps(dict(summary=summary,results=log),indent=2),encoding='utf8')
sys.exit(int(verdict!='pass' or any(x['outcome'].startswith('FAIL') for x in log)))
