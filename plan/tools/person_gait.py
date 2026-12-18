"""Match the original stand/walk ordering without altering source bitmaps."""
from pathlib import Path
import json,sys
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd'
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
n=int(sys.argv[1]);version=sys.argv[2] if len(sys.argv)>2 else 'v1';log=R/f'plan/inventory/人物/mgo{n}-{version}-generation.json';g=rd(log)
if 'gaitMapping' in g:raise SystemExit('already mapped')
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-人物 2026-12-04')
try:
 main=rd(HD/'manifest.json');before={}
 for p in [HD/'manifest.json']+[HD/x for x in main.get('packs',[])]:
  m=rd(p);a=m.get('assets',{});old={k:dict(v) for k,v in a.items() if k.startswith(f'mgo:{n}:')}
  if not old:continue
  before[p.relative_to(HD).as_posix()]=old
  for i in range(12):
   key=f'mgo:{n}:{i}';src=f'mgo:{n}:{i//3*3+[1,0,2][i%3]}'
   if key not in a or src not in old:continue
   v=a[key];v['image']=old[src]['image'];v['sourceRect']=old[src]['sourceRect'];w,h=v['sourceRect'][2:];bx,by,bw,dh=v['spriteBounds'];dw=round(dh*w/h,3);v['spriteBounds']=[bx+bw/2-dw/2,by,dw,dh]
  wr(p,m)
 g['gaitMapping']={'sourceCellForEachOriginalFrame':[i//3*3+[1,0,2][i%3] for i in range(12)],'basis':'original frame0 per direction is standing; generated central cell is neutral','previous':before};wr(log,g)
finally:lock.unlink()
print('mapped stand/walk',n)
