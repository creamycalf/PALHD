"""Reuse the existing opposite-facing old frames; edit registrations only."""
from pathlib import Path
import json,copy,datetime,importlib.util,numpy as np
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd';E=R/'plan/inventory/人物B/reuse'
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
s=importlib.util.spec_from_file_location('cs',R/'pal-25d/tools/check_sprites.py');cs=importlib.util.module_from_spec(s);s.loader.exec_module(cs)
owner='仙剑98重制-人物B '+datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S');held=[]
try:
 for p in [R/'plan/locks/queue.lock',R/'plan/locks/manifest.lock']:
  with p.open('x',encoding='utf-8') as f:f.write(owner)
  held.append(p)
 assets=cs.load_assets();atlas,frames=cs.load_orig()[410];log=rd(E/'mgo410-registration.json');changes={}
 for dest,src in [(3,6),(4,7),(5,8)]:
  key=f'mgo:410:{dest}';source=assets[f'mgo:410:{src}'];a=copy.deepcopy(log['patches'][key]['before'])
  for field in ['image','sourceRect','fit','fitInsets']:
   if field in source:a[field]=copy.deepcopy(source[field])
   else:a.pop(field,None)
  a['flipX']=not source.get('flipX',False)
  o=frames[dest];x,y,w,h=o['rect'];original=cs.image(cs.CAT/atlas).crop((x,y,x+w,y+h));os=cs.opaque_stats(np.array(original),1,True)
  hs=cs.opaque_stats(np.array(cs.hd_frame(a)),cs.SC);factor=os['h']/hs['h'];bx,by,bw,bh=a['spriteBounds'];bottom=os['bottom']+a['anchor'][1]-o['anchor'][1]
  a['spriteBounds']=[round(bx+bw*(1-factor)/2,6),round(bottom-(hs['bottom']-by)*factor,6),round(bw*factor,6),round(bh*factor,6)]
  changes[key]=a;log['patches'][key]['after']=a;log['patches'][key]['mirroredExistingFrame']=f'mgo:410:{src}'
 root=rd(HD/'manifest.json')
 for p in [HD/'manifest.json']+[HD/p for p in root.get('packs',[])]:
  obj=rd(p);changed=False
  for k,a in changes.items():
   if k in obj.get('assets',{}):obj['assets'][k]=a;changed=True
  if changed:wr(p,obj)
 q=rd(R/'plan/queue/C2-sprites.json');u=next(u for u in q if u['target']['mgo']==410)
 note='仅修登记：3/4/5帧分别复用组内6/7/8帧sourceRect并flipX镜像，恢复左后背；按原可见高度调整spriteBounds，修正背向矮小/抖动。6/7/8及图像字节均未修改，无生图。未用户按章确认。'
 u['status']='accepted-auto';u['notes']=note;u['checks']['reuseReview']['mirrorSourceFrames']={'3':6,'4':7,'5':8};log['note']=note
 wr(R/'plan/queue/C2-sprites.json',q);wr(E/'mgo410-registration.json',log)
finally:
 for p in reversed(held):
  if p.exists() and p.read_text(encoding='utf-8')==owner:p.unlink()
