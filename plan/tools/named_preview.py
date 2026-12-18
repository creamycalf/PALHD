from pathlib import Path
import importlib.util
R=Path(__file__).resolve().parents[2];s=importlib.util.spec_from_file_location('selector',R/'pal-25d/tools/git_stage.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def own(p):return p.startswith(('plan/tools/named_','plan/inventory/立绘人物/','plan/handoffs/仙剑98重制-立绘人物-','resources/pal98-hd/actors/named-2026-12-06/','resources/pal98-hd/battle-party/yueru-2026-12-06/')) or p in ['plan/STATUS.md','plan/queue/C2-sprites.json','plan/queue/C3-battle-sprites.json','resources/pal98-hd/manifest.json','resources/pal98-hd/actors/npc/manifest.json','resources/pal98-hd/battle-party/manifest.json']
# User explicitly authorized retaining this external zip change; never stage it.
authorized='resources/pal98-runtime.zip';changes=m.tracked_changes;m.tracked_changes=lambda:[(st,p) for st,p in changes() if p!=authorized and (own(p) or p.startswith(m.FORBIDDEN))]
refs=m.referenced_hd;m.referenced_hd=lambda:{p for p in refs() if own(p)};real=m.git
def git(*args,inp=None):
 out=real(*args,inp=inp)
 if 'ls-files' in args and '--others' in args:out=b'\0'.join(p.encode() for p in m.zlist(out) if own(p))
 return out
m.git=git;m.main()
