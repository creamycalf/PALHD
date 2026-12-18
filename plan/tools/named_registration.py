"""Correct only reviewed registration fields, preserving image bytes and anchors."""
from pathlib import Path
import json,hashlib,copy,sys
import numpy as np
R=Path(__file__).resolve().parents[2];H=R/'resources/pal98-hd';E=R/'plan/inventory/立绘人物';sys.path.insert(0,str(R/'pal-25d/tools'));import check_sprites as c
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
policies={177:{0:'scale-foot'},314:{8:'scale-foot'},452:{5:'foot',28:'foot',12:'center-x'},453:{1:'foot',3:'foot'},591:{1:'scale-foot',5:'scale-foot',9:'scale-foot',6:'foot',10:'foot',13:'foot'}}
n=int(sys.argv[1]);a=c.load_assets();o=c.load_orig();prior=rd(E/f'mgo-{n}.json');rows={r['frame']:r for r in prior['flagged']};old={k:copy.deepcopy(v) for k,v in a.items() if k.startswith(f'mgo:{n}:')};hashes={v['image']:sha(H/v['image']) for v in old.values()};new={}
for i,method in policies[n].items():
 key=f'mgo:{n}:{i}';v=copy.deepcopy(a[key]);stats=c.opaque_stats(np.array(c.hd_frame(v)),4);bx,by,bw,bh=v['spriteBounds'];s=1/rows[i]['heightRatio'] if method=='scale-foot' else 1
 if method=='center-x':
  from PIL import Image
  atlas,fs=o[n];f=next(f for f in fs if f['frame']==i);x,y,w,h=f['rect'];im=Image.open(R/'resources/pal98-catalog'/atlas).convert('RGBA').crop((x,y,x+w,y+h));orig=c.opaque_stats(np.array(im),1,drop_shadow=True);dx=(orig['left']+orig['right']-stats['left']-stats['right'])/2;v['spriteBounds']=[bx+dx,by,bw,bh]
 else:
  targetBottom=stats['bottom']-rows[i]['footDelta'];v['spriteBounds']=[bx+bw*(1-s)/2,targetBottom-(stats['bottom']-by)*s,bw*s,bh*s]
 v['reviewEvidence']='plan/inventory/立绘人物/';v['review']='registration corrected; image pixels unchanged; user review pending';new[key]=v
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-立绘人物')
try:
 main=rd(H/'manifest.json');before={}
 for p in [H/'manifest.json']+[H/x for x in main.get('packs',[])]:
  m=rd(p);keys=set(m.get('assets',{}))&set(new)
  if not keys:continue
  before[p.relative_to(H).as_posix()]={k:copy.deepcopy(m['assets'][k]) for k in keys};m['assets'].update({k:new[k] for k in keys});wr(p,m)
finally:lock.unlink()
for path,expect in hashes.items():assert sha(H/path)==expect
c.OUT=E;r=c.check_chunk(n,c.load_assets(),o);wr(E/f'mgo{n}-registration-review.json',{'previousMapping':before,'afterMapping':new,'changedFrames':list(policies[n]),'methods':policies[n],'pixelSHA256':hashes,'imageBytesUnchanged':True,'anchorsUnchanged':all(new[k]['anchor']==old[k]['anchor'] and new[k]['logicalSize']==old[k]['logicalSize'] for k in new),'priorFlags':prior['flagged'],'remainingFlags':r['flagged'],'userConfirmation':'pending'});print(n,[(x['frame'],x['flags']) for x in r['flagged']])
