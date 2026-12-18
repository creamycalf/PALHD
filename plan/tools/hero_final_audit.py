"""Read-only audit of owned mappings and scoped commit content."""
from pathlib import Path
import json,sys,subprocess
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/主角';sys.path.insert(0,str(R/'pal-25d/tools'));import check_sprites as c
a=c.load_assets();q=json.loads((R/'plan/queue/C2-sprites.json').read_text(encoding='utf-8-sig'));ns=[2,3,7,361,365,400,208,228,245,242,5]
counts={n:sum(k.startswith(f'mgo:{n}:') and v.get('image','').startswith('actors/hero-2026-12-05/') for k,v in a.items()) for n in ns}
commits=['f52ceb6d','66607615','852d3b00','7fcad286','23b6149b','c5d37b40','cf2f01f0','c8249d2c','91216817','c82834ee']
foreign=[]
expected={'f52ceb6d':(2,[0,1,2]),'66607615':(3,[1,2,4,5,7,8,10,11]),'852d3b00':(7,[]),'7fcad286':(361,[0,1]),'23b6149b':(365,[12,13]),'c5d37b40':(400,[0,1,2,3]),'cf2f01f0':(208,list(range(16))),'c8249d2c':(2,[4,5,10,11]),'91216817':(228,list(range(20))),'c82834ee':(245,list(range(13)))}
semantic=[]
for commit in commits:
 files=subprocess.check_output(['git','diff-tree','--no-commit-id','--name-only','-r','-z',commit],cwd=R).decode().split('\0')
 for p in files:
  if p and not (p.startswith(('plan/tools/hero_','plan/inventory/主角/','plan/handoffs/仙剑98重制-主角-','resources/pal98-hd/actors/hero-2026-12-05/')) or p in ['plan/STATUS.md','plan/queue/C2-sprites.json','resources/pal98-hd/manifest.json','resources/pal98-hd/actors/npc/manifest.json']):foreign.append({'commit':commit,'path':p})
 group,frames=expected[commit];allowed={f'mgo:{group}:{i}' for i in frames}
 for p in ['resources/pal98-hd/manifest.json','resources/pal98-hd/actors/npc/manifest.json']:
  old=json.loads(subprocess.check_output(['git','show',commit+'^:'+p],cwd=R).decode('utf-8-sig')).get('assets',{});new=json.loads(subprocess.check_output(['git','show',commit+':'+p],cwd=R).decode('utf-8-sig')).get('assets',{})
  semantic.extend({'commit':commit,'path':p,'key':k} for k in set(old)|set(new) if old.get(k)!=new.get(k) and k not in allowed)
result={'registeredFrameCounts':counts,'registeredFrames':sum(counts.values()),'groupsWithNewFrames':sum(v>0 for v in counts.values()),'states':{n:next(u['status'] for u in q if u['id']==f'C2-mgo{n}') for n in ns},'foreignCommittedPaths':foreign,'unexpectedManifestFrameChanges':semantic,'runtimeValidation':'not completed; browser access failed','userConfirmation':'pending'}
(E/'P11-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,ensure_ascii=False));assert not foreign and not semantic
