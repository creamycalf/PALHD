import json
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont
R=Path(__file__).resolve().parents[2]; E=R/'plan/inventory/G0-01'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
s=Image.new('RGB',(1500,1400),(36,38,40)); d=ImageDraw.Draw(s)
for i,(n,v) in enumerate([(1,2),(10,2),(4,1),(6,3)]):
 x=i%2*750; y=i//2*440
 d.text((x+8,y+8),f'G0-map{n} v{v} · 配准通过 · 待用户确认（原版 / 候选）',font=font,fill='white')
 for j,im in enumerate([Image.open(E/f'map{n}-original.png'),Image.open(R/f'resources/pal98-hd/scenes/G0-map{n}-v{v}.png')]):
  s.paste(im.convert('RGB').resize((368,368)),(x+j*375,y+44))
for i,name in enumerate(['李逍遥','赵灵儿']):
 im=Image.open(R/f'resources/pal98-hd/characters/bible/{name}-v1.png').convert('RGB')
 im=ImageOps.contain(im,(740,490)); s.paste(im,(i*750,920))
 d.text((i*750+8,884),name+(' v1 · 用户已确认' if i==0 else ' v1 · 返修：去掉背面中央长发，保留两侧发束'),font=font,fill='white')
s.save(E/'batch-review.jpg',quality=90)
print(E/'batch-review.jpg')
