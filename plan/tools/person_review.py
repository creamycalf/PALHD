from pathlib import Path
import json,sys,hashlib,shutil
from person_shared import save_unit
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/人物'
n=int(sys.argv[1]);note=sys.argv[2];version=sys.argv[sys.argv.index('--version')+1] if '--version' in sys.argv else 'v1'
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
report=R/f'pal-25d/data/sprites/mgo-{n}.json';r=rd(report)
reviewedFacing='--facing-reviewed' in sys.argv
reviewedFoot='--foot-reviewed' in sys.argv
assert not r['flagged'] or (reviewedFacing and all(f['flags']==['facing'] for f in r['flagged'])) or (reviewedFoot and all(f['flags']==['foot'] for f in r['flagged'])),r['flagged']
sheet=R/f'pal-25d/data/batch/person-mgo{n}-{version}-p1.jpg'
shutil.copy2(report,E/f'mgo{n}-{version}-check.json');shutil.copy2(sheet,E/f'mgo{n}-{version}-review.jpg')
p=R/'plan/queue/C2-sprites.json';q=rd(p);u=next(x for x in q if x['target']['mgo']==n)
u['status']='accepted-auto';u['checks'].update(technicalValidation=f'check_sprites: {r["frames"]} frames, {len(r["flagged"])} flagged; flags visually resolved' if reviewedFacing or reviewedFoot else f'check_sprites: {r["frames"]} frames, 0 flagged',report=f'plan/inventory/人物/mgo{n}-{version}-check.json',sheet=f'plan/inventory/人物/mgo{n}-{version}-review.jpg',aiReview=note,userConfirmation='pending chapter review')
u['outputs']+= [u['checks']['report'],u['checks']['sheet']]
save_unit(u)
print('self reviewed',n)
