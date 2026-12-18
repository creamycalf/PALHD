"""Restore one rejected character group's previous render mappings, retaining all art."""
from pathlib import Path
import json,sys
from person_shared import save_unit
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd';E=R/'plan/inventory/人物';n=int(sys.argv[1]);v=sys.argv[2]
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-人物 2026-12-05')
try:
 p=HD/'manifest.json';m=rd(p)
 for k,x in rd(E/f'mgo{n}-{v}-previous-mapping.json').items():
  if x is None:m['assets'].pop(k,None)
  else:m['assets'][k]=x
 wr(p,m)
 for pack,previous in rd(E/f'mgo{n}-{v}-previous-pack-mapping.json').items():
  p=HD/pack;m=rd(p);m['assets'].update(previous);wr(p,m)
finally:lock.unlink()
p=R/'plan/queue/C2-sprites.json';q=rd(p);u=next(x for x in q if x['target']['mgo']==n);u['status']='rework';u['checks']['runtimeIntegration']='rejected candidate; previous mappings restored';save_unit(u)
print('restored previous mapping without deleting art',n,v)
