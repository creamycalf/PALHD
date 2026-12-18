"""Retain failed generated art and restore only its prior renderer mappings."""
from pathlib import Path
import json,sys,shutil
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd';n=int(sys.argv[1]);v=sys.argv[2];reason=sys.argv[3]
E=R/'plan/inventory/人物B';legacy=R/'plan/inventory/人物'
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for suffix in ['check.json','review.jpg']:
 src=R/f'pal-25d/data/sprites/mgo-{n}.json' if suffix=='check.json' else (R/sys.argv[4] if len(sys.argv)>4 else R/f'pal-25d/data/batch/mgo-{n}-p1.jpg')
 shutil.copy2(src,E/f'mgo{n}-{v}-{suffix}')
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-人物B 2026-12-05')
try:
 prev=rd(legacy/f'mgo{n}-{v}-previous-mapping.json');mf=HD/'manifest.json';obj=rd(mf)
 for k,val in prev.items():
  if val is None:obj['assets'].pop(k,None)
  else:obj['assets'][k]=val
 wr(mf,obj)
 for pack,old in rd(legacy/f'mgo{n}-{v}-previous-pack-mapping.json').items():
  p=HD/pack;o=rd(p);o['assets'].update(old);wr(p,o)
 p=R/'plan/queue/C2-sprites.json';q=rd(p);u=next(u for u in q if u['target']['mgo']==n)
 quota='--quota' in sys.argv
 u.update(status='rework' if quota else 'needs-human',attempts=1 if quota else 2);u['notes']=reason+'；已恢复生成前渲染映射，失败新图保留。'
 u['checks'].update(technicalValidation='check_sprites: zero flags; insufficient to accept pose',aiReview='fail: '+reason,registration='generated versions retained; previous renderer mapping restored',userConfirmation='pending exception review',sheet=f'plan/inventory/人物B/mgo{n}-{v}-review.jpg')
 wr(p,q)
finally:lock.unlink()
if '--quota' not in sys.argv:
 with (R/'plan/exceptions.md').open('a',encoding='utf-8') as f:f.write(f'\n- C2-mgo{n}：{reason}；plan/inventory/人物B/mgo{n}-{v}-review.jpg。\n')
