from pathlib import Path
import json,importlib.util,copy,hashlib
import numpy as np
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[2]; E=R/'plan/inventory/人物B/P10';E.mkdir(exist_ok=True)
def wr(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
s=importlib.util.spec_from_file_location('cs',R/'pal-25d/tools/check_sprites.py');cs=importlib.util.module_from_spec(s);s.loader.exec_module(cs)
a=cs.load_assets();orig=cs.load_orig();nums=[202,203,204,218,304,305,316,403,463,469,475,482]
wr(E/'baseline.json',{'assets':{k:v for k,v in a.items() if int(k.split(':')[1]) in nums and k.startswith('mgo:')},'hashes':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (R/'resources/pal98-hd').rglob('manifest.json')}})
for n in nums:
 at,fs=orig[n];new={k:copy.deepcopy(v) for k,v in a.items() if k.startswith(f'mgo:{n}:')};patches={}
 for i,f in enumerate(fs):
  k=f'mgo:{n}:{i}';v=new[k];x,y,w,h=f['rect'];o=cs.image(cs.CAT/at).crop((x,y,x+w,y+h));os=cs.opaque_stats(np.array(o),1,True);hs=cs.opaque_stats(np.array(cs.hd_frame(v)),cs.SC)
  bx,by,bw,bh=v.get('spriteBounds',[0,0,*v['logicalSize']]);factor=os['h']/hs['h'];bottom=os['bottom']+v['anchor'][1]-f['anchor'][1];v['spriteBounds']=[bx+bw*(1-factor)/2,bottom-(hs['bottom']-by)*factor,bw*factor,bh*factor];patches[k]={'before':a[k],'after':v}
 report=cs.check_chunk(n,new,orig)
 wr(E/f'mgo{n}-registration-candidate.json',{'mgo':n,'active':False,'assets':new,'patches':patches,'imageBytesChanged':False,'technicalReport':report})
 for tag in ['original','current','registration-candidate']:
  out=Image.new('RGBA',(900,300*((len(fs)+2)//3)))
  for i,f in enumerate(fs):
   if tag=='original':
    x,y,w,h=f['rect'];im=cs.image(cs.CAT/at).crop((x,y,x+w,y+h));im=im.resize((w*6,h*6),Image.Resampling.NEAREST)
   else:im=cs.hd_frame((a if tag=='current' else new)[f'mgo:{n}:{i}'])
   im.thumbnail((280,280));out.alpha_composite(im,(i%3*300+(300-im.width)//2,i//3*300+290-im.height))
  out.save(E/f'mgo{n}-{tag}.png')
 print(n,len(fs),[(f['frame'],f['flags']) for f in report['flagged']])
