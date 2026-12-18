from pathlib import Path
import json,sys,hashlib
from PIL import Image,ImageDraw
import numpy as np
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd';E=R/'plan/inventory/M1-03'
sys.path.insert(0,str(R/'pal-25d/tools'))
from check_region import check
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
original=Image.open(R/'resources/pal98-reference/map-1-composite-full.png').convert('RGB');deco=Image.open(R/'pal-25d/data/deco/map1-deco-preview.png').convert('RGB')
q=rd(R/'plan/queue/M1-maps.json');mf=rd(HD/'scenes/manifest.json');targets=rd(E/'ne-targets.json');reports=[];segments=[]
sheet=Image.new('RGB',(1560,1560),(32,35,35));d=ImageDraw.Draw(sheet)
for n in [1,2,3]:
 t=targets[n-1];p=HD/f'scenes/{t["id"]}-v1.png';im=Image.open(p);im.load();x,y,w,h=[t[k] for k in ['x','y','width','height']];pp=p.with_suffix('.prompt.txt')
 s={**t,'id':p.stem,'image':p.relative_to(HD).as_posix(),'active':False,'generatedSize':list(im.size),'pixelsPerLogicalPixel':[im.width/w,im.height/h],'sha256':sha(p),'sourceMapChunkSHA256':rd(R/'pal-25d/data/map1-depth.json')['sourceMapChunkSHA256'],'promptRecord':{'file':pp.relative_to(HD).as_posix()},'review':'pending-batch-review','tool':'builtin image_gen'}
 c,reg=check(s,original,np.ones((2048,2048),bool));reg.thumbnail((1600,1600));reg.save(E/(p.stem+'-registration.jpg'),quality=92)
 c.update(decode='pass',densityPass=min(s['pixelsPerLogicalPixel'])>=2.5,sheet=(E/(p.stem+'-registration.jpg')).relative_to(R).as_posix(),integration='inactive candidate')
 reports.append(c);segments.append(s)
 neighbor='resources/pal98-hd/scenes/'+('M1-map1-nw-r03-v2.png' if n==1 else f'M1-map1-ne-r{n-1:02d}-v1.png')
 refs=[f'plan/inventory/M1-03/ne-r{n:02d}-layout-4x.png',neighbor,'resources/pal98-hd/scenes/character13-shilipo-se-v4.png']
 wr(E/(p.stem+'-generation.json'),{'image':p.relative_to(R).as_posix(),'prompt':pp.read_text(encoding='utf-8'),'size':list(im.size),'sha256':sha(p),'generationReferences':refs,'sourceSHA256':{v:sha(R/v) for v in refs+['resources/pal98-reference/map-1-composite-full.png','pal-25d/data/deco/map1-deco-zones.png']},'maskFedToModel':False,'tool':'builtin image_gen'})
 for col,img in enumerate([original.crop((x+16,y+32,x+16+w,y+32+h)),im,deco.crop((x,y,x+w,y+h))]):
  img=img.copy();img.thumbnail((510,470));sheet.paste(img,(col*520,(n-1)*520+30))
 d.text((5,(n-1)*520+5),f'{p.stem}: original | candidate | zones; {c["verdict"]} bad={c["badTiles"]} shift={c["maxShift"]}',fill='white')
wr(E/'ne-checks.json',reports);wr(E/'ne-segments.json',segments);sheet.save(E/'ne-review.jpg',quality=94)
print(json.dumps([{k:c[k] for k in ['id','verdict','badTiles','maxShift','densityPass']} for c in reports]))
