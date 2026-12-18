from pathlib import Path
import sys,json,hashlib
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2]; HD=R/'resources/pal98-hd'; E=R/'plan/inventory/C1-02'
sys.path.insert(0,str(R/'pal-25d/tools'))
from check_region import check
p=HD/'scenes/M1-map20-r01-v1.png';im=Image.open(p);im.load()
s={'map':20,'id':'M1-map20-r01-v1','x':464,'y':368,'width':96,'height':63,'image':'scenes/M1-map20-r01-v1.png','active':False,'feather':16,'worldOriginInFull':[16,32],'generatedSize':list(im.size),'pixelsPerLogicalPixel':[im.width/96,im.height/63],'sourceMapChunkSHA256':json.loads((R/'pal-25d/data/map20-depth.json').read_text(encoding='utf-8'))['sourceMapChunkSHA256'],'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'tool':'builtin image_gen','promptRecord':{'file':'scenes/M1-map20-r01-v1.prompt.txt'},'review':'pending-map-golden-and-scene-check'}
res,sheet=check(s,Image.open(R/'resources/pal98-reference/map-20-composite-full.png').convert('RGB'),np.ones((2048,2048),bool));sheet.thumbnail((1600,1600));sheet.save(E/'map20-registration.jpg',quality=92)
res.update(sheet='plan/inventory/C1-02/map20-registration.jpg',densityPass=min(s['pixelsPerLogicalPixel'])>=2.5,method='unmodified check_region.check on inactive candidate; not runtime acceptance')
for name,d in [('map20-checks.json',res),('map20-segment.json',s)]: (E/name).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(res,ensure_ascii=False))
