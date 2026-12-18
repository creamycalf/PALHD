"""Read-only rendering preview of original 1,0,2,0 cycle; not a gameplay test."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'pal-25d/tools'))
import check_sprites as c
a=c.load_assets();font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15);frames=[]
for phase in [1,0,2,0]:
 out=Image.new('RGBA',(480,960),(55,60,64,255));d=ImageDraw.Draw(out);d.text((8,4),'原步态 1 → 0 → 2 → 0；仅渲染预览，未实走验收',font=font,fill='white')
 for col,(n,name) in enumerate([(2,'李逍遥'),(3,'赵灵儿'),(7,'林月如·待人工')]):
  for row,base in enumerate([0,3,6,9]):
   cell=c.hd_frame(a[f'mgo:{n}:{base+phase}']);x=col*160+(160-cell.width)//2;y=45+row*225+210-cell.height;out.alpha_composite(cell,(x,y));d.text((col*160+5,45+row*225),name+' '+['左下','左上','右上','右下'][row],font=font,fill='white')
 frames.append(out.convert('RGB'))
path=R/'plan/inventory/主角/三主角-原步态循环预览.gif';frames[0].save(path,save_all=True,append_images=frames[1:],duration=180,loop=0);print(path)
