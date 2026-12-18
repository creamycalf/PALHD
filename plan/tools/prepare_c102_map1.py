from pathlib import Path
import json
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[2]; S=R/'plan/scratch/C1-02'; E=R/'plan/inventory/C1-02'
orig=Image.open(R/'resources/pal98-reference/map-1-composite-full.png').convert('RGB')
deco=Image.open(R/'pal-25d/data/deco/map1-deco-preview.png').convert('RGB')
targets=[];sheet=Image.new('RGB',(1440,1440),(35,38,38));d=ImageDraw.Draw(sheet)
for row,y in enumerate([-8,360,728]):
 for col,x in enumerate([-16,352,720]):
  i=row*3+col+1;w=min(384,1040-x);h=min(384,1032-y);p=S/f'map1-r{i:02d}-original.png'
  im=orig.crop((x+16,y+32,x+16+w,y+32+h));im.save(p)
  deco.crop((x,y,x+w,y+h)).save(S/f'map1-r{i:02d}-deco.png')
  im.thumbnail((464,440));sheet.paste(im,(col*480,row*480+30));d.text((col*480+5,row*480+5),f'r{i:02d}: {x},{y},{w},{h}',fill='white')
  targets.append({'id':f'M1-map1-nw-r{i:02d}','map':1,'x':x,'y':y,'width':w,'height':h,'worldOriginInFull':[16,32],'overlap':16,'feather':16})
sheet.save(E/'map1-split-inputs.jpg',quality=92)
(E/'map1-targets.json').write_text(json.dumps(targets,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
