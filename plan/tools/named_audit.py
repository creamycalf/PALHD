from pathlib import Path
import json,hashlib,sys
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/立绘人物';H=R/'resources/pal98-hd';sys.path.insert(0,str(R/'pal-25d/tools'));import check_sprites as c
rd=lambda p:json.loads(p.read_text(encoding='utf-8-sig'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();a=c.load_assets();prep=rd(E/'f2-v1-preparation.json');bad=[p for p,h in prep['protectedImageSHA256'].items() if sha(H/p)!=h];changedProtectedKeys=[k for k,v in prep['oldMapping'].items() if a.get(k)!=v]
for p in E.glob('mgo*-reuse-review.json'):
 for image,h in rd(p)['pixelSHA256'].items():
  if sha(H/image)!=h:bad.append(image)
reg=[rd(E/f'mgo{n}-registration-review.json') for n in [177,314,452,453,591]];assert all(x['anchorsUnchanged'] and x['imageBytesUnchanged'] for x in reg)
q=rd(R/'plan/queue/C2-sprites.json');remaining=sorted([u for u in q if u['status']=='reuse-fix' and 5<=u.get('chapter',0)<=9],key=lambda u:(u['chapter'],u['order']));ids=[212,207,251,402,177,314,452,453,481,489,591];out={'processedUnits':12,'F2':'needs-human; old runtime mapping retained','C2SelfReviewed':{n:next(u['status'] for u in q if u['id']==f'C2-mgo{n}') for n in ids},'registrationFramesChanged':sum(len(x['changedFrames']) for x in reg),'oldImagesChanged':bad,'protectedF0F2MappingsChanged':changedProtectedKeys,'remainingLaterChapterReuseFix':len(remaining),'nextUnits':[u['id'] for u in remaining[:7]],'runtimeValidation':'not performed','userConfirmation':'pending'};assert not bad and not changedProtectedKeys;(E/'P12-audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(out,ensure_ascii=False))
