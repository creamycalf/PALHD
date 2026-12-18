from pathlib import Path
import json,sys,math
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/主角';cat=json.loads((R/'resources/pal98-catalog/mgo/manifest.json').read_text(encoding='utf-8'))
for arg in sys.argv[1:]:
 n=int(arg);a=next(a for a in cat['assets'] if a['chunk']==n);fs=a['frames'];cols=5 if len(fs)>16 else 4;cw=max(f['rect'][2]*6+16 for f in fs);ch=max(f['rect'][3]*6+30 for f in fs)
 out=Image.new('RGBA',(cols*cw,math.ceil(len(fs)/cols)*ch),(65,68,70));d=ImageDraw.Draw(out);im=Image.open(R/'resources/pal98-catalog'/a['atlas'])
 for j,f in enumerate(fs):
  x,y,w,h=f['rect'];crop=im.crop((x,y,x+w,y+h)).resize((w*6,h*6),Image.Resampling.NEAREST);xx=j%cols*cw;yy=j//cols*ch;out.alpha_composite(crop,(xx,yy+24));d.text((xx,yy),str(n)+':'+str(f['frame']),fill='white')
 out.save(E/f'mgo{n}-original6x.png');print(n,len(fs),out.size)
