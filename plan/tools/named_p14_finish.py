from pathlib import Path
import sys,json,hashlib,copy
from PIL import Image
R=Path(__file__).resolve().parents[2];H=R/'resources/pal98-hd';E=R/'plan/inventory/立绘人物'
sys.path.insert(0,str(R/'pal-25d/tools'));import check_sprites as c
rd=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
reports=[]
for v in ['v2','v3']:
 p=H/f'actors/named-2026-12-06/mgo7-rule16-{v}.png';im=Image.open(p);im.load()
 reports.append({'version':v,'image':p.relative_to(R).as_posix(),'sha256':sha(p),'size':im.size,'alphaZeroFraction':sum(im.getchannel('A').histogram()[:8])/(im.width*im.height),'prompt':f'plan/inventory/立绘人物/mgo7-rule16-{v}.prompt.txt','tool':'builtin image_gen','integrated':False,'visualReview':'v2四向重复同腿；v3正向改善，背向仍重复同腿，不满足全部四向交替迈步'})
wr(E/'mgo7-rule16-generation.json',reports)
a=c.load_assets();old={k:copy.deepcopy(v) for k,v in a.items() if k.startswith('mgo:593:')};before={};lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-立绘人物-P14')
try:
 main=rd(H/'manifest.json')
 for p in [H/'manifest.json']+[H/x for x in main.get('packs',[])]:
  m=rd(p);k='mgo:593:1'
  if k not in m.get('assets',{}):continue
  before[p.relative_to(H).as_posix()]={k:copy.deepcopy(m['assets'][k])};v=m['assets'][k];v['spriteBounds'][1]-=3;wr(p,m)
 q=rd(R/'plan/queue/C2-sprites.json');u=next(x for x in q if x['id']=='C2-mgo7');u.setdefault('history',[]).append({k:u.get(k) for k in ['status','outputs','checks','notes']});u.update(status='needs-human',notes='第16条新增两稿已用完：v2四向同腿，v3正向改善、背向仍未可靠交替；未接入，旧映射保留。',rule16Attempts=2);u.setdefault('outputs',[]).extend([r['image'] for r in reports]+['plan/inventory/立绘人物/mgo7-rule16-generation.json'])
 u=next(x for x in q if x['id']=='C2-mgo593');u.setdefault('history',[]).append({k:u.get(k) for k in ['status','checks','notes']});u.update(status='review',notes='第18条整体过小登记复核：当前三帧并非统一缩小；第1帧footDelta=3，登记向上修3，图片及锚点不变；比例目检待与李逍遥同比例复核，不称通过。');wr(R/'plan/queue/C2-sprites.json',q)
finally:lock.unlink()
c.OUT=E;r=c.check_chunk(593,c.load_assets(),c.load_orig());wr(E/'mgo593-rule18-registration.json',{'previousMapping':before,'imageHashes':{v['image']:sha(H/v['image']) for v in old.values()},'change':'frame1 spriteBounds.y minus3; all pixels, anchors, logical sizes unchanged','remainingFlags':r['flagged'],'userConfirmation':'pending'})
print('mgo7 two attempts archived without integration; mgo593 flags',len(r['flagged']))
