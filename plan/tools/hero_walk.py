"""Owned hero sprite registration; shared writes serialized, old art retained."""
from pathlib import Path
import json, hashlib, shutil, sys, os
from PIL import Image
R=Path(__file__).resolve().parents[2]; H=R/'resources/pal98-hd'; E=R/'plan/inventory/主角'
def rd(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
if sys.argv[1]=='register':
 n=int(sys.argv[2]); frames=list(map(int,sys.argv[3].split(','))); src=Path(sys.argv[4]); version=sys.argv[5]
 folder=H/'actors/hero-2026-12-05'; folder.mkdir(exist_ok=True); E.mkdir(exist_ok=True)
 dst=folder/f'mgo-{n:04d}-{version}.png'; assert not dst.exists(); shutil.copy2(src,dst)
 prompt=Path(os.environ.get('HERO_PROMPT_FILE',str(E/f'mgo{n}-{version}.prompt.txt'))); shutil.copy2(prompt,dst.with_suffix('.prompt.txt'))
 im=Image.open(dst).convert('RGBA'); alpha=im.getchannel('A'); assert alpha.getextrema()[0]==0
 assert sum(alpha.histogram()[:8])/(im.width*im.height)>=0.30,'candidate lacks usable fully transparent background'
 log={'image':dst.relative_to(R).as_posix(),'sha256':sha(dst),'tool':'builtin image_gen','generatorArtifactPath':str(src),'size':list(im.size),'prompt':prompt.relative_to(R).as_posix(),'promptSHA256':sha(prompt),'previous':{},'frames':{}}
 log['integrated']=False;wr(E/f'mgo{n}-{version}-generation.json',log)
 cats=rd(R/'resources/pal98-catalog/mgo/manifest.json'); cat=next(a for a in cats['assets'] if a['chunk']==n)
 columns=int(sys.argv[6]) if len(sys.argv)>6 else len(frames); rows=(len(frames)+columns-1)//columns
 ycuts=[round(k*im.height/rows) for k in range(rows+1)];xcuts=[[round(k*im.width/columns) for k in range(columns+1)] for _ in range(rows)]
 if os.environ.get('HERO_ADAPTIVE_GRID')=='1':
  import numpy as np
  mask=np.array(im.getchannel('A'))>96
  def gap(projection,target,span):
   lo=max(1,round(target-span));hi=min(len(projection)-1,round(target+span));runs=[];start=None
   for k in range(lo,hi+1):
    if projection[k]==0 and start is None:start=k
    if projection[k]!=0 and start is not None:runs.append((start,k-1));start=None
   if start is not None:runs.append((start,hi))
   if not runs:raise ValueError('No clean alpha gap; do not cut through a figure')
   left,right=max(runs,key=lambda z:(z[1]-z[0],-abs((z[0]+z[1])/2-target)));return (left+right)//2
  ycuts=[0]+[gap(mask.sum(axis=1),k*im.height/rows,im.height/rows*.25) for k in range(1,rows)]+[im.height]
  xcuts=[[0]+[gap(mask[ycuts[r]:ycuts[r+1]].sum(axis=0),k*im.width/columns,im.width/columns*.28) for k in range(1,columns)]+[im.width] for r in range(rows)]
  log['extraction']={'method':'split at empty alpha bands; no image content synthesized','rowCuts':ycuts,'columnCutsByRow':xcuts}
 for j,i in enumerate(frames):
  row=j//columns;col=j%columns;rect=(xcuts[row][col],ycuts[row],xcuts[row][col+1],ycuts[row+1]);crop=im.crop(rect); box=crop.getchannel('A').point(lambda x:255 if x>96 else 0).getbbox(); assert box
  if min(box[:2])<=1 or box[2]>=crop.width-1 or box[3]>=crop.height-1:raise ValueError(f'frame {i}: opaque body touches cell boundary; candidate not integrated')
  crop=crop.crop(box); p=folder/f'mgo-{n:04d}-{version}-frame{i:02d}.png'; crop.save(p)
  log['frames'][str(i)]={'image':p.relative_to(H).as_posix(),'sha256':sha(p),'sourceRect':[0,0,*crop.size],'sheetCell':list(rect),'alphaCrop':list(box)}
 lock=R/'plan/locks/manifest.lock'; lock.parent.mkdir(exist_ok=True)
 with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-主角')
 try:
  main=rd(H/'manifest.json')
  for p in [H/'manifest.json']+[H/x for x in main.get('packs',[])]:
   m=rd(p); change=False
   for i in frames:
    k=f'mgo:{n}:{i}'
    if k not in m.get('assets',{}):continue
    a=m['assets'][k]; log['previous'].setdefault(p.relative_to(H).as_posix(),{})[k]=dict(a)
    new=log['frames'][str(i)]; a.update({k:new[k] for k in ['image','sourceRect']})
    f=cat['frames'][i]; x,y,w,h=f['rect']; orig=Image.open(R/'resources/pal98-catalog'/cat['atlas']).crop((x,y,x+w,y+h)); l,t,r,b=orig.getchannel('A').getbbox(); height=b-t-2; width=height*new['sourceRect'][2]/new['sourceRect'][3]
    if len(sys.argv)<8 or sys.argv[7]!='preserve':a.update(spriteBounds=[(l+r-width)/2,t,width,height],fit='contain');a.pop('flipX',None)
    a.update(review='registered; technical and visual review pending',reviewEvidence='plan/inventory/主角/',sourceSHA256=new['sha256']);change=True
   if change:wr(p,m)
  qp=R/'plan/queue/C2-sprites.json'; before=qp.read_bytes(); q=rd(qp); u=next(u for u in q if u['target']['mgo']==n); assert u['category']=='hero'
  u.setdefault('history',[]).append({k:u.get(k) for k in ['status','outputs','checks','notes']});u.update(status='review',checks={'registration':'registered','technicalValidation':'pending','visualReview':'pending','userConfirmation':'pending'},notes='主角窗口：只替换指定剧情帧，原步态1、0、2、0；旧图与映射保留。'); u.setdefault('outputs',[]).extend([dst.relative_to(R).as_posix(),f'plan/inventory/主角/mgo{n}-{version}-generation.json'])
  assert qp.read_bytes()==before;wr(qp,q);assert rd(qp)==q
 finally:lock.unlink()
 log['integrated']=True;wr(E/f'mgo{n}-{version}-generation.json',log);print(dst)
