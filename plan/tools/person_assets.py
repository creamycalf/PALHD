"""Versioned character asset registration and deterministic sprite-sheet preparation."""
from pathlib import Path
import json,hashlib,shutil,sys,os
from PIL import Image,ImageDraw,ImageFont
from person_shared import save_unit
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd';E=R/'plan/inventory/人物'
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def locked_write(p,o):
 lock=R/'plan/locks/manifest.lock'
 with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-人物 2026-12-04')
 try:
  fresh=rd(p)
  if 'assets' in o and 'n' in globals():
   prefix=f'mgo:{n}:'
   fresh['assets'].update({k:v for k,v in o['assets'].items() if k.startswith(prefix)})
   if 'storyGenerationSources' in o:
    existing=fresh.setdefault('storyGenerationSources',[])
    for row in o['storyGenerationSources']:
     if row.get('group')==n and not any(x.get('image')==row.get('image') for x in existing):existing.append(row)
   o=fresh
  wr(p,o)
 finally:lock.unlink()
mode=sys.argv[1]
if mode=='chief':
 src=Path(sys.argv[2]);dst=HD/'characters/bible/苗人首领-story-v2.png';assert not dst.exists();shutil.copy2(src,dst)
 prompt=(E/'chief-story-v2.prompt.txt').read_text(encoding='utf-8');dst.with_suffix('.prompt.txt').write_text(prompt,encoding='utf-8')
 refs=[HD/'portraits/rgm-0059-v1.png',HD/'enemy-battle/scene1-chief-smaller-head-v1.png']
 im=Image.open(dst);im.load();im.thumbnail((1500,1000));im.convert('RGB').save(E/'苗人首领-非Q定型审图.jpg')
 checks={'decode':'pass','sha256':sha(dst),'aiReview':'正侧背完整、衣装配色与冻结战斗一致；宽壮体型、黑包头、胡须一致。概念图附带战斗参考，未替换冻结素材。','sheet':'plan/inventory/人物/苗人首领-非Q定型审图.jpg','registration':'registered','technicalValidation':'decoded; design sheet, sprite checks not applicable','userConfirmation':'pending chapter review','runtimeIntegration':False}
 data={'name':'苗人首领','image':dst.relative_to(HD).as_posix(),'active':False,'style':'boss-non-chibi','status':'accepted-auto','checks':checks,'sourceSHA256':{p.relative_to(R).as_posix():sha(p) for p in refs},'prompt':prompt,'tool':'builtin image_gen','oldVersion':'characters/bible/苗人首领-story-v1.png','frozenBattleUnchanged':True}
 dp=dst.with_suffix('.json');wr(dp,data)
 mf=HD/'characters/bible/manifest.json';o=rd(mf);o['candidates'].append({'id':'C1-person-25-story-v2','image':data['image'],'active':False,'sha256':sha(dst),'data':{'file':dp.relative_to(HD).as_posix()},'promptRecord':{'file':dst.with_suffix('.prompt.txt').relative_to(HD).as_posix()},'review':'accepted-auto'});locked_write(mf,o)
 q=rd(R/'plan/queue/C1-bible.json');u=next(u for u in q if u['id']=='C1-person-25');u.setdefault('history',[]).append({k:u.get(k) for k in ['status','outputs','checks','notes']});u.update(status='accepted-auto',attempts=u['attempts']+1,outputs=[dst.relative_to(R).as_posix(),dp.relative_to(R).as_posix(),dst.with_suffix('.prompt.txt').relative_to(R).as_posix(),checks['sheet']],checks=checks,styleByContext={'story':'boss-non-chibi','battle':'boss-non-chibi'},notes='非Q剧情定型自审通过，冻结战斗五帧不动；21/207身份及衣装变体仍需核实。');wr(R/'plan/queue/C1-bible.json',q)
 print('chief registered',checks['sha256'])
