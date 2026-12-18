"""Rule 15: review reuse diagnostics and change only selected frame registrations."""
from pathlib import Path
import json,sys,importlib.util,hashlib,copy,time,datetime,shutil
import numpy as np
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd';E=R/'plan/inventory/人物B/reuse';E.mkdir(exist_ok=True)
s=importlib.util.spec_from_file_location('reuse_check',R/'pal-25d/tools/check_sprites.py');cs=importlib.util.module_from_spec(s);s.loader.exec_module(cs)
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stats(n,fr,a,orig):
 atlas,frames=orig[n];o=next(x for x in frames if x['frame']==fr);x,y,w,h=o['rect'];im=cs.image(cs.CAT/atlas).crop((x,y,x+w,y+h))
 raw=cs.opaque_stats(np.array(im),1);drop=cs.opaque_stats(np.array(im),1,True);hs=cs.opaque_stats(np.array(cs.hd_frame(a)),cs.SC)
 delta=a['anchor'][1]-o['anchor'][1]
 return {'hdHeight':hs['h'],'hdBottom':hs['bottom'],'origRawHeight':raw['h'],'origRawBottom':raw['bottom']+delta,'origTrimHeight':drop['h'],'origTrimBottom':drop['bottom']+delta,'rawFootDelta':hs['bottom']-raw['bottom']-delta,'shadowPixelsRemoved':raw['h']-drop['h']}
mode=sys.argv[1]
if mode=='inspect':
 nums=[int(n) for n in sys.argv[2:] if not n.startswith('--')];assets=cs.load_assets();orig=cs.load_orig();q=rd(R/'plan/queue/C2-sprites.json')
 for n in nums:
  u=next(u for u in q if u['target']['mgo']==n);assert u['status']=='reuse-fix'
  rows=[]
  for f in u['checks'].get('anomalies',[]):
   k=f'mgo:{n}:{f["frame"]}';a=assets[k];rows.append({'frame':f['frame'],'types':f['types'],'stats':stats(n,f['frame'],a,orig),'entry':a})
  wr(E/f'mgo{n}-inspection.json',{'unit':u,'frames':rows})
  if '--quiet' not in sys.argv:print(n,[(x['frame'],x['types'],{k:round(v,2) for k,v in x['stats'].items()}) for x in rows])
elif mode=='apply':
 plan=rd(Path(sys.argv[2]));owner='仙剑98重制-人物B '+datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S');locks=[R/'plan/locks/queue.lock',R/'plan/locks/manifest.lock']
 held=[]
 try:
  for p in locks:
   with p.open('x',encoding='utf-8') as f:f.write(owner)
   held.append(p)
  root=rd(HD/'manifest.json');paths=[HD/'manifest.json']+[HD/p for p in root.get('packs',[])];manifests={str(p):rd(p) for p in paths}
  effective=cs.load_assets();orig=cs.load_orig();qpath=R/'plan/queue/C2-sprites.json';qbefore=qpath.read_bytes();q=rd(qpath)
  for item in plan:
   n=item['mgo'];u=next(u for u in q if u['target']['mgo']==n);assert u['status']=='reuse-fix'
   scope={f['frame'] for f in u['checks'].get('anomalies',[])};patches={};metrics={};hashes={}
   for fr in scope:
    a=effective[f'mgo:{n}:{fr}'];hashes[a['image']]=sha(HD/a['image']);metrics[str(fr)]=stats(n,fr,a,orig)
   for fr in sorted(set(item.get('resize',[])+item.get('cropBands',[]))):
    assert fr in scope;key=f'mgo:{n}:{fr}';old=effective[key];a=copy.deepcopy(old);st=metrics[str(fr)]
    # Preserve the source art and aspect ratio, correcting width-limited contain scaling.
    if fr in item.get('cropBands',[]):
     im=cs.image(HD/a['image']);arr=np.array(im)[:,:,3];hit=np.count_nonzero(arr>96,axis=0)>2;edges=np.diff(np.r_[False,hit,False].astype(int));bands=list(zip(np.where(edges==1)[0],np.where(edges==-1)[0]));lo,hi=bands[fr];yy,xx=np.where(arr[:,lo:hi]>96);left=max(0,int(lo)-1);top=max(0,int(yy.min())-1);right=min(im.width,int(hi)+1);bottom=min(im.height,int(yy.max())+2);a['sourceRect']=[left,top,right-left,bottom-top]
    now=cs.opaque_stats(np.array(cs.hd_frame(a)),cs.SC)
    factor=st['origTrimHeight']/now['h'];bx,by,bw,bh=a.get('spriteBounds') or [0,0,*a['logicalSize']]
    targetBottom=st['origTrimBottom'] if item.get('footMode')=='trim' else (st['origRawBottom'] if abs(st['rawFootDelta'])>2 else st['hdBottom'])
    a['spriteBounds']=[round(bx+bw*(1-factor)/2,6),round(targetBottom-(now['bottom']-by)*factor,6),round(bw*factor,6),round(bh*factor,6)]
    patches[key]={'before':old,'after':a}
    for p,obj in manifests.items():
     if key in obj.get('assets',{}):obj['assets'][key]=copy.deepcopy(a)
   for fr in item.get('shift',[]):
    assert fr in scope and fr not in item.get('resize',[])
    key=f'mgo:{n}:{fr}';old=effective[key];a=copy.deepcopy(old);st=metrics[str(fr)];bx,by,bw,bh=a.get('spriteBounds') or [0,0,*a['logicalSize']]
    a['spriteBounds']=[bx,round(by+st['origTrimBottom']-st['hdBottom'],6),bw,bh]
    patches[key]={'before':old,'after':a}
    for p,obj in manifests.items():
     if key in obj.get('assets',{}):obj['assets'][key]=copy.deepcopy(a)
   u['status']='accepted-auto';u['notes']=item['note'];u.setdefault('checks',{})['reuseReview']={'rule':15,'registrationFrames':item.get('resize',[])+item.get('shift',[]),'imageBytesChanged':False,'userConfirmation':'pending chapter review','evidence':f'plan/inventory/人物B/reuse/mgo{n}-registration.json'}
   wr(E/f'mgo{n}-registration.json',{'mgo':n,'scope':sorted(scope),'note':item['note'],'patches':patches,'metricsBefore':metrics,'sourceSHA256':hashes,'imageBytesChanged':False})
  assert qpath.read_bytes()==qbefore
  for p in held:assert p.read_text(encoding='utf-8')==owner
  for p,obj in manifests.items():
   before=rd(Path(p))
   if obj!=before:wr(Path(p),obj)
  wr(qpath,q)
  for p in held:assert p.read_text(encoding='utf-8')==owner
  print('Applied',len(plan),'units; image bytes unchanged')
 finally:
  for p in reversed(held):
   if p.exists() and p.read_text(encoding='utf-8')==owner:p.unlink()
