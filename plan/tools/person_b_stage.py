"""Use existing selector, restricted to B files and B changes in shared JSON."""
from pathlib import Path
import importlib.util,json,sys,subprocess,os
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd'
spec=importlib.util.spec_from_file_location('stage',R/'pal-25d/tools/git_stage.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
real=m.git
gp=R/os.environ.get('PAL_PERSON_B_STAGE_GROUPS','plan/inventory/人物B/owned-groups.json')
groups=set(json.loads(gp.read_text(encoding='utf-8-sig'))) if gp.exists() else {14,113,129}
root=json.loads((HD/'manifest.json').read_text(encoding='utf-8-sig'))
packs=[p for p in root.get('packs',[]) if any(any(k.startswith(f'mgo:{n}:') for n in groups) for k in json.loads((HD/p).read_text(encoding='utf-8-sig')).get('assets',{}))]
shared={'plan/queue/C2-sprites.json','resources/pal98-hd/manifest.json','resources/pal98-hd/characters/bible/manifest.json','plan/exceptions.md','plan/待确认.md'}|{'resources/pal98-hd/'+p for p in packs}
def own(p):
 return p in shared or p.startswith(('plan/inventory/人物B/','plan/tools/person_b_','resources/pal98-hd/characters/bible/群像-','resources/pal98-hd/actors/npc/reuse-fix-2026-12-06/mgo-0410-','plan/handoffs/仙剑98重制-人物B-','plan/inventory/人物B-')) or any(p.startswith((f'plan/inventory/人物/mgo{n}-',f'resources/pal98-hd/actors/story-2026-12-04/mgo-{n:04d}-')) for n in groups)
changes=m.tracked_changes
m.tracked_changes=lambda:[(st,p) for st,p in changes() if own(p) or p.startswith(m.FORBIDDEN)]
refs=m.referenced_hd;m.referenced_hd=lambda:{p for p in refs() if own(p)}
def git(*args,inp=None):
 if args[:2]==('add','-A'):args=('add','-u',*args[2:])
 out=real(*args,inp=inp)
 if 'ls-files' in args and '--others' in args:out=b'\0'.join(p.encode() for p in m.zlist(out) if own(p))
 return out
m.git=git;m.main()
if '--stage' not in sys.argv:raise SystemExit
# Remove only foreign paths accidentally selected by an earlier preview version;
# this changes the index only, leaving every working file intact.
foreign=[p for p in m.zlist(real('diff','--cached','--name-only','-z')) if not own(p)]
if foreign:real('restore','--staged','--pathspec-from-file=-','--pathspec-file-nul',inp='\0'.join(foreign).encode('utf-8'))
def rdhead(p):
 r=subprocess.run(['git','show','HEAD:'+p],cwd=R,capture_output=True)
 return r.stdout
for p in sorted(shared):
 path=R/p
 if not path.exists():continue
 before=rdhead(p)
 if not before:continue
 if p in ['plan/exceptions.md','plan/待确认.md']:
  body=before.decode('utf-8');lines=[l for l in path.read_text(encoding='utf-8').splitlines() if (any(f'C2-mgo{n}' in l for n in groups) or '人物B全量路人候选分类' in l) and l not in body]
  output=(body+'\n'+'\n'.join(lines)+'\n').encode('utf-8')
 else:
  base=json.loads(before.decode('utf-8-sig'));live=json.loads(path.read_text(encoding='utf-8-sig'))
  if p=='plan/queue/C2-sprites.json':
   ours={u['id']:u for u in live if u['target'].get('mgo') in groups}
   base=[ours.get(u['id'],u) for u in base]
  elif p.endswith('characters/bible/manifest.json'):
   base['candidates']=[c for c in base['candidates'] if not c.get('id','').startswith('人物B-群像-')]+[c for c in live['candidates'] if c.get('id','').startswith('人物B-群像-')]
  else:
   for key,val in live.get('assets',{}).items():
    if any(key.startswith(f'mgo:{n}:') for n in groups):base.setdefault('assets',{})[key]=val
   if 'storyGenerationSources' in live:
    base['storyGenerationSources']=[s for s in base.get('storyGenerationSources',[]) if s.get('group') not in groups]+[s for s in live['storyGenerationSources'] if s.get('group') in groups]
  output=(json.dumps(base,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
 oid=real('hash-object','-w','--stdin',inp=output).decode().strip()
 real('update-index','--add','--cacheinfo','100644',oid,p)
print('Shared index contains only B entries; working files preserved.')
