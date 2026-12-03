from pathlib import Path
import zipfile,hashlib,json
r=Path('deliverables/2026-11-15-stage');h=(r/'HANDOFF.md').read_bytes()
# Replace handoff entries without accumulating duplicate ZIP names.
for name,entry in [('PAL98-HD-PC.zip','PAL98-HD-PC/HANDOFF.md'),('PAL98-HD-source.zip','HANDOFF-LATEST.md')]:
 src=r/name;temp=r/(name+'.tmp')
 with zipfile.ZipFile(src) as old,zipfile.ZipFile(temp,'w') as new:
  for info in old.infolist():
   new.writestr(info,h if info.filename==entry else old.read(info.filename))
 temp.replace(src)
report={}
for f in r.iterdir():
 if f.is_file() and f.suffix in ['.zip','.apk']:
  with f.open('rb') as s:report[f.name]={'bytes':f.stat().st_size,'sha256':hashlib.file_digest(s,'sha256').hexdigest()}
(r/'SHA256.json').write_text(json.dumps(report,indent=2))
