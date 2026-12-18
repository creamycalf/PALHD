from pathlib import Path
import json,sys,hashlib
from PIL import Image,ImageDraw
import numpy as np
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd';E=R/'plan/inventory/C1-02'
sys.path.insert(0,str(R/'pal-25d/tools'))
from check_region import check
def rd(p):return json.loads(p.read_text(encoding='utf-8'))
def wr(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
orig=Image.open(R/'resources/pal98-reference/map-1-composite-full.png').convert('RGB');deco=Image.open(R/'pal-25d/data/deco/map1-deco-preview.png').convert('RGB');zones=np.array(Image.open(R/'pal-25d/data/deco/map1-deco-zones.png'))
targets=rd(E/'map1-targets.json');reports=[];segments=[];sheet=Image.new('RGB',(1560,1536),(30,33,33));d=ImageDraw.Draw(sheet)
for n in range(1,7):
 v=rd(E/f'map1-r{n:02d}-v2-generation.json');t=targets[n-1];p=R/v['image'];im=Image.open(p);im.load();x,y,w,h=[t[k] for k in ['x','y','width','height']]
 refs=['resources/pal98-reference/map-1-composite-full.png','resources/pal98-hd/scenes/character13-shilipo-se-v4.png','pal-25d/data/deco/map1-deco-zones.png'];v.update(size=list(im.size),sha256=sha(p),sourceSHA256={p:sha(R/p) for p in refs},generationReferences=refs[:2],maskFedToModel=False)
 pp=p.with_suffix('.prompt.txt');pp.write_text(v['prompt']+'\n',encoding='utf-8');wr(E/f'map1-r{n:02d}-v2-generation.json',v)
 s={**t,'id':t['id']+'-v2','image':p.relative_to(HD).as_posix(),'active':False,'generatedSize':v['size'],'pixelsPerLogicalPixel':[im.width/w,im.height/h],'sha256':v['sha256'],'sourceMapChunkSHA256':rd(R/'pal-25d/data/map1-depth.json')['sourceMapChunkSHA256'],'promptRecord':{'file':pp.relative_to(HD).as_posix()},'review':'pending-batch-review','tool':'builtin image_gen','vegetationGolden':'scenes/character13-shilipo-se-v4.png'}
 res,reg=check(s,orig,np.ones((2048,2048),bool));reg.thumbnail((1600,1600));reg.save(E/f'map1-r{n:02d}-v2-registration.jpg',quality=92)
 z=zones[max(y,0):y+h,max(x,0):x+w];res.update(sheet=f'plan/inventory/C1-02/map1-r{n:02d}-v2-registration.jpg',densityPass=min(s['pixelsPerLogicalPixel'])>=2.5,zones={'ground':round(float((z[:,:,1]>0).mean()),3),'canopy':round(float((z[:,:,2]>0).mean()),3),'high':round(float((z[:,:,0]>0).mean()),3)},maskFedToModel=False)
 reports.append(res);segments.append(s)
 for col,im2 in enumerate([orig.crop((x+16,y+32,x+16+w,y+32+h)),im,deco.crop((x,y,x+w,y+h))]):
  im2=im2.copy();im2.thumbnail((510,226));sheet.paste(im2,(col*520+(520-im2.width)//2,(n-1)*256+26))
 d.text((8,(n-1)*256+5),f'r{n:02d} original | HD v2 | zones; registration {res["verdict"]}; ground {res["zones"]["ground"]}',fill='white')
wr(E/'vegetation-v2-checks.json',reports);wr(E/'vegetation-v2-segments.json',segments);sheet.save(E/'vegetation-v2-review.jpg',quality=95)
print(json.dumps([{k:r[k] for k in ['id','verdict','badTiles','maxShift','densityPass','zones']} for r in reports],ensure_ascii=False))
