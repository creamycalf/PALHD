"""Register edited expression frames while retaining original placements and untouched frames."""
from pathlib import Path
import json,sys,subprocess,copy,os
from person_shared import save_unit
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd';E=R/'plan/inventory/人物/expressions'
n=int(sys.argv[1]);version=sys.argv[2];src=sys.argv[3];changed={int(x) for x in sys.argv[4].split(',')}
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
main=rd(HD/'manifest.json');effective=copy.deepcopy(main['assets'])
for pack in main.get('packs',[]):effective.update(rd(HD/pack)['assets'])
before={k:copy.deepcopy(v) for k,v in effective.items() if k.startswith(f'mgo:{n}:')}
beforeByManifest={name:{k:copy.deepcopy(v) for k,v in rd(HD/name).get('assets',{}).items() if k.startswith(f'mgo:{n}:')} for name in ['manifest.json']+main.get('packs',[])}
os.environ['PAL_PERSON_COMPACT']='1'
args=[sys.executable,str(R/'plan/tools/person_assets.py'),'sprite',str(n),src,version,str(E/f'mgo{n}-{version}.prompt.txt')]
if n==365:args.append('12,13')
result=subprocess.run(args,cwd=R,capture_output=True,text=True)
print(result.stdout,end='');print(result.stderr,end='',file=sys.stderr)
if result.returncode:raise SystemExit(result.returncode)
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-人物 2026-12-05')
try:
 main=rd(HD/'manifest.json');after={}
 for p in [HD/'manifest.json']+[HD/x for x in main.get('packs',[])]:
  m=rd(p);touched=False
  for k,old in before.items():
   if k not in m['assets']:continue
   index=int(k.rsplit(':',1)[1])
   if index not in changed:m['assets'][k]=copy.deepcopy(old)
   else:
    for field in ['logicalSize','spriteBounds','anchor','fit','fitInsets','flipX']:
     if field in old:m['assets'][k][field]=copy.deepcopy(old[field])
     else:m['assets'][k].pop(field,None)
    m['assets'][k]['review']='expression edit; normal-size review pending'
   after[k]=m['assets'][k];touched=True
  if touched:wr(p,m)
 wr(E/f'mgo{n}-{version}-mapping.json',{'changedFrames':sorted(changed),'unchangedFrames':[int(k.rsplit(':',1)[1]) for k in before if int(k.rsplit(':',1)[1]) not in changed],'placementsPreserved':all(all(after[k].get(f)==before[k].get(f) for f in ['logicalSize','spriteBounds','anchor']) for k in before),'beforeByManifest':beforeByManifest,'before':before,'after':after})
finally:lock.unlink()
p=R/'plan/queue/C2-sprites.json';q=rd(p);u=next(x for x in q if x['target']['mgo']==n);u['status']='rework';u['expressionRework'].update(status='edited-awaiting-check-and-normal-size-review',changedFrames=sorted(changed),version=version);save_unit(u)
print('expression placement preserved',n,version,sorted(changed))
