from pathlib import Path
import json,hashlib,copy,sys
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];H=R/'resources/pal98-hd';E=R/'plan/inventory/立绘人物';D=H/'battle-party/yueru-2026-12-06'
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
prep=rd(E/'f2-v1-preparation.json');im=Image.open(D/'f2-v1.png').convert('RGBA');mask=np.array(im.getchannel('A'))>96
assert sum(im.getchannel('A').histogram()[:8])/(im.width*im.height)>.30
def gap(proj,t,span):
 z=[i for i in range(max(1,int(t-span)),min(len(proj)-1,int(t+span))) if proj[i]==0];assert z,'no clear cutting gap';runs=[]
 for i in z:
  if not runs or i>runs[-1][-1]+1:runs.append([i])
  else:runs[-1].append(i)
 best=max(runs,key=lambda a:(len(a),-abs(sum(a)/len(a)-t)));return best[len(best)//2]
yc=[0,gap(mask.sum(axis=1),im.height/2,im.height*.12),im.height];m=rd(H/'manifest.json');cat=next(a for a in rd(R/'resources/pal98-catalog/f/manifest.json')['assets'] if a['chunk']==2);atlas=Image.open(R/'resources/pal98-catalog'/cat['atlas']);new={};cuts=[]
for row in range(2):
 xc=[0]+[gap(mask[yc[row]:yc[row+1]].sum(axis=0),i*im.width/5,im.width*.06) for i in range(1,5)]+[im.width]
 for col in range(5):
  i=row*5+col;rect=[xc[col],yc[row],xc[col+1],yc[row+1]];crop=im.crop(rect);box=crop.getchannel('A').point(lambda x:255 if x>96 else 0).getbbox();assert box and min(box[:2])>1 and box[2]<crop.width-1 and box[3]<crop.height-1;crop=crop.crop(box);p=D/f'f2-v1-frame{i:02d}.png';assert not p.exists();crop.save(p);cuts.append({'frame':i,'cell':rect,'crop':box,'sha256':sha(p)})
  f=cat['frames'][i];x,y,w,h=f['rect'];orig=atlas.crop((x,y,x+w,y+h));sys.path.insert(0,str(R/'pal-25d/tools'));import check_sprites as c
  stats=c.opaque_stats(np.array(orig.convert('RGBA')),1,drop_shadow=True);l,t,r,b=orig.getchannel('A').getbbox();height=stats['h'];bottom=stats['bottom'];width=height*crop.width/crop.height;old=prep['oldMapping'][f'f:2:{i}'];v=copy.deepcopy(old);v.update(image=p.relative_to(H).as_posix(),sourceRect=[0,0,*crop.size],spriteBounds=[(l+r-width)/2,bottom-height,width,height],fit='contain',review='registered; battle and user review pending',reviewEvidence='plan/inventory/立绘人物/');v.pop('fitInsets',None);v.pop('flipX',None);new[f'f:2:{i}']=v
for path,expect in prep['protectedImageSHA256'].items():assert sha(H/path)==expect
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-立绘人物')
try:
 before={}
 for p in [H/'manifest.json']+[H/x for x in m.get('packs',[])]:
  data=rd(p);keys=set(data.get('assets',{}))&set(new)
  if not keys:continue
  before[p.relative_to(H).as_posix()]={k:data['assets'][k] for k in keys};data['assets'].update({k:new[k] for k in keys});wr(p,data)
 qp=R/'plan/queue/C3-battle-sprites.json';raw=qp.read_bytes();q=rd(qp);u=next(u for u in q if u['id']=='C3-f2');u.setdefault('history',[]).append({k:u.get(k) for k in ['status','outputs','checks','notes']});u.update(status='review',attempts=u.get('attempts',0)+1,outputs=['resources/pal98-hd/battle-party/yueru-2026-12-06/f2-v1.png','plan/inventory/立绘人物/f2-v1-generation.json'],checks={'registration':'registered','technicalValidation':'pending','visualReview':'pending','userConfirmation':'pending'},notes='立绘人物P01：按双金样新版本重画；旧F2十帧及F0源图哈希不变。');assert qp.read_bytes()==raw;wr(qp,q);assert rd(qp)==q
finally:lock.unlink()
wr(E/'f2-v1-generation.json',{'image':(D/'f2-v1.png').relative_to(R).as_posix(),'sha256':sha(D/'f2-v1.png'),'prompt':'plan/inventory/立绘人物/f2-v1.prompt.txt','tool':'builtin image_gen','sourceReferences':prep['sourceReferences'],'referenceSHA256':prep['referenceSHA256'],'previousMapping':before,'frames':cuts,'oldImagesUnchanged':True,'integrated':True});print('F2 registered; ten frames; frozen source images unchanged')
