"""Use a disposable account on your own deployed demo."""
import secrets,sys,httpx
from urllib.parse import urlsplit
url=sys.argv[1].rstrip('/')
if urlsplit(url).scheme!='https' or urlsplit(url).path:sys.exit('Supply the HTTPS base URL without /ui or /mcp')
profile=dict(city='Mumbai',diet='veg',allergens=[],budget=500,address='Demo')
with httpx.Client(base_url=url,timeout=120) as c:
    def check(r,expected=200):
        print(r.request.url.path,r.status_code)
        if r.status_code!=expected:sys.exit('Unexpected response. Check server logs.')
        return r
    check(c.get('/health'))
    check(c.get('/ui/'))
    check(c.get('/mcp'),401)
    check(c.post('/api/eval/token',json=profile),403)
    data=check(c.post('/api/register',json=dict(profile,email=secrets.token_hex(8)+'@example.org',password=secrets.token_hex(20)))).json()
    c.headers['Authorization']='Bearer '+data['token']
    state=None
    for text in ('Spicy vegetarian food under 300 within 30 minutes, no peanuts','Make it under 200'):
        result=check(c.post('/api/local/chat',json={'message':text,'conversation_id':state})).json()
        if result.get('type')!='recommendations' or not result.get('dishes'):sys.exit('No recommendations. Check seed data.')
        if state and (state!=result['conversation_id'] or result['constraints'].get('limit')!=199):sys.exit('Memory check failed')
        state=result['conversation_id']
    resp=check(c.post('/mcp',headers={'Accept':'application/json, text/event-stream'},json={'jsonrpc':'2.0','id':1,'method':'tools/list','params':{}}))
    names={t['name'] for t in resp.json()['result']['tools']}
    print(sorted(names))
    required=set('search_restaurants get_menu add_to_cart update_cart view_cart clear_cart preview_order place_order track_order cancel_order'.split())
    if required-names:sys.exit('Missing tools: '+str(required-names))
    print('Smoke checks passed. Verify interactive ordering separately in MCP Inspector.')
