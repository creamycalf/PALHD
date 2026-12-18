"""Isolated commit of one named-character unit; preserve other windows' index."""
from pathlib import Path
import subprocess,json,os,sys,uuid
R=Path(__file__).resolve().parents[2];seq,queue,uid,prefix=sys.argv[1:5]
def git(*a,inp=None):return subprocess.check_output(['git',*a],cwd=R,input=inp)
main=json.loads((R/'resources/pal98-hd/manifest.json').read_text(encoding='utf-8-sig'));mans=['resources/pal98-hd/'+p for p in ['manifest.json']+main.get('packs',[]) if any(k.startswith(prefix) for k in json.loads((R/'resources/pal98-hd'/p).read_text(encoding='utf-8-sig')).get('assets',{}))]
qp='plan/queue/'+queue+'.json';shared=mans+[qp,'plan/STATUS.md'];row='C3 战斗人物队列' if queue.startswith('C3') else 'C2 精灵队列'
def merge(p,b):
 live=(R/p).read_text(encoding='utf-8-sig')
 if p==qp:
  base=json.loads(b);cur=json.loads(live);return json.dumps([next(x for x in cur if x['id']==uid) if u['id']==uid else u for u in base],ensure_ascii=False,indent=2)+'\n'
 if p in mans:
  base=json.loads(b);base['assets'].update({k:v for k,v in json.loads(live)['assets'].items() if k.startswith(prefix)});return json.dumps(base,ensure_ascii=False,indent=2)+'\n'
 new=next(x for x in live.splitlines() if x.startswith('| '+row+' |'));return '\n'.join(new if x.startswith('| '+row+' |') else x for x in b.splitlines())+'\n'
own=[p.relative_to(R).as_posix() for d in ['plan/inventory/立绘人物','resources/pal98-hd/battle-party/yueru-2026-12-06','resources/pal98-hd/actors/named-2026-12-06'] if (R/d).exists() for p in (R/d).rglob('*') if p.is_file()]
own += [p.relative_to(R).as_posix() for p in (R/'plan/tools').glob('named_*.py')]+[f'plan/handoffs/仙剑98重制-立绘人物-P{seq}.md']
summ=R/'plan/handoffs/仙剑98重制-立绘人物-汇总.md'
if summ.exists():own.append(summ.relative_to(R).as_posix())
saved={p:git('show',':'+p) for p in shared};temp=R/f'plan/scratch/named-{uuid.uuid4().hex}.index';os.environ['GIT_INDEX_FILE']=str(temp);git('read-tree','HEAD')
def put(p,body):
 oid=git('hash-object','-w','--stdin',inp=body.encode()).decode().strip();git('update-index','--add','--cacheinfo','100644',oid,p)
for p in shared:put(p,merge(p,git('show','HEAD:'+p).decode('utf-8-sig')))
git('add','-f','--',*own);git('commit','-m',f'仙剑98重制-立绘人物-P{seq}：{sys.argv[5]}');del os.environ['GIT_INDEX_FILE']
for p in shared:put(p,merge(p,saved[p].decode('utf-8-sig')))
git('add','-f','--',*own);temp.unlink();print(git('rev-parse','--short','HEAD').decode())
