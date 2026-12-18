"""Register a reviewed whole group while preserving engine sizes and original foot offsets."""
from pathlib import Path
import sys,json,copy,hashlib
from PIL import Image
R=Path(__file__).resolve().parents[2];H=R/'resources/pal98-hd';E=R/'plan/inventory/立绘人物'
sys.path.insert(0,str(R/'pal-25d/tools'));import check_sprites as c
rd=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
n=int(sys.argv[1]);ver=sys.argv[2];p=H/f'actors/named-2026-12-06/mgo{n}-rule18-{ver}.png';im=Image.open(p).convert('RGBA');assert sum(im.getchannel('A').histogram()[:8])/(im.width*im.height)>.3
a=c.load_assets();orig=c.load_orig();atlas,fs=orig[n];changes={};cells=[];count=len(fs);cols=3;rows=(count+2)//3
for j,f in enumerate(fs):
 rect=[round(j%cols*im.width/cols),round(j//cols*im.height/rows),round((j%cols+1)*im.width/cols),round((j//cols+1)*im.height/rows)];crop=im.crop(rect);box=crop.getchannel('A').point(lambda x:255 if x>96 else 0).getbbox();assert box and min(box[:2])>1 and box[2]<crop.width-1 and box[3]<crop.height-1
 crop=crop.crop(box);out=p.with_name(p.stem+f'-frame{j:02d}.png');assert not out.exists();crop.save(out)
 x,y,w,h=f['rect'];o=Image.open(R/'resources/pal98-catalog'/atlas).crop((x,y,x+w,y+h));l,t,r,b=o.getchannel('A').getbbox();height=b-t-2;width=height*crop.width/crop.height;k=f'mgo:{n}:{j}';v=copy.deepcopy(a[k]);v.update(image=out.relative_to(H).as_posix(),sourceRect=[0,0,*crop.size],spriteBounds=[(l+r-width)/2,t,width,height],fit='contain',review='rule18 self-reviewed; user confirmation pending');v.pop('flipX',None);v.pop('fitInsets',None);changes[k]=v;cells.append({'frame':j,'image':out.relative_to(R).as_posix(),'sha256':sha(out),'cell':rect,'crop':box})
before={};lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-立绘人物 第18条')
try:
 main=rd(H/'manifest.json')
 for mp in [H/'manifest.json']+[H/x for x in main.get('packs',[])]:
  m=rd(mp);ks=set(m.get('assets',{}))&set(changes)
  if ks:before[mp.relative_to(H).as_posix()]={k:copy.deepcopy(m['assets'][k]) for k in ks};m['assets'].update({k:changes[k] for k in ks});wr(mp,m)
finally:lock.unlink()
c.OUT=E;report=c.check_chunk(n,c.load_assets(),orig)
wr(E/f'mgo{n}-rule18-{ver}-generation.json',{'image':p.relative_to(R).as_posix(),'sha256':sha(p),'tool':'builtin image_gen','prompt':f'plan/inventory/立绘人物/mgo{n}-rule18-{ver}.prompt.txt','previousMapping':before,'cells':cells,'integrated':True,'technicalFlags':report['flagged'],'userConfirmation':'pending'})
print([(f['frame'],f['flags']) for f in report['flagged']])
