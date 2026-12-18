from pathlib import Path
import json,sys,hashlib
from PIL import Image
from person_shared import save_unit
R=Path(__file__).resolve().parents[2];H=R/'resources/pal98-hd';E=R/'plan/inventory/立绘人物';n=int(sys.argv[1]);note=sys.argv[2];reports=[]
for v in ['v1','v2']:
 p=H/f'actors/named-2026-12-06/mgo{n}-rule18-{v}.png'
 if not p.exists():continue
 im=Image.open(p);im.load();reports.append({'image':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'size':im.size,'alphaZeroFraction':sum(im.getchannel('A').histogram()[:8])/(im.width*im.height),'prompt':f'plan/inventory/立绘人物/mgo{n}-rule18-{v}.prompt.txt','integrated':False,'tool':'builtin image_gen'})
p=E/f'mgo{n}-rule18-rejected.json';p.write_text(json.dumps({'attempts':reports,'reason':note,'runtimeMappingChanged':False,'userConfirmation':'pending'},ensure_ascii=False,indent=2),encoding='utf-8')
q=json.loads((R/'plan/queue/C2-sprites.json').read_text(encoding='utf-8-sig'));u=next(x for x in q if x['id']==f'C2-mgo{n}');u.setdefault('history',[]).append({k:u.get(k) for k in ['status','checks','notes']});u.update(status='needs-human',notes='第18条头身比重画：'+note,headProportionRework={'rule':18,'attempts':len(reports),'status':'needs-human'});u.setdefault('outputs',[]).extend([r['image'] for r in reports]+[p.relative_to(R).as_posix()]);save_unit(u)
print(n,'needs-human; old mappings kept')
