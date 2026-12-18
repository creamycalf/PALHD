"""Reuse existing byte freeze audit without changing its source or old evidence."""
from pathlib import Path
import os,subprocess
R=Path(__file__).resolve().parents[2]
gitdir='C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1203-760-0_26.1203.760.0_x64__3k8sg7r9htsxt/dependencies/native/git/cmd'
os.environ['PATH']=gitdir+os.pathsep+os.environ['PATH']
os.environ.update(GIT_CONFIG_COUNT='1',GIT_CONFIG_KEY_0='safe.directory',GIT_CONFIG_VALUE_0=R.as_posix())
src=(R/'plan/tools/freeze_m103.py').read_text(encoding='utf-8').replace('plan/inventory/M1-03/freeze-check.json','plan/inventory/人物/freeze-check.json').replace("'coreTests':{'pass':5,'fail':0},",'')
exec(compile(src,'freeze_m103.py','exec'))
result=subprocess.run(['node','--test','tests/core.test.mjs'],cwd=R,capture_output=True,text=True)
(R/'plan/inventory/人物/core-tests.txt').write_text(result.stdout+result.stderr,encoding='utf-8')
print('core test exit',result.returncode)
raise SystemExit(result.returncode)
