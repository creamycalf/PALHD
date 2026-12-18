from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
R=Path(__file__).resolve().parents[2]; O=R/'plan/scratch/G0-01'
paths=['resources/pal98-hd/battle-party/xiaoyao-compact-v1/f0-3-6.png','resources/pal98-hd/actors/xiaoyao-walk-compact-v2.png','resources/pal98-catalog/rgm/0001.png','resources/pal98-catalog/rgm/0012.png','resources/pal98-catalog/mgo/0003.png','resources/pal98-hd/characters/zhao-linger-canonical-v2.png']
s=Image.new('RGB',(1200,800),(70,73,75)); d=ImageDraw.Draw(s)
for i,p in enumerate(paths):
 im=Image.open(R/p).convert('RGBA'); im.thumbnail((390,365))
 x=i%3*400; y=i//3*400+30
 s.paste(im,(x+(390-im.width)//2,y),im)
 d.text((x,y-24),Path(p).name,fill='white')
s.save(O/'character-inputs.jpg')