elif mode=='prep':
 n=int(sys.argv[2]);cat=rd(R/'resources/pal98-catalog/mgo/manifest.json');a=next(a for a in cat['assets'] if a['chunk']==n);frames=a['frames'];subset=sys.argv[3] if len(sys.argv)>3 else None
 if subset:frames=[frames[int(i)] for i in subset.split(',')]
 cols=3;rows=(len(frames)+2)//3;out=Image.new('RGBA',(cols*220,rows*240),(65,68,70,255));d=ImageDraw.Draw(out)
 for i,f in enumerate(frames):
  x,y,w,h=f['rect'];im=Image.open(R/'resources/pal98-catalog'/a['atlas']).crop((x,y,x+w,y+h));im=im.resize((w*3,h*3),Image.Resampling.NEAREST);xx=i%3*220;yy=i//3*240;out.alpha_composite(im,(xx+70,yy+35));d.text((xx+5,yy+5),f'frame {f["frame"]}',fill='white')
 out.save(E/f'mgo{n}-original-grid{("-"+subset.replace(",","-")) if subset else ""}.png');print('prepared',n,len(frames))
elif mode=='sprite':
 import numpy as np
 def label(mask):
  from collections import deque
  h,w=mask.shape;data=bytearray(mask.tobytes());out=np.zeros(h*w,dtype=np.int32);count=0
  for start in range(h*w):
   if not data[start]:continue
   count+=1;data[start]=0;todo=deque([start])
   while todo:
    k=todo.popleft();out[k]=count;x=k%w
    for p in ((k-1 if x else -1),(k+1 if x<w-1 else -1),k-w,k+w):
     if 0<=p<h*w and data[p]:data[p]=0;todo.append(p)
  return out.reshape(h,w),count
 n=int(sys.argv[2]);src=Path(sys.argv[3]);version=sys.argv[4];promptPath=Path(sys.argv[5]);im=Image.open(src).convert('RGBA');im.load()
 alpha=np.array(im.getchannel('A'))
 if float((alpha<5).mean())<0.35:raise ValueError('sprite sheet has no usable transparent background')
 folder=HD/'actors/story-2026-12-04';folder.mkdir(exist_ok=True);dst=folder/f'mgo-{n:04d}-{version}.png';assert not dst.exists();shutil.copy2(src,dst);shutil.copy2(promptPath,dst.with_suffix('.prompt.txt'))
 cat=rd(R/'resources/pal98-catalog/mgo/manifest.json');a=next(a for a in cat['assets'] if a['chunk']==n);frames=a['frames'];subset=sys.argv[6] if len(sys.argv)>6 else None
 if subset:frames=[frames[int(i)] for i in subset.split(',')]
 columns=1 if len(frames)==1 else 3;rows=(len(frames)+columns-1)//columns;cells=[]
 for i,f in enumerate(frames):
  x0=round(i%columns*im.width/columns);x1=round((i%columns+1)*im.width/columns);y0=round(i//columns*im.height/rows);y1=round((i//columns+1)*im.height/rows)
  crop=im.crop((x0,y0,x1,y1));arr=np.array(crop);mask=arr[:,:,3]>96;lab,count=label(mask);sizes=np.bincount(lab.ravel());sizes[0]=0
  if count==0 or sizes.max()<500:raise ValueError(f'incomplete sprite {i}')
  # Keep substantial detached story props (for example the original heart symbol).
  keep=mask if n in [212,244,222] else sizes[lab]>=max(40,int(sizes.max()*0.001))
  ys,xs=np.where(keep);box=(int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1)
  arr[:,:,3][~keep]=0;clean=Image.fromarray(arr).crop(box);cp=folder/f'mgo-{n:04d}-{version}-frame{i:02d}.png';assert not cp.exists();clean.save(cp)
  lw,lh=f['sourceSize'];ox,oy,ow,oh=f['rect'];original=Image.open(R/'resources/pal98-catalog'/a['atlas']).convert('RGBA').crop((ox,oy,ox+ow,oy+oh));left,top,right,bottom=original.getchannel('A').getbbox();h=max(1,bottom-top-2);w=round(h*clean.width/clean.height,3)
  cells.append((f['id'],{'image':cp.relative_to(HD).as_posix(),'sourceRect':[0,0,clean.width,clean.height],'logicalSize':[lw,lh],'spriteBounds':[(left+right-w)/2,top,w,h],'anchor':f['anchor'],'fit':'contain','review':'technical validation pending','sourceSHA256':a['sourceSHA256']},list(box)))
 mf=HD/'manifest.json';o=rd(mf)
 if subset:
  import copy
  effective=dict(o['assets'])
  for pack in o.get('packs',[]):effective.update(rd(HD/pack)['assets'])
  match=next(x for x in rd(E/'exact-original-frame-matches.json') if x['group']==n)
  for key,source in match['matched'].items():
   if key not in [k for k,_,_ in cells]:cells.append((key,copy.deepcopy(effective[source]),['exact-original-frame-reuse',source]))
  assert {k for k,_,_ in cells}=={f['id'] for f in a['frames']},'partial group is incomplete'
 previous={k:o['assets'].get(k) for k,_,_ in cells}
 if not os.environ.get('PAL_PERSON_COMPACT'):wr(E/f'mgo{n}-{version}-previous-mapping.json',previous)
 for key,v,_ in cells:o['assets'][key]=v
 o.setdefault('storyGenerationSources',[]).append({'group':n,'version':version,'image':dst.relative_to(HD).as_posix(),'sha256':sha(dst),'promptRecord':{'file':dst.with_suffix('.prompt.txt').relative_to(HD).as_posix()},'active':False})
 locked_write(mf,o)
 packPrevious={}
 for pack in o.get('packs',[]):
  packPath=HD/pack;po=rd(packPath);changed=False
  for key,v,_ in cells:
   if key in po.get('assets',{}):packPrevious.setdefault(pack,{})[key]=po['assets'][key];po['assets'][key]=v;changed=True
  if changed:locked_write(packPath,po)
 if not os.environ.get('PAL_PERSON_COMPACT'):wr(E/f'mgo{n}-{version}-previous-pack-mapping.json',packPrevious)
 log={'image':dst.relative_to(R).as_posix(),'sha256':sha(dst),'size':list(im.size),'promptRecord':dst.with_suffix('.prompt.txt').relative_to(R).as_posix(),'sourceSHA256':{str(promptPath):sha(promptPath),a['atlas']:sha(R/'resources/pal98-catalog'/a['atlas'])},'cells':cells,'previousMapping':f'plan/inventory/人物/mgo{n}-{version}-previous-mapping.json','postprocess':'cell split, alpha component cleanup retaining substantial detached props; original RLE visible offsets preserved; no pose synthesis'}
 log.update(tool='builtin image_gen',generatorArtifactPath=str(src),transparent_background=True)
 if (E/'generation-inputs.json').exists():
  log['sourceReferences']=rd(E/'generation-inputs.json').get(f'{n}-{version}',[])
  for ref in log['sourceReferences']:log['sourceSHA256'][ref]=sha(R/ref)
 wr(E/f'mgo{n}-{version}-generation.json',log)
 q=rd(R/'plan/queue/C2-sprites.json');u=next(u for u in q if u['target']['mgo']==n);u.setdefault('history',[]).append({k:u.get(k) for k in ['status','checks','outputs']});u.update(status='integrated',attempts=u.get('attempts',0)+1,outputs=[log['image'],log['promptRecord'],f'plan/inventory/人物/mgo{n}-{version}-generation.json'],checks={'registration':'registered','decode':'pass','technicalValidation':'pending check_sprites','aiReview':'pending batch_sheet','userConfirmation':'pending chapter review'},notes='新剧情Q版全套，旧图及前后映射保留；只修改渲染映射，原数据/碰撞/事件不动。');save_unit(u)
 print('integrated',n,len(cells),im.size)
