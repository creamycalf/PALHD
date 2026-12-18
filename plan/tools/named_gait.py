"""Register only explicitly selected gait cells; keep prior frames/engine anchors."""
from pathlib import Path
import json,hashlib,copy,sys
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];H=R/'resources/pal98-hd';E=R/'plan/inventory/立绘人物';n=int(sys.argv[1]);ver=sys.argv[2];ids=[int(x) for x in sys.argv[3].split(',')];cols=int(sys.argv[4]);rows=(len(ids)+cols-1)//cols;D=H/'actors/named-2026-12-06';p=D/f'mgo{n}-{ver}.png';im=Image.open(p).convert('RGBA');assert sum(im.getchannel('A').histogram()[:8])/(im.width*im.height)>.30
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();sys.path.insert(0,str(R/'pal-25d/tools'));import check_sprites as c;a=c.load_assets();old={k:copy.deepcopy(v) for k,v in a.items() if k.startswith(f'mgo:{n}:')};changes={};cells=[]
for j,i in enumerate(ids):
 rect=[round(j%cols*im.width/cols),round(j//cols*im.height/rows),round((j%cols+1)*im.width/cols),round((j//cols+1)*im.height/rows)];crop=im.crop(rect);box=crop.getchannel('A').point(lambda x:255 if x>96 else 0).getbbox();assert box and min(box[:2])>1 and box[2]<crop.width-1 and box[3]<crop.height-1;crop=crop.crop(box);out=D/f'mgo{n}-{ver}-frame{i:02d}.png';assert not out.exists();crop.save(out);v=copy.deepcopy(old[f'mgo:{n}:{i}']);height=48;center=old[f'mgo:{n}:{(i//3)*3}']['logicalSize'][0]/2;width=height*crop.width/crop.height;v.update(image=out.relative_to(H).as_posix(),sourceRect=[0,0,*crop.size],spriteBounds=[center-width/2,0,width,height],fit='contain',review='rule17 head proportion self-review pending',reviewEvidence='plan/inventory/立绘人物/');v.pop('fitInsets',None);v.pop('flipX',None);changes[f'mgo:{n}:{i}']=v;cells.append({'frame':i,'image':out.relative_to(R).as_posix(),'sha256':sha(out),'sheetCell':rect,'crop':box})
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-立绘人物')
try:
 main=rd(H/'manifest.json');before={}
 for mp in [H/'manifest.json']+[H/x for x in main.get('packs',[])]:
  m=rd(mp);ks=set(m.get('assets',{}))&set(changes)
  if not ks:continue
  before[mp.relative_to(H).as_posix()]={k:copy.deepcopy(m['assets'][k]) for k in ks};m['assets'].update({k:changes[k] for k in ks});wr(mp,m)
finally:lock.unlink()
now=c.load_assets();assert all(now[k]==v for k,v in old.items() if int(k.split(':')[2]) not in ids)
prompt=sys.argv[5] if len(sys.argv)>5 else f'plan/inventory/立绘人物/mgo{n}-{ver}.prompt.txt'
wr(E/f'mgo{n}-{ver}-generation.json',{'image':p.relative_to(R).as_posix(),'sha256':sha(p),'tool':'builtin image_gen','prompt':prompt,'previousMapping':before,'untouchedFramesVerified':[int(k.split(':')[2]) for k in old if int(k.split(':')[2]) not in ids],'cells':cells,'integrated':True})
c.OUT=E;r=c.check_chunk(n,now,c.load_orig());print([(x['frame'],x['flags']) for x in r['flagged']])
