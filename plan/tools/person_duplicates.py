"""Find exact original-frame duplicates of validated character frames; read-only."""
from pathlib import Path
import json,hashlib
from PIL import Image
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/人物'
cat=json.loads((R/'resources/pal98-catalog/mgo/manifest.json').read_text(encoding='utf-8'));assets={a['chunk']:a for a in cat['assets']};images={}
def signature(n,f):
 a=assets[n];p=R/'resources/pal98-catalog'/a['atlas']
 if p not in images:images[p]=Image.open(p).convert('RGBA')
 x,y,w,h=f['rect'];im=images[p].crop((x,y,x+w,y+h))
 return hashlib.sha256(str((im.size,f['anchor'])).encode()+im.tobytes()).hexdigest()
q=json.loads((R/'plan/queue/C2-sprites.json').read_text(encoding='utf-8'));known={}
for u in q:
 if u['status']!='accepted-auto':continue
 n=u['target']['mgo']
 for f in assets[n]['frames']:known[signature(n,f)]=f['id']
result=[]
for u in q:
 if u['chapter'] not in [1,2] or u['status']!='todo':continue
 n=u['target']['mgo'];a=assets.get(n)
 if not a:continue
 matches={f['id']:known[signature(n,f)] for f in a['frames'] if signature(n,f) in known}
 if matches:result.append({'group':n,'frames':len(a['frames']),'matched':matches,'complete':len(matches)==len(a['frames'])})
(E/'exact-original-frame-matches.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for x in result:print(x['group'],len(x['matched']),'/',x['frames'])
