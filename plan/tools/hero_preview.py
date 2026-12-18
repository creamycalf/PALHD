"""Read-only git_stage preview restricted to this window, keeping forbidden checks."""
from pathlib import Path
import importlib.util
R=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('selector',R/'pal-25d/tools/git_stage.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def own(p):return p in ['resources/pal98-hd/manifest.json','resources/pal98-hd/actors/npc/manifest.json','plan/queue/C2-sprites.json','plan/STATUS.md'] or p.startswith(('plan/tools/hero_','plan/inventory/主角/','resources/pal98-hd/actors/hero-2026-12-05/','plan/handoffs/仙剑98重制-主角-'))
changes=m.tracked_changes;m.tracked_changes=lambda:[(st,p) for st,p in changes() if own(p) or p.startswith(m.FORBIDDEN)]
refs=m.referenced_hd;m.referenced_hd=lambda:{p for p in refs() if own(p)}
real=m.git
def git(*args,inp=None):
 out=real(*args,inp=inp)
 if 'ls-files' in args and '--others' in args:out=b'\0'.join(p.encode() for p in m.zlist(out) if own(p))
 return out
m.git=git;m.main()
