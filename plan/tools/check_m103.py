from pathlib import Path
import json, sys, hashlib
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parents[2]; E=R/'plan/inventory/M1-03'; HD=R/'resources/pal98-hd'
sys.path.insert(0,str(R/'pal-25d/tools'))
from check_region import check
def rd(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
orig=Image.open(R/'resources/pal98-reference/map-1-composite-full.png').convert('RGB')
deco=Image.open(R/'pal-25d/data/deco/map1-deco-preview.png').convert('RGB')
targets=rd(R/'plan/inventory/C1-02/map1-targets.json'); segs=[]; reports=[]
sheet=Image.new('RGB',(1560,1200),(32,35,35));draw=ImageDraw.Draw(sheet)
sources=['resources/pal98-reference/map-1-composite-full.png','resources/pal98-hd/scenes/character13-shilipo-se-v4.png','pal-25d/data/deco/map1-deco-zones.png']
for row,n in enumerate([7,8,9]):
 t=targets[n-1]; versions=sorted((HD/'scenes').glob(t['id']+'-v[0-9].png')); p=versions[-1]; im=Image.open(p);im.load()
 x,y,w,h=[t[k] for k in ['x','y','width','height']];pp=p.with_suffix('.prompt.txt')
 s={**t,'id':p.stem,'image':p.relative_to(HD).as_posix(),'active':False,'generatedSize':list(im.size),'pixelsPerLogicalPixel':[im.width/w,im.height/h],'sha256':sha(p),'sourceMapChunkSHA256':rd(R/'pal-25d/data/map1-depth.json')['sourceMapChunkSHA256'],'promptRecord':{'file':pp.relative_to(HD).as_posix()},'review':'pending-batch-review','tool':'builtin image_gen','vegetationGolden':sources[1]}
 res,reg=check(s,orig,np.ones((2048,2048),bool));reg.thumbnail((1600,1600));reg.save(E/(p.stem+'-registration.jpg'),quality=92)
 res.update(sheet=(E/(p.stem+'-registration.jpg')).relative_to(R).as_posix(),densityPass=min(s['pixelsPerLogicalPixel'])>=2.5,decode='pass',integration='inactive candidate')
 reports.append(res);segs.append(s)
 version=int(p.stem.rsplit('-v',1)[1]); actual=sources[:2]
 if version==2: actual=[f'plan/inventory/M1-03/r{n:02d}-layout-4x.png',sources[1]]
 if n==8 and version==3: actual=['resources/pal98-hd/scenes/M1-map1-nw-r08-v2.png','resources/pal98-hd/scenes/M1-map1-nw-r05-v2.png','plan/inventory/M1-03/r08-layout-4x.png']
 wr(E/(p.stem+'-generation.json'),{'image':p.relative_to(R).as_posix(),'prompt':pp.read_text(encoding='utf-8'),'size':list(im.size),'sha256':sha(p),'sourceSHA256':{v:sha(R/v) for v in dict.fromkeys(sources+actual)},'generationReferences':actual,'maskFedToModel':False,'tool':'builtin image_gen'})
 for col,img in enumerate([orig.crop((x+16,y+32,x+16+w,y+32+h)),im,deco.crop((x,y,x+w,y+h))]):
  img=img.copy();img.thumbnail((510,365));sheet.paste(img,(col*520,row*400+30))
 draw.text((5,row*400+6),f'{p.stem}: original | candidate | zones; {res["verdict"]} bad={res["badTiles"]} shift={res["maxShift"]}',fill='white')
wr(E/'new-checks.json',reports);wr(E/'new-segments.json',segs);sheet.save(E/'new-review.jpg',quality=94)
# Overlaps in logical coordinates: diagnostic only, not acceptance by pixel color.
allsegs=rd(R/'plan/inventory/C1-02/vegetation-v2-segments.json')+segs
imgs={s['id']:Image.open(HD/s['image']).convert('RGB').resize((s['width'],s['height'])) for s in allsegs}
overlaps=[]; mosaic=Image.new('RGB',(1056,1040))
for s in allsegs: mosaic.paste(imgs[s['id']],(s['x']+16,s['y']+8))
for a in allsegs:
 for b in allsegs:
  if a['id']>=b['id']:continue
  x=max(a['x'],b['x']);y=max(a['y'],b['y']);xx=min(a['x']+a['width'],b['x']+b['width']);yy=min(a['y']+a['height'],b['y']+b['height'])
  if xx<=x or yy<=y:continue
  aa=np.asarray(imgs[a['id']].crop((x-a['x'],y-a['y'],xx-a['x'],yy-a['y']))).astype(float)
  bb=np.asarray(imgs[b['id']].crop((x-b['x'],y-b['y'],xx-b['x'],yy-b['y']))).astype(float)
  overlaps.append({'a':a['id'],'b':b['id'],'rect':[x,y,xx-x,yy-y],'meanAbsoluteRGBDifference':round(float(abs(aa-bb).mean()),2),'verdict':'diagnostic-only; independent vegetation texture differs'})
wr(E/'overlap-diagnostics.json',overlaps)
mos=Image.new('RGB',(1560,830),(32,35,35));d=ImageDraw.Draw(mos)
for i,im in enumerate([orig.crop((0,24,1056,1064)),mosaic]):
 im.thumbnail((775,790));mos.paste(im,(i*780,30))
d.text((5,5),'Original layout | nine independent HD tiles (no blending; seams visible)',fill='white');mos.save(E/'nine-tile-seams.jpg',quality=95)
print(json.dumps([{k:c[k] for k in ['id','verdict','badTiles','maxShift','densityPass']} for c in reports]))
