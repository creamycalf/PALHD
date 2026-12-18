from pathlib import Path
import json,sys,hashlib
R=Path.cwd();E=R/'plan/inventory/主角/rule22-23';n,vers,note=sys.argv[1:4];versions=vers.split(',');logs=[]
for v in versions:
 p=E/f'mgo{n}-{v}-generation.json';d=json.loads(p.read_text(encoding='utf-8'));d['status']='needs-human; two drafts exhausted; not enabled';d['visualReview']=note;d['userConfirmation']='pending (approved base appearance does not approve these action revisions)';prompt=R/f'resources/pal98-hd/actors/hero-A-2026-12-07/mgo{n}-{v}.prompt.txt';d['prompt']=str(prompt.relative_to(R));d['promptSHA256']=hashlib.sha256(prompt.read_bytes()).hexdigest() if prompt.exists() else None;d['sourceReferences']=['resources/pal98-hd/actors/hero-samples-2026-12-07/林月如-mgo7-A原版比例.png','resources/pal98-hd/characters/bible/林月如-portrait-golden-v1.png',f'plan/inventory/主角/rule22-23/mgo{n}-original.png' if n!='7' else 'plan/inventory/主角/hero-samples-mgo7-original.png'];d['sourceSHA256']={x:hashlib.sha256((R/x).read_bytes()).hexdigest() for x in d['sourceReferences']};p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8');logs.append(d)
ledger=E/'progress.json';data=json.loads(ledger.read_text(encoding='utf-8')) if ledger.exists() else {};data[n]={'drafts':versions,'status':'needs-human','note':note,'enabled':False,'checks':[d['check'] for d in logs]};ledger.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
p=R/'plan/exceptions.md';text=p.read_text(encoding='utf-8');tag=f'主角A-2026-12-07 mgo{n}'
if tag not in text:p.write_text(text+f'\n- {tag}：两次候选返修后仍不合格，{note}；检查见plan/inventory/主角/rule22-23/checks/mgo{n}-{versions[-1]}.jpg。旧图/启用映射不动，继续下一组。\n',encoding='utf-8')
print(n,'recorded needs-human; continue')
