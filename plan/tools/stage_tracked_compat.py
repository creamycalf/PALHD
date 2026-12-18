"""Run Claude's unchanged staging selector with an ignored-parent Git compatibility fix.

Only its explicit tracked-path git add -A becomes git add -u. All selection,
forbidden-path checks, SHA checks, limits and new-file handling stay in git_stage.py.
No blanket staging, LFS or protected tool source changes.
"""
import importlib.util
from pathlib import Path
import sys
R=Path(__file__).resolve().parents[2]
p=R/'pal-25d/tools/git_stage.py'
spec=importlib.util.spec_from_file_location('pal_stage',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
real=m.git
def git(*args,inp=None):
    if len(args)>1 and args[0]=='add' and args[1]=='-A':
        args=('add','-u',*args[2:])
    return real(*args,inp=inp)
m.git=git
sys.argv=[str(p),*sys.argv[1:]]
m.main()
