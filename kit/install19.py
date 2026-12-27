"""Run in the project root after extracting this bundle there."""
import ast,sys,re,shutil,datetime
from pathlib import Path
root=Path.cwd()
kit=Path(__file__).resolve().parent
agent=root/'backend/app/agent'
if not (agent/'controller.py').exists(): sys.exit('Run from the project root containing backend and frontend.')
changes={}
def read(p):return p.read_text(encoding='utf-8-sig')
for p in [*(kit/'backend/app/agent').glob('*.py'),kit/'evals/verify19.py',kit/'evals/cases19.json']:
    changes[root/p.relative_to(kit)]=read(p)
p=agent/'controller.py'
s=read(p)
if 'return search_reply(db, user, text, memory)' not in s:
    lines=s.splitlines(True)
    nodes=[n for n in ast.walk(ast.parse(s)) if isinstance(n,ast.If) and ast.unparse(n.test)=='constraints or food_request']
    if len(nodes)!=1 or nodes[0].orelse:sys.exit('Unexpected controller. No files modified.')
    n=nodes[0]
    if 'recommend(' not in ''.join(lines[n.lineno:n.end_lineno]):sys.exit('Unexpected recommendation block.')
    lines[n.lineno:n.end_lineno]=[' '*(n.col_offset+4)+'return search_reply(db, user, text, memory)\n']
    s=''.join(lines).replace('from .recommendation import recommend','from .recommendation import search_reply')
    if 'from .recommendation import search_reply' not in s:sys.exit('Unexpected import; no files modified.')
    changes[p]=s
p=agent/'cart_actions.py'
s=read(p)
if 'add_to_cart' in s:
    s=re.sub(r"""(["']dish_id["']\s*:\s*dish\[["']dish_id["']\]\s*,\s*["']quantity["']\s*:\s*)1\b""",r'\g<1>dish.get("quantity", 1)',s)
    changes[p]=s
    if not re.search(r"""dish.get\(["']quantity""",s):print('WARNING: verify add_to_cart forwards dish quantity manually.')
p=root/'frontend/app.js'
if p.exists():
    s=read(p)
    s=s.replace("money(d.price)),button('Add +',","money(d.total_price ?? d.price)),button(d.quantity>1?'Add × '+d.quantity:'Add +',")
    s=s.replace("money(dish.price)+'. Use Add","money(dish.total_price ?? dish.price)+'. Use Add")
    if 'd.total_price' not in s: print('Custom UI detected. Display total_price and quantity manually.')
    changes[p]=s
for p,s in changes.items():
    if p.suffix=='.py':compile(s,str(p),'exec')
changes={p:s for p,s in changes.items() if not p.exists() or read(p)!=s}
for p in changes:print(p.relative_to(root))
if not changes:sys.exit('Already installed.')
if '--apply' not in sys.argv:sys.exit('Preview only. Repeat with --apply to install.')
backup=root/('backup19-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
for p in changes:
    if p.exists():
        dest=backup/p.relative_to(root)
        dest.parent.mkdir(exist_ok=True,parents=True)
        shutil.copy2(p,dest)
for p,s in changes.items():
    p.parent.mkdir(exist_ok=True,parents=True)
    p.write_text(s,encoding='utf-8')
print('Installed. Previous files:',backup)
