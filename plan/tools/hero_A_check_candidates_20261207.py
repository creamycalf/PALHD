from pathlib import Path
import importlib.util,sys,json
R=Path.cwd();sys.stdout.reconfigure(encoding='utf-8');p=R/'pal-25d/tools/check_candidate.py';s=importlib.util.spec_from_file_location('candidate',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.OUT=R/'plan/inventory/主角/candidate-check-2026-12-07'
D=R/'resources/pal98-hd/actors/hero-samples-2026-12-07';jobs=[]
for n,name in [(2,'李逍遥'),(3,'赵灵儿'),(7,'林月如'),(5,'阿奴')]:jobs.append((D/f'{name}-mgo{n}-A原版比例.png',n,'3x4',None,f'mgo{n}-A-review'))
jobs.extend([(D/'阿奴-mgo5-A-右下杖头修补-v1.png',5,'3x1','9,10,11','mgo5-A-staff-repair'),(D/'A-walk-offline/李逍遥-mgo2-A-walk-3x4.png',2,'3x4',None,'mgo2-A-offline')])
for png,n,grid,frames,name in jobs:
 sys.argv=['check_candidate.py','sheet',str(png),'--mgo',str(n),'--grid',grid,'--name',name]
 if frames:sys.argv+=['--frames',frames]
 m.main()
 j=m.OUT/f'{name}.json';d=json.loads(j.read_text(encoding='utf-8'));d['sheet']=str((m.OUT/f'{name}.jpg').relative_to(R));d['tool']='pal-25d/tools/check_candidate.py unchanged; output redirected to own inventory';j.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
