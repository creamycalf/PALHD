"""Reproducible local PC and Android stage packaging. Does not change original game data."""
from pathlib import Path
import shutil,json,subprocess,zipfile,hashlib,os,argparse
from runtime_assets import runtime_files
root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser();parser.add_argument('--release-name',default='2026-11-15-stage');parser.add_argument('--refresh',action='store_true');args=parser.parse_args()
if Path(args.release_name).name!=args.release_name:raise ValueError('release-name must be a single folder name')
release=root/'deliverables'/args.release_name
pc=release/'PAL98-HD-PC'
if (pc/'resources').exists() and not args.refresh:raise SystemExit('Release already contains runtime files; use a fresh --release-name to preserve delivered builds.')
pc.mkdir(parents=True,exist_ok=True)
def copy(src,dst):
 if dst.exists() and src.stat().st_size==dst.stat().st_size:
  with src.open('rb') as a,dst.open('rb') as b:
   if hashlib.file_digest(a,'sha256').digest()==hashlib.file_digest(b,'sha256').digest():return
 dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
for folder in ['app','engine/dist/bridge']:
 shutil.copytree(root/folder,pc/folder,dirs_exist_ok=True)
hd=root/'resources/pal98-hd'
selected=runtime_files(hd)
if (pc/'resources/pal98-hd').exists():
 existing={p.relative_to(pc/'resources/pal98-hd').as_posix() for p in (pc/'resources/pal98-hd').rglob('*') if p.is_file()}
 if existing-set(selected):raise SystemExit('Stale runtime files: use a fresh release name.')
for name in selected:copy(hd/name,pc/'resources/pal98-hd'/name)
# Independent demos retain native collision data without shipping reference art.
for map_id in [1,4]:
 name=f'resources/pal98-reference/map-{map_id}-collision.json'
 copy(root/name,pc/name)
(release/'runtime-assets.json').write_text(json.dumps({'files':selected,'bytes':sum((hd/name).stat().st_size for name in selected)},indent=2),'utf8')
for name in ['index.html','resources/pal98-runtime.zip','vendor/sdlpal-web/jszip.min.js','tools/server.mjs','README.md']:
 copy(root/name,pc/name)
copy(Path(shutil.which('node')),pc/'runtime/node.exe')
node_license=Path(shutil.which('node')).parent/'LICENSE'
if not node_license.exists():
 node_version=subprocess.check_output([shutil.which('node'),'--version'],text=True).strip()
 node_license=root/'tools/release'/('NODE-'+node_version+'-LICENSE.txt')
if not node_license.exists():raise SystemExit('Missing matching Node runtime license: '+str(node_license))
copy(node_license,pc/'runtime/LICENSE')
(pc/'qa').mkdir(exist_ok=True)
(pc/'Start-PC.cmd').write_text('@echo off\ncd /d "%~dp0"\nset PAL_PORT=4176\nset PAL_HOST=0.0.0.0\nstart "PAL98" /min runtime\\node.exe tools\\server.mjs\ntimeout /t 2 >nul\nstart http://127.0.0.1:4176/\necho Phone and tablet: open http://YOUR-PC-IP:4176/ on the same Wi-Fi.\nipconfig\npause\n',encoding='ascii')
sdk=Path(r'F:\aiworkspace\codexworkspace\musicdl\.android-toolchain\sdk')
jdk=Path(r'C:\Users\lxx\.gradle\jdks\jetbrains_s_r_o_-21-amd64-windows.2')
bt=sdk/'build-tools/36.0.0';jar=sdk/'platforms/android-36/android.jar'
build=root/'android/build';build.mkdir(exist_ok=True)
env=os.environ.copy();env['JAVA_HOME']=str(jdk)
def run(args):subprocess.run([str(a) for a in args],check=True,env=env)
classes=build/'classes';classes.mkdir(exist_ok=True)
run([jdk/'bin/javac.exe','-encoding','UTF-8','-source','8','-target','8','-classpath',jar,'-d',classes,root/'android/src/local/pal98/hd/MainActivity.java'])
run([jdk/'bin/jar.exe','cf',build/'classes.jar','-C',classes,'.'])
run([jdk/'bin/java.exe','-cp',bt/'lib/d8.jar','com.android.tools.r8.D8','--lib',jar,'--min-api','26','--output',build,build/'classes.jar'])
unsigned=build/'unsigned.apk'
run([bt/'aapt2.exe','link','-o',unsigned,'-I',jar,'--manifest',root/'android/AndroidManifest.xml'])
with zipfile.ZipFile(unsigned,'a',zipfile.ZIP_STORED) as z:
 z.write(build/'classes.dex','classes.dex')
 for folder in ['app','resources','engine','vendor']:
  for f in sorted((pc/folder).rglob('*')):
   if f.is_file():z.write(f,'assets/www/'+f.relative_to(pc).as_posix())
 z.write(pc/'index.html','assets/www/index.html')
key=root/'android/local-debug.keystore'
if not key.exists():run([jdk/'bin/keytool.exe','-genkeypair','-keystore',key,'-storepass','android','-keypass','android','-alias','pal98','-keyalg','RSA','-validity','3650','-dname','CN=PAL98 Local Stage'])
run([bt/'zipalign.exe','-f','4',unsigned,build/'aligned.apk'])
apk=release/'PAL98-HD-Android-stage.apk'
run([jdk/'bin/java.exe','-jar',bt/'lib/apksigner.jar','sign','--ks',key,'--ks-key-alias','pal98','--ks-pass','pass:android','--out',apk,build/'aligned.apk'])
run([jdk/'bin/java.exe','-jar',bt/'lib/apksigner.jar','verify','--verbose',apk])
print('RELEASE '+str(release),flush=True)
for f in [apk,pc/'runtime/node.exe',pc/'engine/dist/bridge/sdlpal.wasm',pc/'resources/pal98-runtime.zip']:
 print(f.name,f.stat().st_size,hashlib.file_digest(f.open('rb'),'sha256').hexdigest(),flush=True)
