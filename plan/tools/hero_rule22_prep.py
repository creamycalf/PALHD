from pathlib import Path
import sys,json,hashlib
from PIL import Image,ImageDraw
R=Path.cwd();sys.path.insert(0,str(R/'pal-25d/tools'));import check_sprites as c
E=R/'plan/inventory/主角/rule22-23';E.mkdir(parents=True,exist_ok=True);D=R/'resources/pal98-hd/actors/hero-A-2026-12-07';D.mkdir(exist_ok=True)
o=c.load_orig()
for n in [194,229,240,438,516,385,417,434,459,533]:
 atlas,fs=o[n];im=c.image(c.CAT/atlas);cols=3 if len(fs)==12 else min(4,len(fs));rows=(len(fs)+cols-1)//cols;out=Image.new('RGB',(cols*240,rows*240),'#777777');dr=ImageDraw.Draw(out)
 for i,f in enumerate(fs):
  x,y,w,h=f['rect'];cr=im.crop((x,y,x+w,y+h));cr.thumbnail((55,55));cr=cr.resize((cr.width*4,cr.height*4),Image.Resampling.NEAREST);xx=i%cols*240;yy=i//cols*240;out.paste(cr,(xx+(240-cr.width)//2,yy+235-cr.height),cr);dr.text((xx+4,yy+4),str(f['frame']),fill='white')
 out.save(E/f'mgo{n}-original.png');print(n,len(fs),f'{cols}x{rows}')
main=R/'resources/pal98-hd/manifest.json';m=json.loads(main.read_text(encoding='utf-8-sig'));paths=[main]+[main.parent/p for p in m.get('packs',[])];(E/'protected-start.json').write_text(json.dumps({str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},indent=2),encoding='utf-8')
