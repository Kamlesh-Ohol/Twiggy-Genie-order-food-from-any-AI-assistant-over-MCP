"""Integration tests against an isolated temporary SQLite database."""
import os
os.environ.setdefault('JWT_SECRET','test-secret-for-integration-tests-123456789')
os.environ.setdefault('ENABLE_EVAL_TOKENS','true')
from fastapi.testclient import TestClient
from app.main import app
from app.seed import seed

def test_order_confirmation_and_isolation():
    with TestClient(app) as client:
        seed()
        profile={'diet':'veg','allergens':['peanut'],'city':'Bengaluru','budget':500}
        def token():
            r=client.post('/api/eval/token',json=profile); assert r.status_code==200
            return {'Authorization':'Bearer '+r.json()['token']}
        a,b=token(),token()
        assert client.get('/api/cart',headers=b).json()['items']==[]
        assert client.post('/api/cart',headers=a,json={'dish_id':'D0001','quantity':1}).status_code==200
        assert client.get('/api/cart',headers=b).json()['items']==[]
        p=client.post('/api/orders/preview',headers=a,json={}).json()
        body={'confirmation_id':p['confirmation_id']}
        assert client.post('/api/orders',headers=b,json=body).status_code==400
        assert client.post('/api/orders',headers=a,json=body).status_code==200
        assert client.post('/api/orders',headers=a,json=body).status_code==400
