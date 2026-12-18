from pathlib import Path
import json, hashlib, subprocess, sys
R=Path(__file__).resolve().parents[2]; E=R/'plan/inventory/立绘人物'; H=R/'resources/pal98-hd'
rd=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sys.path.insert(0,str(R/'pal-25d/tools'));import check_sprites as c
a=c.load_assets(); old={}
for mp in ['manifest.json']+rd(H/'manifest.json').get('packs',[]):
 d=json.loads(subprocess.check_output(['git','show','HEAD:resources/pal98-hd/'+mp],cwd=R).decode('utf-8-sig'));old.update(d.get('assets',{}))
unchanged=[i for i in range(3,12) if a[f'mgo:2:{i}']==old[f'mgo:2:{i}']];assert len(unchanged)==9
p=rd(E/'f2-v1-preparation.json');assert all(sha(H/x)==h for x,h in p['protectedImageSHA256'].items());assert all(a[k]==v for k,v in p['oldMapping'].items())
for v in ['v6','v7']:
 d=rd(E/f'mgo2-{v}-generation.json');assert sha(R/d['image'])==d['sha256'];assert all(sha(R/x['image'])==x['sha256'] for x in d['cells'])
u=next(x for x in rd(R/'plan/queue/C2-sprites.json') if x['id']=='C2-mgo2');assert u['headProportionRework']['attempts']==2
f=rd(R/'plan/inventory/主角/P01-freeze-check.json');assert f['verdict']=='pass' and not f['unexpected']
out={'unit':'C2-mgo2','rule':17,'attempts':2,'activeVersion':'v7','unchangedFrames':unchanged,'protectedF0F2':'images and mappings unchanged','existingHDFreeze':f,'generatedHashes':'verified both sheets and six extracted frames','technicalFlags':len(rd(E/'mgo-2.json')['flagged']),'externalRuntimeZip':'retained under explicit user authorization; excluded from staging','runtimeValidation':'not performed','userConfirmation':'pending'}
(E/'P13-audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(out,ensure_ascii=False))
