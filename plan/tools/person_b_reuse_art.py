"""Register only explicitly selected repaired frames, preserving old art/mappings."""
from pathlib import Path
import json,sys,copy,shutil,hashlib,datetime,importlib.util
from PIL import Image
import numpy as np
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd';E=R/'plan/inventory/人物B/reuse'
n=int(sys.argv[1]);frames=[int(x) for x in sys.argv[2].split(',')];src=Path(sys.argv[3]);v=sys.argv[4];prompt=Path(sys.argv[5])
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
s=importlib.util.spec_from_file_location('cs',R/'pal-25d/tools/check_sprites.py');cs=importlib.util.module_from_spec(s);s.loader.exec_module(cs)
im=Image.open(src).convert('RGBA');folder=HD/'actors/npc/reuse-fix-2026-12-06';folder.mkdir(exist_ok=True)
dst=folder/f'mgo-{n:04d}-frames{sys.argv[2].replace(",","-")}-{v}.png'
assert not dst.exists();shutil.copy2(src,dst);shutil.copy2(prompt,dst.with_suffix('.prompt.txt'))
owner='仙剑98重制-人物B '+datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S');held=[]
try:
 for p in [R/'plan/locks/queue.lock',R/'plan/locks/manifest.lock']:
  with p.open('x',encoding='utf-8') as f:f.write(owner)
  held.append(p)
 effective=cs.load_assets();atlas,originals=cs.load_orig()[n];q=rd(R/'plan/queue/C2-sprites.json');u=next(u for u in q if u['target']['mgo']==n)
 allowed={x['frame'] for x in u['checks']['anomalies']};assert set(frames)<=allowed
 changes={};before={};sourceHashes={}
 for i,fr in enumerate(frames):
  key=f'mgo:{n}:{fr}';old=effective[key];before[key]=old;sourceHashes[old['image']]=sha(HD/old['image'])
  box=(round(i*im.width/len(frames)),0,round((i+1)*im.width/len(frames)),im.height);cell=im.crop(box);mask=np.array(cell)[:,:,3]>96;yy,xx=np.where(mask);assert len(xx)>100
  x0,y0,x1,y1=int(xx.min()),int(yy.min()),int(xx.max())+1,int(yy.max())+1
  o=originals[fr];ox,oy,ow,oh=o['rect'];crop=cs.image(cs.CAT/atlas).crop((ox,oy,ox+ow,oy+oh));os=cs.opaque_stats(np.array(crop),1,True)
  h=os['h'];w=h*(x1-x0)/(y1-y0);offset=old['anchor'][1]-o['anchor'][1];center=(os['left']+os['right'])/2+old['anchor'][0]-o['anchor'][0]
  a=copy.deepcopy(old);a.update(image=dst.relative_to(HD).as_posix(),sourceRect=[box[0]+x0,y0,x1-x0,y1-y0],spriteBounds=[round(center-w/2,6),round(os['top']+offset,6),round(w,6),round(h,6)],fit='contain',flipX=False)
  a.pop('fitInsets',None);changes[key]=a
 root=rd(HD/'manifest.json')
 for p in [HD/'manifest.json']+[HD/p for p in root.get('packs',[])]:
  obj=rd(p);changed=False
  for key,a in changes.items():
   if key in obj.get('assets',{}):obj['assets'][key]=a;changed=True
  if changed:wr(p,obj)
 u['status']='generated';u['checks']['reuseReview'].update(imageBytesChanged=True,artRepairFrames=frames,artRepairAttemptsByFrame={str(fr):1 for fr in frames});u['outputs'] +=[dst.relative_to(R).as_posix(),dst.with_suffix('.prompt.txt').relative_to(R).as_posix()]
 u['notes']='仅checks列出的3/4/5帧按11月旧图画风修后背与托盘侧，未重画其余九帧；待本轮检查与目检。';wr(R/'plan/queue/C2-sprites.json',q)
 wr(E/f'mgo{n}-{v}-art-generation.json',{'image':dst.relative_to(R).as_posix(),'sha256':sha(dst),'generatorArtifactPath':str(src),'promptRecord':dst.with_suffix('.prompt.txt').relative_to(R).as_posix(),'frames':frames,'before':before,'after':changes,'sourceSHA256':sourceHashes,'tool':'builtin image_gen','scope':'only selected flagged old-style frames'})
finally:
 for p in reversed(held):
  if p.exists() and p.read_text(encoding='utf-8')==owner:p.unlink()
