from pathlib import Path
import json,hashlib,shutil,importlib.util
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/人物B/P10'
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for p in (R/'pal-25d/data/candidate-check').glob('mgo*-*.json'):
 if p.stem.startswith(tuple(f'mgo{n}-' for n in [202,203,204,218,304,305,316,403,463,469,475,482])) and (p.stem.endswith('registration-candidate') or p.stem=='mgo202-v1'):
  shutil.copy2(p,E/(p.stem+'-check.json'));shutil.copy2(p.with_suffix('.jpg'),E/(p.stem+'-check.jpg'))
reason='第一稿仍有迈步重复（1/2、4/5、10/11），红色边缘残留；不通过、不接入。脚本7帧提示均保留未解决，不冒称通过；本轮只画1稿，余1稿待续。'
o=rd(E/'mgo202-v1-check.json');wr(E/'mgo202-review.json',{'mgo':202,'status':'unfinished','candidateOnly':True,'runtimeIntegration':False,'reason':reason,'frameDecisions':{k:{'flags':v['flags'],'decision':'unresolved: '+reason} for k,v in o['results'].items() if v['flags']},'sha256':hashlib.sha256((E/'mgo202-v1.png').read_bytes()).hexdigest(),'tool':'builtin image_gen','attemptsThisSession':1})
base=rd(E/'baseline.json');s=importlib.util.spec_from_file_location('cs',R/'pal-25d/tools/check_sprites.py');cs=importlib.util.module_from_spec(s);s.loader.exec_module(cs);a=cs.load_assets()
wr(E/'final-audit.json',{'runtimeMappingsUnchanged':all(a[k]==v for k,v in base['assets'].items()),'manifestHashesUnchanged':all(hashlib.sha256((R/p).read_bytes()).hexdigest()==h for p,h in base['hashes'].items()),'coreTests':'5/5','gitStagePreview':'1140MB exceeds 800MB; exit 1; no stage requested','noGitCommit':True,'noActiveMappingWrites':True})
wr(E/'batch-summary.json',{'started':[202],'completed':[],'preparedOnly':[203,204,218,304,305,316,403,463,469,475,482],'next':[202,203,204,218,304,305,316,403,463,469,475,482],'stopReason':'git_stage preview exceeds 800MB; execution plan section9','heroRule23':'all excluded; no hero mappings touched','noGitCommit':True})
