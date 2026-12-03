import json,hashlib
from pathlib import Path
q=Path('qa/character-fixes/2026-12-03-true3d-town')
v=json.loads((q/'verification.json').read_text(encoding='utf-8'))
v['offlineDelivery']={'dependencies':'delivery-dependencies.json','check':'offline-check.json','pass':True,'requiredFileCount':39,'unexpectedRequests':0,'pageErrors':0,'nonBlockingWarnings':'four GPU stall due to ReadPixels warnings recorded','candidate':'independent inn courtyard only; APK/WebView and user visual acceptance unverified'}
for p in [Path('app/experiments/yuhang-3d-town/town.mjs'),Path('app/experiments/yuhang-3d-town/README.md'),q/'handoff.md',q/'delivery-dependencies.json',q/'offline-check.json',q/'offline-1920x1080.png']:
 v['hashes'][p.as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
(q/'verification.json').write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
