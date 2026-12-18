import json, hashlib
from pathlib import Path
from PIL import Image, ImageDraw
R=Path(__file__).resolve().parents[2]
OUT=R/'plan/scratch/G0-01'
OUT.mkdir(parents=True,exist_ok=True)
man=json.loads((R/'resources/pal98-hd/scenes/manifest.json').read_text(encoding='utf-8'))
targets=[(1,1056,640),(10,1008,1320),(4,800,800),(6,864,944)]
sheet=Image.new('RGB',(1200,1600),(24,24,24)); d=ImageDraw.Draw(sheet)
meta=[]
for row,(n,x,y) in enumerate(targets):
    w=h=384
    orig=Image.open(R/f'resources/pal98-reference/map-{n}-composite-full.png').convert('RGB').crop((x+16,y+32,x+16+w,y+32+h))
    orig.save(OUT/f'map{n}-original.png')
    comp=Image.new('RGB',(w,h))
    sources=[]
    for s in man['segments']:
        if s.get('map')!=n or s.get('active') is False: continue
        if x>=s['x']+s['width'] or y>=s['y']+s['height'] or x+w<=s['x'] or y+h<=s['y']: continue
        im=Image.open(R/'resources/pal98-hd'/s['image']).convert('RGB')
        sx=im.width/s['width']; sy=im.height/s['height']
        box=((x-s['x'])*sx,(y-s['y'])*sy,(x+w-s['x'])*sx,(y+h-s['y'])*sy)
        patch=im.transform((w,h),Image.Transform.EXTENT,box,Image.Resampling.BICUBIC)
        # Only paste covered coordinates, preserving earlier layers outside this segment.
        bounds=(max(0,s['x']-x),max(0,s['y']-y),min(w,s['x']+s['width']-x),min(h,s['y']+s['height']-y))
        comp.paste(patch.crop(bounds),bounds[:2]); sources.append(s['image'])
    comp.save(OUT/f'map{n}-existing.png')
    mask=Image.open(R/f'pal-25d/data/deco/map{n}-deco-preview.png').convert('RGB').crop((x,y,x+w,y+h))
    mask.save(OUT/f'map{n}-deco.png')
    for col,im in enumerate([orig,comp,mask]): sheet.paste(im.resize((384,384)),(col*400,row*400+16))
    d.text((0,row*400),f'map{n}: original | existing HD | deco; world {x},{y},384,384',fill='white')
    meta.append(dict(map=n,x=x,y=y,width=w,height=h,worldOriginInFull=[16,32],sources=sources))
(OUT/'targets.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
sheet.save(OUT/'inputs.jpg')
print(OUT/'inputs.jpg')
