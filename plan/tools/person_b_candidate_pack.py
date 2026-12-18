"""Split candidate sheets with original anchors; never touch active manifests."""
from pathlib import Path
import json,sys,hashlib
from PIL import Image
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/人物B/P09'
n=int(sys.argv[1]);src=Path(sys.argv[2]);cols,rows=map(int,sys.argv[3].split('x'));tag=sys.argv[4]
if not src.is_absolute():src=R/src
im=Image.open(src).convert('RGBA');cat=json.loads((R/'resources/pal98-catalog/mgo/manifest.json').read_text(encoding='utf-8-sig'));slot=next(s for s in cat['assets'] if s['chunk']==n);assets={};cells=[]
folder=E/f'mgo{n}-{tag}-frames';folder.mkdir(exist_ok=True)
for i,f in enumerate(slot['frames']):
 box=[round(i%cols*im.width/cols),round(i//cols*im.height/rows),round((i%cols+1)*im.width/cols),round((i//cols+1)*im.height/rows)]
 c=im.crop(box);bb=c.getchannel('A').getbbox();assert bb,(n,i);c=c.crop(bb);p=folder/f'frame{i:02d}.png';c.save(p)
 x,y,w,h=f['rect'];orig=Image.open(R/'resources/pal98-catalog'/slot['atlas']).crop((x,y,x+w,y+h));l,t,rr,b=orig.getchannel('A').getbbox();height=max(1,b-t-2);width=height*c.width/c.height
 assets[f'mgo:{n}:{i}']={'image':p.relative_to(R).as_posix(),'sourceRect':[0,0,c.width,c.height],'logicalSize':f['sourceSize'],'anchor':f['anchor'],'spriteBounds':[(l+rr-width)/2,t,width,height],'fit':'contain','candidateOnly':True,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()};cells.append({'frame':i,'sheetBox':box,'alphaBox':bb})
out={'mgo':n,'source':src.relative_to(R).as_posix(),'sourceSHA256':hashlib.sha256(src.read_bytes()).hexdigest(),'active':False,'assets':assets,'cells':cells,'note':'候选原版锚点装组；不接入，不代表动作合格'}
(E/f'mgo{n}-{tag}-candidate.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(n,len(assets),'candidate frames; active manifest untouched')
