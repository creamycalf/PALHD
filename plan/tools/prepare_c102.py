from pathlib import Path
import json, hashlib
from PIL import Image, ImageDraw, ImageFont
R=Path(__file__).resolve().parents[2]
E=R/'plan/inventory/C1-02'; E.mkdir(parents=True,exist_ok=True)
S=R/'plan/scratch/C1-02'; S.mkdir(parents=True,exist_ok=True)
q=json.loads((R/'plan/queue/C1-bible.json').read_text(encoding='utf-8'))
units=sorted([u for u in q if u.get('chapter')==1 and u['status']=='todo'],key=lambda u:u['order'])
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
sheet=Image.new('RGB',(1560,1000),(65,68,70)); d=ImageDraw.Draw(sheet)
for i,u in enumerate(units):
 name=u['target']['name']; im=Image.open(R/u['sourceReferences'][0]).convert('RGBA'); im.thumbnail((230,290))
 x=i%3*520; y=i//3*500; d.text((x+5,y+5),name+' / HD RGM '+str(u['target']['rgm'][0]),font=font,fill='white'); sheet.paste(im,(x+10,y+40),im)
 for j,n in enumerate(u['target']['mgoCandidates'][:4]):
  a=Image.open(R/f'resources/pal98-catalog/mgo/{n:04d}.png').convert('RGBA'); a.thumbnail((500,70))
  d.text((x+5,y+340+j*36),str(n),font=font,fill='white'); a.thumbnail((450,34)); sheet.paste(a,(x+60,y+340+j*36),a)
sheet.save(E/'identity-inputs.jpg',quality=90)
base={p.relative_to(R).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (R/'resources/pal98-hd').rglob('*') if p.is_file() and p.suffix.lower() not in ['.json','.txt']}
(E/'baseline-sha256.json').write_text(json.dumps(base,ensure_ascii=False,indent=2),encoding='utf-8')
print('Prepared',len(units),'bibles; protected baseline',len(base))
