from pathlib import Path
import json,sys,hashlib
from PIL import Image,ImageDraw
R=Path.cwd();sys.path.insert(0,str(R/'pal-25d/tools'));import check_sprites as c
E=R/'plan/inventory/主角';D=R/'resources/pal98-hd/actors/hero-samples-2026-12-07';E.mkdir(exist_ok=True);D.mkdir(exist_ok=True)
q=json.loads((R/'plan/queue/C2-sprites.json').read_text(encoding='utf-8-sig'));o=c.load_orig();a=c.load_assets();meta={}
for n in [2,3,7,5]:
 u=next(u for u in q if u['id']==f'C2-mgo{n}');print(n,u.get('name'),u.get('category'),u['target'])
 atlas,fs=o[n];im=c.image(c.CAT/atlas);sheet=Image.new('RGB',(720,880),'#777777');dr=ImageDraw.Draw(sheet)
 for i,f in enumerate(fs):
  x,y,w,h=f['rect'];cr=im.crop((x,y,x+w,y+h));cr=cr.resize((w*4,h*4),Image.Resampling.NEAREST);xx=(i%3)*240+(240-cr.width)//2;yy=(i//3)*220+210-cr.height;sheet.paste(cr,(xx,yy),cr);dr.text(((i%3)*240+6,(i//3)*220+4),str(i),fill='white')
 sheet.save(E/f'hero-samples-mgo{n}-original.png');meta[str(n)]={'queueName':u.get('name'),'category':u.get('category'),'frames':fs,'atlas':atlas,'currentFlipX':{k:v.get('flipX',False) for k,v in a.items() if k.startswith(f'mgo:{n}:')}}
mans=[R/'resources/pal98-hd/manifest.json']+[R/'resources/pal98-hd'/x for x in json.loads((R/'resources/pal98-hd/manifest.json').read_text(encoding='utf-8-sig')).get('packs',[])]
meta['manifestSHA256']={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in mans};(E/'hero-samples-2026-12-07-source.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
