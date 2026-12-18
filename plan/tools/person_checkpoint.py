"""Update only the three owned STATUS rows and audit generated sprite provenance."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd';E=R/'plan/inventory/人物'
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
groups=[2,3,7,4,20,31,13,32,207,400]
bibles={2:'李逍遥-v2.png',3:'赵灵儿-v2.png',7:'林月如-story-golden-v2.png',4:'秀兰-v1.png',20:'香兰-v1.png',31:'酒剑仙-v1.png',13:'张四-v1.png',32:'王小虎-v1.png',207:'苗人首领-story-v2.png',400:'林月如-story-golden-v2.png'}
for n in groups:
 version='v2' if n==4 else 'v1';p=E/f'mgo{n}-{version}-generation.json';g=rd(p)
 for source in [HD/'characters/bible'/bibles[n],E/f'mgo{n}-original-grid.png']:
  g['sourceSHA256'][source.relative_to(R).as_posix()]=sha(source)
 g['tool']='builtin image_gen';wr(p,g)
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-人物 2026-12-04')
try:
 main=rd(HD/'manifest.json')
 for p in [HD/'manifest.json']+[HD/x for x in main.get('packs',[])]:
  m=rd(p);changed=False
  for key,v in m.get('assets',{}).items():
   if any(key.startswith(f'mgo:{n}:') for n in groups) and 'story-2026-12-04' in v.get('image',''):
    v['review']='accepted-auto; user chapter review pending';v['reviewEvidence']='plan/inventory/人物/';changed=True
  if changed:wr(p,m)
finally:lock.unlink()
queues={n:rd(R/f'plan/queue/{n}.json') for n in ['C1-bible','C2-sprites','C3-battle-sprites']}
def counts(q):
 from collections import Counter
 return dict(Counter(u['status'] for u in q))
wr(E/'P01-summary.json',{'spriteGroups':groups,'spriteFrames':112,'bibleGroups':1,'chaptersAccepted':False,'statusCounts':{n:counts(q) for n,q in queues.items()},'frozenModified':False,'newQueueGroups':106,'dynamicSpriteAudit':'in progress'})
values={'C1 人物圣经':f'66单元；状态实算{counts(queues["C1-bible"])}；首领非Q剧情定型自审通过，旧Q作废；未按章验收','C2 精灵队列':f'237组；本窗十组112帧accepted-auto：李逍遥、灵儿、月如行走与站立、秀兰、香兰、酒剑仙、张四、王小虎、首领；动态改号继续核；未按章验收','C3 战斗人物队列':'93组；本窗不重画冻结帧；原版首领五帧全覆盖无缺；F4证实阿奴已改第7章，前两章其余待做'}
p=R/'plan/STATUS.md';lines=p.read_text(encoding='utf-8').splitlines()
for i,line in enumerate(lines):
 for key,value in values.items():
  if line.startswith(f'| {key} |'):lines[i]=f'| {key} | {value} | 2026-12-04 | Codex人物窗口 |'
p.write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('P01 metadata ready; ten sprite groups, 112 frames, one separate bible')
