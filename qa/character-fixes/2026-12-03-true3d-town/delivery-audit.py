from pathlib import Path
import json,hashlib,importlib.util
root=Path(__file__).resolve().parents[3]
q=root/'qa/character-fixes/2026-12-03-true3d-town'
hd=root/'resources/pal98-hd'
required={}
def add(p,reason):
    p=p.replace('\\','/')
    required.setdefault(p,[]).append(reason)
add('app/experiments/yuhang-3d-town/index.html','demo entry, inline CSS/UI')
add('app/experiments/yuhang-3d-town/town.mjs','demo geometry/renderer/input module')
add('app/hd-assets.mjs','shared presentation asset loader imported by demo')
add('resources/pal98-reference/map-1-collision.json','original map1 collision fetched at startup')
add('resources/pal98-hd/scenes/manifest.json','map1 active terrain source registry')
scenes=json.loads((hd/'scenes/manifest.json').read_text(encoding='utf-8'))
for seg in scenes['segments']:
    if seg['map']==1 and seg.get('active'):
        add('resources/pal98-hd/'+seg['image'],'active map1 terrain texture '+seg['id'])
add('resources/pal98-hd/manifest.json','HDAssets root registry')
m=json.loads((hd/'manifest.json').read_text(encoding='utf-8'))
assets=dict(m['assets'])
for pack in m.get('packs',[]):
    add('resources/pal98-hd/'+pack,'HDAssets.load reads every pack before preloading')
    assets.update(json.loads((hd/pack).read_text(encoding='utf-8'))['assets'])
warm={'mgo:2','mgo:193','mgo:627','mgo:628','rgm:1','rgm:55'}
for key,a in assets.items():
    if not a.get('disabled') and ':'.join(key.split(':')[:2]) in warm:
        add('resources/pal98-hd/'+a['image'],'HDAssets.load warm preload '+':'.join(key.split(':')[:2]))
        if a.get('displayPatch'):
            add('resources/pal98-hd/'+a['displayPatch']['image'],'warm sprite display patch')
spec=importlib.util.spec_from_file_location('runtime_assets',root/'tools/release/runtime_assets.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
selected=set()
for p in mod.runtime_files(hd):
    p=hd/p
    try:selected.add(p.resolve().relative_to(root).as_posix())
    except ValueError:pass
records=[]
for p,reasons in sorted(required.items()):
    f=root/p
    records.append({'path':p,'exists':f.is_file(),'bytes':f.stat().st_size if f.is_file() else None,'sha256':hashlib.sha256(f.read_bytes()).hexdigest() if f.is_file() else None,'reasons':sorted(set(reasons)),'inHdRuntimeFiles':p in selected})
result={'date':'2026-12-03','demo':'app/experiments/yuhang-3d-town/index.html','requiredFiles':[r['path'] for r in records],'files':records,'totalBytes':sum(r['bytes'] or 0 for r in records),'missing':[r['path'] for r in records if not r['exists']],'outsideHdRuntimeFiles':[r['path'] for r in records if not r['inHdRuntimeFiles']],'packagingRule':'runtime_files(hd) selects HD resources only; copy application tree separately and explicitly include map1-collision.json. QA evidence is optional documentation, not a browser runtime dependency.','optionalLaunchFiles':['tools/server.mjs'],'optionalDocumentation':['app/experiments/yuhang-3d-town/README.md','qa/character-fixes/2026-12-03-true3d-town/handoff.md','qa/character-fixes/2026-12-03-true3d-town/verification.json','qa/character-fixes/2026-12-03-true3d-town/delivery-dependencies.json'],'notRequired':['resources/pal98-reference/map-1-composite-full.png (obsolete sampler removed)','engine/dist/','resources/pal98-runtime.zip','QA screenshots/scripts for browser execution'],'candidateScope':{'geometry':['original inn only','two original-position trees'],'otherMapObjects':'baked into ground texture, not 3D','camera':'fixed original 2:1 direction','movement':'map1 collision plus demo bounds/model box, differs from original','mainGameReplacement':False,'userVisualAcceptance':'open','offlineStatus':'see offline-check.json; actual isolated whitelist test required'}}
(q/'delivery-dependencies.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'requiredCount':len(records),'missing':result['missing'],'outsideHdRuntimeFiles':result['outsideHdRuntimeFiles'],'bytes':result['totalBytes']},ensure_ascii=False))
