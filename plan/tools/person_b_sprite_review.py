"""Record B sprite check and visual review while locking the shared queue."""
from pathlib import Path
import json,sys,shutil
R=Path(__file__).resolve().parents[2];n=int(sys.argv[1]);version=sys.argv[2];note=sys.argv[3]
E=R/'plan/inventory/人物B'
report=R/f'pal-25d/data/sprites/mgo-{n}.json'
data=json.loads(report.read_text(encoding='utf-8-sig'))
resolved='--visual-resolved' in sys.argv
assert not data['flagged'] or (resolved and all(set(f['flags'])<= {'color','facing'} for f in data['flagged'])),data['flagged']
rp=E/f'mgo{n}-{version}-check.json';shutil.copy2(report,rp)
sourceSheet=R/sys.argv[4] if len(sys.argv)>4 else R/f'pal-25d/data/batch/mgo-{n}-p1.jpg'
sheet=E/f'mgo{n}-{version}-review.jpg';shutil.copy2(sourceSheet,sheet)
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-人物B 2026-12-05')
try:
 p=R/'plan/queue/C2-sprites.json';q=json.loads(p.read_text(encoding='utf-8-sig'));u=next(u for u in q if u['target']['mgo']==n)
 assert u['category']=='npc-plain'
 generation=R/f'plan/inventory/人物/mgo{n}-{version}-generation.json'
 g=json.loads(generation.read_text(encoding='utf-8-sig'))
 if g['image'] not in u['outputs']:
  u.setdefault('history',[]).append({k:u.get(k) for k in ['status','checks','outputs']})
  u['attempts']=u.get('attempts',0)+1
  u['outputs']=[g['image'],g['promptRecord'],generation.relative_to(R).as_posix()]
 u.update(status='accepted-auto');u['checks'].update(technicalValidation=f'check_sprites: {data["frames"]} frames, {len(data["flagged"])} flagged'+('; color/facing visually resolved' if resolved else ''),aiReview=note,userConfirmation='pending chapter review',report=rp.relative_to(R).as_posix(),sheet=sheet.relative_to(R).as_posix())
 for path in [rp,sheet]:
  if path.relative_to(R).as_posix() not in u['outputs']:u['outputs'].append(path.relative_to(R).as_posix())
 assert lock.exists();p.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');assert lock.exists()
finally:lock.unlink()
