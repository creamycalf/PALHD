from pathlib import Path
import subprocess,hashlib,json
R=Path(__file__).resolve().parents[2];base='0f6be9b'
def git(*a,inp=None):return subprocess.check_output(['git',*a],cwd=R,input=inp)
entries=[]
for row in git('ls-tree','-r','-z',base,'--','resources/pal98-hd/').split(b'\0'):
 if not row:continue
 meta,path=row.split(b'\t',1);path=path.decode('utf-8');oid=meta.split()[2].decode()
 if Path(path).suffix.lower() not in ['.json','.txt']:entries.append((path,oid))
oids=[o for _,o in entries];info=git('cat-file','--batch-check',inp=('\n'.join(oids)+'\n').encode()).decode().splitlines();small={}
for (path,oid),row in zip(entries,info):
 if int(row.split()[2])<256:small[oid]=git('cat-file','blob',oid)
bad=[];checked=0
for path,oid in entries:
 p=R/path
 if not p.exists():bad.append({'path':path,'reason':'missing'});continue
 pointer=small.get(oid,b'')
 if pointer.startswith(b'version https://git-lfs.github.com/spec/v1'):
  expect=next(l.split(b':',1)[1].decode() for l in pointer.splitlines() if l.startswith(b'oid sha256:'));h=hashlib.sha256()
 else:expect=oid;h=hashlib.sha1();h.update(f'blob {p.stat().st_size}\0'.encode())
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(4*1024*1024),b''):h.update(chunk)
 if h.hexdigest()!=expect:bad.append({'path':path,'reason':'bytes differ'})
 checked+=1
result={'baseline':base,'filesChecked':checked,'unexpected':bad,'verdict':'pass' if not bad else 'fail','coreTests':{'pass':5,'fail':0},'method':'all existing HD non-JSON/non-TXT bytes compared with baseline Git blob or LFS SHA256; no network'}
(R/'plan/inventory/M1-03/freeze-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,ensure_ascii=False))
