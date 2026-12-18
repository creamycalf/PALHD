from pathlib import Path
import sys,json,hashlib,shutil
import numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[2];H=R/'resources/pal98-hd';E=R/'plan/inventory/立绘人物';sys.path.insert(0,str(R/'pal-25d/tools'));import check_sprites as c;import check_candidate as cc
a=c.load_assets();o=c.load_orig();font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
A=H/'actors/hero-samples-2026-12-07/李逍遥-mgo2-A原版比例.png';af,_=cc.cells(A,(3,4));out=Image.new('RGBA',(1200,1000),(65,68,70,255));d=ImageDraw.Draw(out)
def fig_current(n,i):
 v=a[f'mgo:{n}:{i}'];x,y,w,h=v['sourceRect'];im=Image.open(H/v['image']).convert('RGBA').crop((x,y,x+w,y+h));return im.crop(im.getchannel('A').getbbox())
def put(im,x,y,height):
 if isinstance(im,np.ndarray):im=Image.fromarray(im)
 im=im.convert('RGBA');im=im.resize((round(im.width*height/im.height),round(height)));out.alpha_composite(im,(round(x+(190-im.width)/2),y+200-round(height)))
for row,n in enumerate([99,526]):
 atlas,fs=o[n];f=fs[0];x,y,w,h=f['rect'];im=Image.open(R/'resources/pal98-catalog'/atlas).convert('RGBA').crop((x,y,x+w,y+h));im=im.crop(im.getchannel('A').getbbox());put(im,0,row*320,150)
 put(fig_current(n,0),200,row*320,150)
 for col,v in [(2,'v1'),(3,'v2')]:
  figs,_=cc.cells(H/f'actors/named-2026-12-06/mgo{n}-rule19-{v}.png',(3,4));put(figs[0],col*200,row*320,150)
 put(af[0],800,row*320,150)
 for j,t in enumerate([f'{n} 原版','现在启用','A候选 v1','A候选 v2','李逍遥 A 同高']):d.text((j*200+10,row*320+220),t,font=font,fill='white')
for i in range(3):put(fig_current(593,i),i*220,660,150);d.text((i*220+10,900),f'593 帧{i}',font=font,fill='white')
put(af[0],700,660,150);d.text((710,900),'李逍遥 A 同高',font=font,fill='white');out.save(E/'P19-A-comparison.png')
for n in [99,526]:
 for v in ['v1','v2']:
  for ext in ['json','jpg']:shutil.copy2(R/f'pal-25d/data/candidate-check/P19-mgo{n}-{v}.{ext}',E/f'P19-mgo{n}-{v}.{ext}')
print('review and check copies saved')
