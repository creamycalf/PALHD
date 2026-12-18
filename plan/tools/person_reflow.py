"""Preserve original RLE transparent offsets for airborne/seated story actions."""
from pathlib import Path
import json,sys
from PIL import Image
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd';n=int(sys.argv[1])
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
cat=rd(R/'resources/pal98-catalog/mgo/manifest.json');a=next(a for a in cat['assets'] if a['chunk']==n);im=Image.open(R/'resources/pal98-catalog'/a['atlas']).convert('RGBA');bounds={}
for f in a['frames']:
 x,y,w,h=f['rect'];bounds[f['id']]=im.crop((x,y,x+w,y+h)).getchannel('A').getbbox()
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-人物 2026-12-04')
try:
 main=rd(HD/'manifest.json');evidence={}
 for p in [HD/'manifest.json']+[HD/x for x in main.get('packs',[])]:
  m=rd(p);changed=False
  for key,b in bounds.items():
   v=m.get('assets',{}).get(key)
   if not v or 'story-2026-12-04' not in v['image']:continue
   l,t,r,bt=b;dh=max(1,bt-t-2);sw,sh=v['sourceRect'][2:];dw=round(dh*sw/sh,3);new=[(l+r-dw)/2,t,dw,dh]
   evidence.setdefault(p.relative_to(HD).as_posix(),{})[key]={'previous':v['spriteBounds'],'originalRawBounds':b,'new':new};v['spriteBounds']=new;changed=True
  if changed:wr(p,m)
 wr(R/f'plan/inventory/人物/mgo{n}-original-offset-placement.json',evidence)
finally:lock.unlink()
print('preserved original RLE offsets',n)
