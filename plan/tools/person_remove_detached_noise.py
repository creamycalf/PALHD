"""Remove generated detached artifacts only for explicitly prop-free edited frames."""
from pathlib import Path
from collections import deque
import json,sys,hashlib
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd';n=int(sys.argv[1]);version=sys.argv[2]
assert n in [193,627],'only audited prop-free groups193/627 are supported'
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
main=rd(HD/'manifest.json');changes={};proof=[]
for key,v in main['assets'].items():
 if not key.startswith(f'mgo:{n}:') or f'-{version}-frame' not in v['image']:continue
 src=HD/v['image'];im=Image.open(src).convert('RGBA');arr=np.array(im);h,w=arr.shape[:2];data=bytearray((arr[:,:,3]>96).tobytes());best=[]
 for start in range(h*w):
  if not data[start]:continue
  data[start]=0;todo=deque([start]);part=[]
  while todo:
   k=todo.popleft();part.append(k);x=k%w
   for p in ((k-1 if x else -1),(k+1 if x<w-1 else -1),k-w,k+w):
    if 0<=p<h*w and data[p]:data[p]=0;todo.append(p)
  if len(part)>len(best):best=part
 mask=np.zeros(h*w,dtype=bool);mask[best]=True;mask=mask.reshape(h,w);removed=int(((arr[:,:,3]>96)&~mask).sum())
 if removed==0:continue
 arr[:,:,3][~mask]=0;out=Image.fromarray(arr);box=out.getchannel('A').getbbox();out=out.crop(box);dst=src.with_stem(src.stem+'-clean');assert not dst.exists();out.save(dst);changes[v['image']]={'image':dst.relative_to(HD).as_posix(),'sourceRect':[0,0,out.width,out.height]};proof.append({'key':key,'source':v['image'],'output':changes[v['image']],'removedPixels':removed,'sha256':hashlib.sha256(dst.read_bytes()).hexdigest()})
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-人物 2026-12-05')
try:
 for p in [HD/'manifest.json']+[HD/x for x in main.get('packs',[])]:
  m=rd(p);hit=False
  for key,v in m['assets'].items():
   if v['image'] in changes and key.startswith(f'mgo:{n}:'):v.update(changes[v['image']]);hit=True
  if hit:wr(p,m)
finally:lock.unlink()
wr(R/f'plan/inventory/人物/expressions/mgo{n}-{version}-noise-cleanup.json',proof);print(proof)
