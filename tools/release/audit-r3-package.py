from pathlib import Path
import json,hashlib
root=Path.cwd();pc=root/'deliverables/2026-11-15-r3/PAL98-HD-PC';hd=pc/'resources/pal98-hd'
m=json.loads((hd/'manifest.json').read_text('utf8'));assets=dict(m['assets'])
for p in m['packs']:assets.update(json.loads((hd/p).read_text('utf8'))['assets'])
refs=set(a['image'] for a in assets.values());refs.update(s['image'] for s in json.loads((hd/'scenes/manifest.json').read_text('utf8'))['segments'] if s['active'])
for name,key in [('music-manifest.json','tracks'),('sfx-manifest.json','sounds')]:refs.update('audio/'+x['file'] for x in json.loads((hd/'audio'/name).read_text('utf8'))[key])
missing=[p for p in refs if not (hd/p).is_file()];assert not missing,missing
changed=[]
for p in refs:
 if hashlib.sha256((hd/p).read_bytes()).digest()!=hashlib.sha256((root/'resources/pal98-hd'/p).read_bytes()).digest():changed.append(p)
assert not changed
report={'uniqueReferencedRuntimeMedia':len(refs),'missing':missing,'changedMediaBytes':changed,'runtimeDataUnchanged':(pc/'resources/pal98-runtime.zip').read_bytes()==(root/'resources/pal98-runtime.zip').read_bytes()}
(root/'qa/r3-package-audit.json').write_text(json.dumps(report,indent=2),'utf8');print(json.dumps(report,indent=2))
