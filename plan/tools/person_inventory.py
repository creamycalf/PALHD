"""Read original chapter 1/2 event sprites; create review inventory only."""
from pathlib import Path
import json,struct
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[2]
E=R/'plan/inventory/人物';E.mkdir(exist_ok=True)
b=(R/'resources/pal98-runtime/sss.mkf').read_bytes()
def chunk(n):
 a,z=struct.unpack_from('<II',b,n*4);return b[a:z]
sc,ev=chunk(1),chunk(0)
groups={}
for s in range(48):
 start=struct.unpack_from('<H',sc,s*8+6)[0];end=struct.unpack_from('<H',sc,(s+1)*8+6)[0]
 for e in range(start,end):
  n=struct.unpack_from('<H',ev,e*32+16)[0]
  if n:groups.setdefault(n,[]).append({'scene':s+1,'event':e+1,'chapter':1 if s<=20 else 2})
cat=json.loads((R/'resources/pal98-catalog/mgo/manifest.json').read_text(encoding='utf-8'))
assets={a['chunk']:a for a in cat['assets']}
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',14)
nums=sorted(groups)
for start in range(0,len(nums),80):
 part=nums[start:start+80];out=Image.new('RGB',(1440,((len(part)+11)//12)*145),(65,68,70));d=ImageDraw.Draw(out)
 for i,n in enumerate(part):
  a=assets.get(n)
  if not a:continue
  f=a['frames'][0];x,y,w,h=f['rect'];im=Image.open(R/'resources/pal98-catalog'/a['atlas']).convert('RGBA').crop((x,y,x+w,y+h));im.thumbnail((108,112));im=im.resize((max(1,im.width*min(3,108//im.width)),max(1,im.height*min(3,108//im.width))),Image.Resampling.NEAREST)
  xx=i%12*120;yy=i//12*145;d.text((xx+3,yy+2),f'{n} / 第{groups[n][0]["chapter"]}章',font=font,fill='white');out.paste(im,(xx+4,yy+27),im)
 out.save(E/f'原版人物候选-{start//80+1}.jpg')
(E/'event-sprite-inventory.json').write_text(json.dumps(groups,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('event sprite groups',len(groups))
