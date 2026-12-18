"""Commit owned hero group through isolated index, preserve foreign staging."""
from pathlib import Path
import json,subprocess,os,sys,uuid
R=Path(__file__).resolve().parents[2]
seq=sys.argv[1]; n=int(sys.argv[2]); message=sys.argv[3]
groups={n}|({int(x) for x in sys.argv[4].split(',')} if len(sys.argv)>4 else set())
def git(*a,inp=None):return subprocess.check_output(['git',*a],cwd=R,input=inp)
def merge(p,old,live):
 if p.endswith('.json'):
  base=json.loads(old);cur=json.loads(live)
  if isinstance(base,list):base=[next((x for x in cur if x['id']==u['id']),u) if any(u['id']==f'C2-mgo{g}' for g in groups) else u for u in base]
  else:
   for k,v in cur.get('assets',{}).items():
    if k.startswith(f'mgo:{n}:') and v.get('image','').startswith('actors/hero-2026-12-05/'):base['assets'][k]=v
  return json.dumps(base,ensure_ascii=False,indent=2)+'\n'
 row=next(x for x in live.splitlines() if x.startswith('| C2 精灵队列 |'))
 return '\n'.join(row if x.startswith('| C2 精灵队列 |') else x for x in old.splitlines())+'\n'
shared=['resources/pal98-hd/manifest.json','resources/pal98-hd/actors/npc/manifest.json','plan/queue/C2-sprites.json','plan/STATUS.md']
own=['plan/tools/hero_walk.py','plan/tools/hero_stage.py','plan/tools/hero_freeze.py',f'plan/handoffs/仙剑98重制-主角-P{seq}.md']
own += [p.relative_to(R).as_posix() for p in (R/'plan/tools').glob('hero_*.py') if p.relative_to(R).as_posix() not in own]
own += [p.relative_to(R).as_posix() for p in (R/'plan/handoffs').glob('仙剑98重制-主角-汇总.md')]
own += [p.relative_to(R).as_posix() for d in ['plan/inventory/主角','resources/pal98-hd/actors/hero-2026-12-05'] for p in (R/d).rglob('*') if p.is_file()]
saved={p:git('show',':'+p) for p in shared}
temp=R/f'plan/scratch/hero-P{seq}-{uuid.uuid4().hex}.index'
os.environ['GIT_INDEX_FILE']=str(temp);git('read-tree','HEAD')
for p in shared:
 output=merge(p,git('show','HEAD:'+p).decode('utf-8-sig'),(R/p).read_text(encoding='utf-8-sig'))
 oid=git('hash-object','-w','--stdin',inp=output.encode()).decode().strip();git('update-index','--add','--cacheinfo','100644',oid,p)
git('add','-f','--',*own)
git('commit','-m','仙剑98重制-主角：中断补交' if '--interrupt' in sys.argv[5:] else f'仙剑98重制-主角-P{seq}：{message}')
del os.environ['GIT_INDEX_FILE']
for p in shared:
 output=merge(p,saved[p].decode('utf-8-sig'),(R/p).read_text(encoding='utf-8-sig'))
 oid=git('hash-object','-w','--stdin',inp=output.encode()).decode().strip();git('update-index','--add','--cacheinfo','100644',oid,p)
git('add','-f','--',*own)
temp.unlink();print(git('rev-parse','--short','HEAD').decode())
