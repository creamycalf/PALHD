from pathlib import Path
import zipfile,shutil,hashlib,json,argparse
parser=argparse.ArgumentParser();parser.add_argument('--release-name',default='2026-11-15-stage');args=parser.parse_args()
if Path(args.release_name).name!=args.release_name:raise ValueError('release-name must be a single folder name')
root=Path.cwd();out=root/'deliverables'/args.release_name;pc=out/'PAL98-HD-PC'
shutil.copy2(out/'HANDOFF.md',pc/'HANDOFF.md')
(pc/'licenses').mkdir(exist_ok=True)
shutil.copy2(root/'vendor/sdlpal-master/LICENSE',pc/'licenses/SDLPAL-GPL-3.0.txt')
with zipfile.ZipFile(out/'PAL98-HD-source.zip','w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for folder in ['app','engine/bridge','engine/sdlpal','tools','tests','android/src']:
  for f in (root/folder).rglob('*'):
   if f.is_file() and '__pycache__' not in f.parts and f.suffix not in ['.o','.a','.exe','.dll'] :z.write(f,f.relative_to(root))
 for name in ['README.md','HANDOFF-LATEST.md','package.json','index.html','android/AndroidManifest.xml','engine/source-manifest.json','vendor/sdlpal-source.zip']:
  if (root/name).exists():z.write(root/name,name)
with zipfile.ZipFile(out/'PAL98-HD-PC.zip','w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for f in pc.rglob('*'):
  if f.is_file():z.write(f,f.relative_to(out))
report={}
for f in out.iterdir():
 if f.is_file() and f.suffix in ['.zip','.apk']:
  with f.open('rb') as stream: report[f.name]={'bytes':f.stat().st_size,'sha256':hashlib.file_digest(stream,'sha256').hexdigest()}
(out/'SHA256.json').write_text(json.dumps(report,indent=2),'utf8')
print(json.dumps(report,indent=2))
