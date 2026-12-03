from pathlib import Path
import json,hashlib
r=Path.cwd();m=json.loads((r/'resources/pal98-hd/actors/npc/manifest.json').read_text('utf8'));cat=json.loads((r/'resources/pal98-catalog/mgo/manifest.json').read_text('utf8'));original=next(x for x in cat['assets'] if x['chunk']==107)
for f in original['frames']:
 a=m['assets'][f['id']];assert a['logicalSize']==f['sourceSize'];assert a['anchor']==f['anchor'];assert a['review']=='pending-in-engine'
source=json.loads((r/'engine/source-manifest.json').read_text('utf8'));bad=[p for p,h in source['files'].items() if hashlib.sha256((r/'engine/sdlpal'/p).read_bytes()).hexdigest()!=h];assert not bad
report={'npc107Frames':12,'logicalSizesAndAnchorsMatch':True,'artReview':'direction atlas reviewed; story animation acceptance pending','upstreamFilesChecked':len(source['files']),'changedUpstreamFiles':bad,'runtimeDataSHA256':hashlib.sha256((r/'resources/pal98-runtime.zip').read_bytes()).hexdigest()}
(r/'qa/r2-invariants.json').write_text(json.dumps(report,indent=2),'utf8');print(json.dumps(report,indent=2))
