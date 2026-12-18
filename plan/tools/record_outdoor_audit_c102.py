from pathlib import Path
from collections import Counter
import json
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/C1-02'
def rd(p):return json.loads(p.read_text(encoding='utf-8'))
def wr(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
items=rd(E/'outdoor-audit-index.json');q=rd(R/'plan/queue/M1-maps.json');inventory=rd(R/'plan/inventory/maps.json')['maps']
passed=set(range(46,56))|set(range(60,69))|set(range(76,80))
na={24,42,58,72,73,74,75,84,86,87,88}
pending={5,8,15,16,19,20,23,28,31,56,95,96,97,98}
for v in items:
 i=v['index'];v['sheet']=f'plan/inventory/C1-02/outdoor-audit-{(i-1)//20+1}.jpg'
 if i in passed:v.update(status='visual-pass-vegetation-only',note='有多色地面花草/草色层次或季节性花木，保留；不代表配准、三层红区边界或整章验收通过。')
 elif i in na:v.update(status='not-applicable-ground-vegetation',note='画面以水、桥、铺地为主，不为补花改变地面类型；维持原边界。')
 elif i in pending:v.update(status='pending-zone-closeup',note='岸边小区域/石铺庭院的许可植被范围需新zones与局部大图核实，联系表不足以判返修；未标通过。')
 else:
  v.update(status='rework',note='新第⑦项不合格：草地缺少丰富花草/草色变化，或树冠重复单一；按金样与三层文字约束返修，保留道路、门、农田、建筑、水的布局。')
  uid='M1-vegetation-'+v['id']+'-rework'
  if v['id']=='character15-pre-1-nw':v['queue']='M1-character15-pre-1-nw-rework';continue
  m=next(x for x in inventory if x['map']==v['map']); existing=next((u for u in q if u['target'].get('map')==v['map']),None)
  q.append({'id':uid,'order':(existing or {}).get('order',1000)+0.5+i/1000,'type':'map-region','target':{'map':v['map'],'region':v['id'],'splitBeforeGeneration':True},'chapter':m['chapter'],'refs':['resources/pal98-reference/map-'+str(v['map'])+'-composite-full.png','resources/pal98-hd/scenes/character13-shilipo-se-v4.png',v['sheet']],'spec':'plan/美术规格-2.5D兼容.md','status':'rework','attempts':0,'outputs':[],'checks':{'vegetationAudit':v['status'],'audit':'plan/inventory/C1-02/outdoor-vegetation-audit.json'},'notes':v['note']+' 大于512逻辑像素先拆块，先重跑新版deco_mask；历史运行图保留，未自动切换。'})
  v['queue']=uid
wr(E/'outdoor-vegetation-audit.json',{'date':'2026-12-04','basis':'用户新第⑦项；五张98分块联系表逐格目检，不把预览喂给模型','scope':'98 active outdoor segments on 12 maps; inactive golden candidates separate','counts':dict(Counter(v['status'] for v in items)),'items':items});wr(R/'plan/queue/M1-maps.json',q)
print(dict(Counter(v['status'] for v in items)))
