from pathlib import Path
import sys,json
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[2];H=R/'resources/pal98-hd';E=R/'plan/inventory/立绘人物';sys.path.insert(0,str(R/'pal-25d/tools'));import check_sprites as c
a=c.load_assets()
def draw(k):
 v=a[k];sx,sy,sw,sh=v['sourceRect'];im=Image.open(H/v['image']).convert('RGBA').crop((sx,sy,sx+sw,sy+sh));bx,by,bw,bh=v['spriteBounds'];scale=3;canvas=Image.new('RGBA',(200,240));canvas.alpha_composite(im.resize((round(bw*scale),round(bh*scale))),(round(100-v['anchor'][0]*scale+bx*scale),round(215-v['anchor'][1]*scale+by*scale)));return canvas
out=Image.new('RGBA',(1000,520),(65,68,70,255));d=ImageDraw.Draw(out)
for row,n in enumerate([526,527]):
 keys=['mgo:2:9']+[f'mgo:{n}:{i}' for i in [0,3,6,9]]
 for col,k in enumerate(keys):out.alpha_composite(draw(k),(col*200,row*260));d.text((col*200+10,row*260+240),k,fill='white')
out.save(E/'P15-proportion-review.png')
for n in [526,527]:
 frames=[]
 for phase in [1,0,2,0]:
  out=Image.new('RGBA',(800,270),(65,68,70,255))
  for col,base in enumerate([0,3,6,9]):out.alpha_composite(draw(f'mgo:{n}:{base+phase}'),(col*200,0))
  frames.append(out.convert('RGB'))
 frames[0].save(E/f'mgo{n}-rule18-walk.gif',save_all=True,append_images=frames[1:],duration=180,loop=0)
