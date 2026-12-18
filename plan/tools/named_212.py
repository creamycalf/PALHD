from pathlib import Path
import json,hashlib,copy,sys
from PIL import Image
R=Path(__file__).resolve().parents[2];H=R/'resources/pal98-hd';E=R/'plan/inventory/立绘人物';p=H/'actors/named-2026-12-06/mgo212-v3.png';im=Image.open(p).convert('RGBA');assert im.getchannel('A').getextrema()[0]==0
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();main=rd(H/'manifest.json');before={};lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-立绘人物')
try:
 for mp in [H/'manifest.json']+[H/x for x in main.get('packs',[])]:
  m=rd(mp);k='mgo:212:0'
  if k not in m.get('assets',{}):continue
  before[mp.relative_to(H).as_posix()]={k:copy.deepcopy(m['assets'][k])};m['assets'][k].update(image=p.relative_to(H).as_posix(),sourceRect=[0,0,*im.size],review='self-reviewed; user confirmation pending',reviewEvidence='plan/inventory/立绘人物/');wr(mp,m)
finally:lock.unlink()
sys.path.insert(0,str(R/'pal-25d/tools'));import check_sprites as c;c.OUT=E;r=c.check_chunk(212,c.load_assets(),c.load_orig());refs=['resources/pal98-hd/actors/named-2026-12-06/mgo212-v2.png','plan/inventory/人物/expressions/mgo212-before-p1.png'];wr(E/'mgo212-v3-generation.json',{'image':p.relative_to(R).as_posix(),'sha256':sha(p),'prompt':'plan/inventory/立绘人物/mgo212-v3.prompt.txt','tool':'builtin image_gen','sourceReferences':refs,'referenceSHA256':{x:sha(R/x) for x in refs},'previousMapping':before,'placementsPreserved':True,'integrated':True})
sys.path.insert(0,str(R/'plan/tools'));from person_shared import save_unit
q=rd(R/'plan/queue/C2-sprites.json');u=next(x for x in q if x['id']=='C2-mgo212');u.setdefault('history',[]).append({k:u.get(k) for k in ['status','outputs','checks','notes']});u.update(status='accepted-auto',notes='立绘人物P02：只修弱痛表情与原嘴边/衣物/手腿血迹、血泊血滴；第二稿撤回鼻部无依据新增血迹；坐姿、锚点与显示范围保留；未用户验收。');u['outputs'].extend([p.relative_to(R).as_posix(),'plan/inventory/立绘人物/mgo212-v3-generation.json']);u['checks']={'registration':'registered','technicalValidation':f"{r['frames']}帧，{len(r['flagged'])}帧提示；详见mgo-212.json",'visualReview':u['notes'],'userConfirmation':'pending'};u['expressionRework'].update(status='self-reviewed',attempts=2,version='v3',changedFrames=[0]);save_unit(u);print([(x['frame'],x['flags']) for x in r['flagged']])
