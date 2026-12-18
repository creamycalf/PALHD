"""Apply explicitly supplied visual review notes to B concepts under shared lock."""
from pathlib import Path
import json,sys
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd'
reviews=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-人物B 2026-12-05')
try:
 mf=HD/'characters/bible/manifest.json';obj=json.loads(mf.read_text(encoding='utf-8-sig'))
 for name,value in reviews.items():
  state,note=value
  p=HD/('characters/bible/群像-'+name+'.json');d=json.loads(p.read_text(encoding='utf-8-sig'))
  d['status']=state;d['checks']['aiReview']=note
  d['checks']['userConfirmation']='pending chapter review'
  p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
  for c in obj['candidates']:
   if c.get('image')==d['image']:c['review']=state
 mf.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
finally:lock.unlink()
