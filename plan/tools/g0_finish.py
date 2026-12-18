"""Register G0 pending candidates without enabling them or changing prior assets."""
import json, shutil, hashlib
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw
R=Path(__file__).resolve().parents[2]; S=R/'plan/scratch/G0-01'; E=R/'plan/inventory/G0-01'; HD=R/'resources/pal98-hd'
WIN='仙剑98重制-G0-定标-01'
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def write(p,v): p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def locked_write(p,obj):
 lock=R/'plan/locks/manifest.lock'; lock.parent.mkdir(parents=True,exist_ok=True)
 with lock.open('x',encoding='utf-8') as f: f.write(WIN+' '+datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
 try: write(p,obj)
 finally: lock.unlink()
config=read(S/'finish-config.json'); q=read(R/'plan/queue/G0-golden.json')
for unit in q:
 if unit['id'] not in config: continue
 c=config[unit['id']]; v=c['version']; key=c['key']; prompt=(S/f'{key}.prompt.txt').read_text(encoding='utf-8')
 unit['attempts']=c['calls']; unit['status']=c.get('status','review'); unit['notes']=c['notes']; unit['checks']={'registration':'registered','userConfirmation':c.get('confirmation','pending'),'integration':'inactive-candidate'}
 if unit['type']=='map-region':
  n=unit['target']['map']; seg=read(E/f'map{n}-v{v}-segment.json'); checks=read(E/f'map{n}-v{v}-checks.json')
  assert checks['densityPass'] and checks['verdict']=='pass'
  pp=HD/f'scenes/G0-map{n}-v{v}.prompt.txt'; pp.write_text(prompt,encoding='utf-8')
  seg.update(prompt=prompt,promptRecord={'file':pp.relative_to(HD).as_posix()},review='pending-user-golden-confirmation',active=False)
  seg['originalCropSHA256']=sha(S/f'map{n}-original.png'); seg['decoSHA256']=sha(S/f'map{n}-deco.png')
  mf=HD/'scenes/manifest.json'; m=read(mf); assert not any(x['id']==seg['id'] for x in m['segments']); m['segments'].append(seg); locked_write(mf,m)
  unit['target'].update({k:seg[k] for k in ['x','y','width','height']}); unit['target']['planningOnly']=False
  unit['checks'].update(checks); unit['checks']['aiReview']=c['aiReview']; unit['checks']['userConfirmation']='pending'
  unit['outputs']=['resources/pal98-hd/'+seg['image'],str(pp.relative_to(R).as_posix()),checks['sheet']]
  for tag in ['original','existing','deco']: shutil.copy2(S/f'map{n}-{tag}.png',E/f'map{n}-{tag}.png')
  shutil.copy2(R/f'pal-25d/data/map{n}-depth.json',E/f'map{n}-depth.json')
  shutil.copy2(R/f'pal-25d/data/deco/map{n}-deco.json',E/f'map{n}-deco-metadata.json')
  lp=R/f'pal-25d/data/lights/map{n}.json'
  if not lp.exists(): write(lp,{'map':n,'lights':[],'windows':{},'review':'draft-pending; no new light source confirmed in G0 crop'})
 else:
  name=unit['target']['name']; out=HD/f'characters/bible/{name}-v{v}.png'; out.parent.mkdir(parents=True,exist_ok=True); assert not out.exists(); shutil.copy2(c['source'],out)
  im=Image.open(out); im.load(); pp=out.with_suffix('.prompt.txt'); pp.write_text(prompt,encoding='utf-8')
  data={'id':unit['id'],'name':name,'status':c.get('status','review'),'golden':c.get('status')=='accepted','image':out.relative_to(HD).as_posix(),'sha256':sha(out),'size':list(im.size),'proportionTarget':'User-selected Li Xiaoyao bible v1 Q-style silhouette; original body proportions no longer required; frozen assets unchanged.','identity':c['identity'],'palette':c['palette'],'views':['front','side','back'],'sourceReferences':c['refs'],'sourceSHA256':{p:sha(R/p) for p in c['refs']},'prompt':prompt,'tool':'builtin image_gen','checks':c['aiReview'],'userConfirmation':c.get('confirmation','pending'),'frozenAssetsModified':False}
  dp=out.parent/f'{name}.json'; write(dp,data)
  mf=out.parent/'manifest.json'; m=read(mf) if mf.exists() else {'version':1,'candidates':[]}
  m['candidates'].append({'id':unit['id'],'image':out.relative_to(HD).as_posix(),'active':False,'sha256':sha(out),'data':{'file':dp.relative_to(HD).as_posix()},'promptRecord':{'file':pp.relative_to(HD).as_posix()},'review':c.get('status','review'),'golden':c.get('status')=='accepted'}); locked_write(mf,m)
  unit['checks'].update({'size':list(im.size),'decode':'pass','aiReview':c['aiReview'],'runtimeSpriteChecks':'not applicable: separate bible sheet; sprites unchanged'})
  unit['outputs']=[p.relative_to(R).as_posix() for p in [out,dp,pp]]
write(R/'plan/queue/G0-golden.json',q)
write(E/'targets.json',read(S/'targets.json'))
print('Registered',len(config),'pending review candidates; game enablement unchanged')
