"""Check a pending G0 candidate with the existing checker without enabling it in game."""
import argparse, json, sys, shutil, hashlib
from pathlib import Path
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(R/'pal-25d/tools'))
from check_region import check
ap=argparse.ArgumentParser(); ap.add_argument('map',type=int); ap.add_argument('source'); ap.add_argument('--version',type=int,default=1)
a=ap.parse_args(); n=a.map; v=a.version
t=next(t for t in json.loads((R/'plan/scratch/G0-01/targets.json').read_text()) if t['map']==n)
out=R/f'resources/pal98-hd/scenes/G0-map{n}-v{v}.png'
assert not out.exists(),out
shutil.copy2(a.source,out)
im=Image.open(out); im.load()
depth=json.loads((R/f'pal-25d/data/map{n}-depth.json').read_text(encoding='utf-8'))
s={k:t[k] for k in ['map','x','y','width','height']}
s.update(id=f'G0-map{n}-v{v}',image=out.relative_to(R/'resources/pal98-hd').as_posix(),active=False,feather=16,generatedSize=list(im.size),pixelsPerLogicalPixel=[im.width/t['width'],im.height/t['height']],sourceMapChunkSHA256=depth['sourceMapChunkSHA256'],sha256=hashlib.sha256(out.read_bytes()).hexdigest(),tool='builtin image_gen',review='pending-user-golden-confirmation',worldOriginInFull=[16,32],sourceImages=t['sources'])
comp=Image.open(R/f'resources/pal98-reference/map-{n}-composite-full.png').convert('RGB')
res,sheet=check(s,comp,np.ones((2048,2048),dtype=bool))
e=R/'plan/inventory/G0-01'; e.mkdir(parents=True,exist_ok=True)
sheet.thumbnail((1600,1600)); sheet.save(e/f'map{n}-v{v}-registration.jpg')
res.update(sheet=f'plan/inventory/G0-01/map{n}-v{v}-registration.jpg',density=s['pixelsPerLogicalPixel'],densityPass=min(s['pixelsPerLogicalPixel'])>=2.5,method='Existing pal-25d/tools/check_region.py check() on full candidate visibility; candidate stays inactive')
(e/f'map{n}-v{v}-checks.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf-8')
(e/f'map{n}-v{v}-segment.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:res[k] for k in ['id','verdict','badTiles','judged','maxShift','densityPass']},ensure_ascii=False))
