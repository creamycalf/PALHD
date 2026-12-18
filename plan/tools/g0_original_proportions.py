import json
from pathlib import Path
from PIL import Image, ImageDraw
R=Path(__file__).resolve().parents[2]; O=R/'plan/scratch/G0-01'
m=json.loads((R/'resources/pal98-catalog/mgo/manifest.json').read_text(encoding='utf-8'))
chunks=m['assets']
for n in [2,3]:
 c=next(c for c in chunks if c['chunk']==n)
 im=Image.open(R/'resources/pal98-catalog'/c['atlas']).convert('RGBA')
 # First neutral frame in each original direction; preserve exact pixel aspect.
 fs=c['frames']; chosen=[fs[i] for i in [0,3,6,9] if i<len(fs)]
 s=Image.new('RGB',(1200,400),(70,73,75)); d=ImageDraw.Draw(s)
 for i,f in enumerate(chosen):
  x,y,w,h=f['rect']; p=im.crop((x,y,x+w,y+h)); p.thumbnail((240,320)); p=p.resize((w*5,h*5),Image.Resampling.NEAREST)
  s.paste(p,(i*300+20,40),p); d.text((i*300+10,8),f"mgo:{n}:{f['frame']} original {w}x{h}",fill='white')
 s.save(O/f'original-mgo{n}-proportions.png')
