from pathlib import Path
import json,importlib.util,hashlib
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/人物B/rule19'
s=importlib.util.spec_from_file_location('cs',R/'pal-25d/tools/check_sprites.py');cs=importlib.util.module_from_spec(s);s.loader.exec_module(cs)
a=cs.load_assets();orig=cs.load_orig();before=json.loads((E/'baseline.json').read_text(encoding='utf-8'))['assets']
assert all(a[k]==v for k,v in before.items()),'runtime mapping changed'
A=Image.open(R/'resources/pal98-hd/actors/hero-samples-2026-12-07/李逍遥-mgo2-AB-v2.png').convert('RGBA').crop((90,0,240,255))
A=A.crop(A.getchannel('A').getbbox())
im=Image.open(E/'mgo443-v1.png').convert('RGBA');new=[]
for i in range(12):
 box=(round(i%3*im.width/3),round(i//3*im.height/4),round((i%3+1)*im.width/3),round((i//3+1)*im.height/4))
 c=im.crop(box);c=c.crop(c.getchannel('A').getbbox());new.append(c)
at,fs=orig[443]
for page in range(3):
 out=Image.new('RGB',(1200,1000),(70,75,80));d=ImageDraw.Draw(out)
 for col,t in enumerate(['ORIGINAL','CURRENT','CANDIDATE','CANDIDATE + A (same logical scale)']):d.text((col*300+5,8),t,fill='white')
 for row in range(4):
  i=page*4+row;f=fs[i];x,y,w,h=f['rect'];o=cs.image(cs.CAT/at).crop((x,y,x+w,y+h));o=o.crop(o.getchannel('A').getbbox());v=a[f'mgo:443:{i}'];old=cs.hd_frame(v);old=old.crop(old.getchannel('A').getbbox());height=h*4
  for col,c in enumerate([o,old,new[i],new[i]]):
   c=c.copy();c.thumbnail((140,height));
   if col in [0,2,3]:c=c.resize((max(1,round(c.width*height/c.height)),height))
   out.paste(c,(col*300+15,55+row*235+200-c.height),c)
  hero=A.copy();hero.thumbnail((130,192));out.paste(hero,(1060,55+row*235+200-hero.height),hero);d.text((5,35+row*235),f'frame {i}',fill='white')
 out.save(E/f'mgo443-comparison-p{page+1}.jpg')
for n in [100,446]:
 out=Image.new('RGB',(650,320),(70,75,80));d=ImageDraw.Draw(out)
 c=cs.hd_frame(a[f'mgo:{n}:0']);out.paste(c,(20,280-c.height),c);hero=A.copy();hero.thumbnail((140,192));out.paste(hero,(250,280-hero.height),hero);d.text((10,295),f'mgo{n} unchanged | A reference',fill='white');out.save(E/f'mgo{n}-A-review.jpg')
(E/'mapping-audit.json').write_text(json.dumps({'runtimeMappingsUnchanged':True,'keysChecked':len(before),'candidateIntegrated':False},indent=2)+'\n',encoding='utf-8')
