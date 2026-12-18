"""Read-only queue/catalog preview for all NPC-plain candidates."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/人物B'
q=json.loads((R/'plan/queue/C2-sprites.json').read_text(encoding='utf-8-sig'))
cat=json.loads((R/'resources/pal98-catalog/mgo/manifest.json').read_text(encoding='utf-8-sig'))
aa={a['chunk']:a for a in cat['assets']}
units=sorted([u for u in q if u.get('category')=='npc-plain'],key=lambda u:u['target']['mgo'])
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',14)
for start in range(0,len(units),70):
 part=units[start:start+70];im=Image.new('RGB',(1400,((len(part)+9)//10)*175),(65,68,70));d=ImageDraw.Draw(im)
 for i,u in enumerate(part):
  n=u['target']['mgo'];a=aa.get(n);xx=i%10*140;yy=i//10*175
  if not a:continue
  f=a['frames'][0];x,y,w,h=f['rect'];src=Image.open(R/'resources/pal98-catalog'/a['atlas']).convert('RGBA').crop((x,y,x+w,y+h));scale=min(3,112/max(w,h));src=src.resize((max(1,round(w*scale)),max(1,round(h*scale))),Image.Resampling.NEAREST)
  im.paste(src,(xx+15,yy+35),src);d.text((xx+3,yy+2),f'{n} 章{u["chapter"]} {len(a["frames"])}帧',font=font,fill='white')
 im.save(E/f'全部路人候选-{start//70+1}.jpg')
print('npc-plain candidates',len(units))
