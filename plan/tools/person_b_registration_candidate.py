from pathlib import Path
import json,importlib.util,copy,numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/人物B/P09'
s=importlib.util.spec_from_file_location('cs',R/'pal-25d/tools/check_sprites.py');cs=importlib.util.module_from_spec(s);s.loader.exec_module(cs);assets=cs.load_assets();orig=cs.load_orig()
for n,frames in [(120,[7]),(130,[2,5,8,10,11])]:
 at,fs=orig[n];new={k:copy.deepcopy(v) for k,v in assets.items() if k.startswith(f'mgo:{n}:')};patches={}
 for fr in frames:
  k=f'mgo:{n}:{fr}';a=new[k];f=fs[fr];x,y,w,h=f['rect'];o=cs.image(cs.CAT/at).crop((x,y,x+w,y+h));os=cs.opaque_stats(np.array(o),1,True);hs=cs.opaque_stats(np.array(cs.hd_frame(a)),cs.SC);bx,by,bw,bh=a.get('spriteBounds',[0,0,*a['logicalSize']]);factor=os['h']/hs['h'];bottom=os['bottom']+a['anchor'][1]-f['anchor'][1];a['spriteBounds']=[bx+bw*(1-factor)/2,bottom-(hs['bottom']-by)*factor,bw*factor,bh*factor];patches[k]={'before':assets[k],'after':a}
 report=cs.check_chunk(n,new,orig);print(n,[(f['frame'],f.get('flags')) for f in report['flagged']])
 out=Image.new('RGBA',(900,1200),(0,0,0,0))
 for i in range(12):
  im=cs.hd_frame(new[f'mgo:{n}:{i}']);out.alpha_composite(im,(i%3*300+(300-im.width)//2,i//3*300+290-im.height))
 out.save(E/f'mgo{n}-registration-candidate.png')
 (E/f'mgo{n}-registration-candidate.json').write_text(json.dumps({'mgo':n,'active':False,'assets':new,'patches':patches,'imageBytesChanged':False,'technicalFlagged':report['flagged']},ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf-8')
