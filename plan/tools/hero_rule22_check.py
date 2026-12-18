from pathlib import Path
import sys,importlib.util,json,hashlib
R=Path.cwd();sys.path.insert(0,str(R/'pal-25d/tools'));s=importlib.util.spec_from_file_location('candidate',R/'pal-25d/tools/check_candidate.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
n,ver,grid=sys.argv[1:4];E=R/'plan/inventory/主角/rule22-23';D=R/'resources/pal98-hd/actors/hero-A-2026-12-07';p=D/f'mgo{n}-{ver}.png';m.OUT=E/'checks';name=f'mgo{n}-{ver}';sys.argv=['check_candidate.py','sheet',str(p),'--mgo',n,'--grid',grid,'--name',name]
# Explicit frame numbers also support special groups with >12 frames and padded grids.
import check_sprites as c
fs=c.load_orig()[int(n)][1];sys.argv+=['--frames',','.join(str(x['frame']) for x in fs)]
m.main();jp=m.OUT/f'{name}.json';r=json.loads(jp.read_text(encoding='utf-8'));r['sheet']=str((m.OUT/f'{name}.jpg').relative_to(R));jp.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');log={'mgo':int(n),'draft':ver,'grid':grid,'tool':'builtin image_gen','candidate':str(p.relative_to(R)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'check':str(jp.relative_to(R)),'enabled':False,'status':'technical flags pending visual review' if r['flagged'] or r['group'] else 'technical no flags; pending visual review and user confirmation'};(E/f'{name}-generation.json').write_text(json.dumps(log,ensure_ascii=False,indent=2),encoding='utf-8')
