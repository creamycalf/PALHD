from pathlib import Path
from PIL import Image,ImageDraw
import json
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/C1-02'; HD=R/'resources/pal98-hd'
man=json.loads((HD/'scenes/manifest.json').read_text(encoding='utf-8')); maps=json.loads((R/'plan/inventory/maps.json').read_text(encoding='utf-8'))['maps']
outdoor={m['map'] for m in maps if m['place']=='outdoor'}
items=[s for s in man['segments'] if s.get('active') is not False and s['map'] in outdoor]
# 分批联系表用于第⑦项复核，结论另写；不自动以颜色指标冒充目检。
for start in range(0,len(items),20):
 sheet=Image.new('RGB',(1600,1120),(35,38,38));d=ImageDraw.Draw(sheet)
 for i,s in enumerate(items[start:start+20]):
  im=Image.open(HD/s['image']).convert('RGB');im.thumbnail((314,244));x=i%5*320;y=i//5*280
  sheet.paste(im,(x+(320-im.width)//2,y+32));d.text((x+4,y+3),f'{start+i+1}: map{s["map"]} {s["id"]}',fill='white')
 sheet.save(E/f'outdoor-audit-{start//20+1}.jpg',quality=94)
(E/'outdoor-audit-index.json').write_text(json.dumps([{'index':i+1,'map':s['map'],'id':s['id'],'image':s['image'],'status':'pending visual review'} for i,s in enumerate(items)],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(len(items),'outdoor active segments;', (len(items)+19)//20,'sheets')
