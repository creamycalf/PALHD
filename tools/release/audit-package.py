"""Check every shipped runtime asset against its workspace source and APK copy."""
from pathlib import Path
import argparse
import hashlib
import json
import zipfile
from runtime_assets import runtime_files

p=argparse.ArgumentParser();p.add_argument('release');p.add_argument('--report',default='package-audit');a=p.parse_args()
if Path(a.release).name!=a.release or Path(a.report).name!=a.report:raise ValueError('single folder/file names required')
root=Path(__file__).resolve().parents[2];out=root/'deliverables'/a.release;pc=out/'PAL98-HD-PC';hd=root/'resources/pal98-hd'
selected=runtime_files(hd)
actual={f.relative_to(pc/'resources/pal98-hd').as_posix() for f in (pc/'resources/pal98-hd').rglob('*') if f.is_file()}
assert actual==set(selected),{'missing':sorted(set(selected)-actual),'unexpected':sorted(actual-set(selected))}
files=['resources/pal98-hd/'+f for f in selected]+['resources/pal98-runtime.zip','index.html']
for directory in ['app','engine/dist/bridge']:
    files.extend(f.relative_to(root).as_posix() for f in (root/directory).rglob('*') if f.is_file())
with zipfile.ZipFile(out/'PAL98-HD-Android-stage.apk') as apk:
    for name in files:
        expected=hashlib.file_digest((root/name).open('rb'),'sha256').digest()
        assert hashlib.file_digest((pc/name).open('rb'),'sha256').digest()==expected,name
        with apk.open('assets/www/'+name) as stream:assert hashlib.file_digest(stream,'sha256').digest()==expected,name
report=dict(release=a.release,filesCompared=len(files),mediaReferences=sum(Path(f).suffix in ['.png','.webp','.ogg','.wav','.mp3','.ttf','.otf'] for f in selected),
            allRuntimeFilesPresent=True,pcAndApkBytesMatchWorkspace=True,
            runtimeDataSHA256=hashlib.file_digest((pc/'resources/pal98-runtime.zip').open('rb'),'sha256').hexdigest())
(root/'qa'/f'{a.report}.json').write_text(json.dumps(report,indent=2),'utf8');print(json.dumps(report,indent=2))
