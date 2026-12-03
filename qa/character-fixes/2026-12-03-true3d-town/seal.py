import json,hashlib
from pathlib import Path
q=Path('qa/character-fixes/2026-12-03-true3d-town')
c=json.loads((q/'check.json').read_text())
paths=list(Path('app/experiments/yuhang-3d-town').glob('*'))+list(q.glob('*.png'))+[q/'check.json',q/'handoff.md']
v={'date':'2026-12-03','scope':'independent demo only','status':'fixed-camera candidate; not user accepted','frozenCamera':{'yaw':0.7853981633974483,'pitch':0.6154797086703873,'orthographicHalfHeight':17},'runtimeErrors':c['errors'],'keyboardMovement':[c['beforeMove']['pos'],c['afterMove']['pos']],'pointerMovement':c['afterTouch']['pos'],'cameraDragWheelUnchanged':all(c['cameraAfterInput'][k]==c['cameraAfterDragWheel'][k] for k in ['yaw','pitch','zoom']),'viewports':c['tests'],'visualInspected':['fixed-1920x1080.png','fixed-2560x1600.png'],'notTested':['4K','DPR>1','real monitor device scaling','phone physical touch','all occlusion positions','full original road/model alignment'],'collision':'original map1 plus demo rectangle and model boxes; differs from original','mainGameModified':False,'hashes':{str(p).replace(chr(92),'/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
(q/'verification.json').write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
