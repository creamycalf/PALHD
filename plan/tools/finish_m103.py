from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/M1-03';HD=R/'resources/pal98-hd'
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
q=rd(R/'plan/queue/M1-maps.json');mf=rd(HD/'scenes/manifest.json')
for label in ['new','ne']:
 for s,c in zip(rd(E/f'{label}-segments.json'),rd(E/f'{label}-checks.json')):
  uid=s['id'].rsplit('-v',1)[0];u=next(u for u in q if u['id']==uid)
  u['attempts']=max(u['attempts'],int(s['id'].rsplit('-v',1)[1]));u['status']='review';u['outputs']=list(dict.fromkeys(u['outputs']+['resources/pal98-hd/'+s['image'],f'plan/inventory/M1-03/{label}-review.jpg']))
  c.update(aiReview='天然草地小花与多层树冠符合新方向；原有森林外缘/草地开口和裁边大致对应，无新增水面、道路、建筑、人物动物。' if label=='ne' else '森林下缘、栅栏/房屋/门口/道路可辨，未见明显新增物件或花草覆盖门洞；r08 v3已缩小叶片尺度。',userConfirmation='pending chapter review',integration='inactive candidate',boundaryReview='联系表整体目检；原事件红色保护带尚未逐点验证，不等于全部通过',seamReview='整组接缝尚未通过；西北仍有草色/冠层细节差异，东北仅前三块，不切换')
  u['checks']=c;u['notes']=f'密度pass；配准{c["verdict"]}，unknown不当pass；内容联系表自审已做，但红区逐点及整组接缝未过，停review/active=false。'
  s['review']='reference-only-pending-boundaries-and-seams';old=next((i for i,x in enumerate(mf['segments']) if x['id']==s['id']),None)
  if old is None:mf['segments'].append(s)
  else:mf['segments'][old]=s
  wr(E/(s['id']+'-checks.json'),c)
for u in q:
 if u['id'] in [f'M1-map1-nw-r{i:02d}' for i in range(1,7)]:
  u['checks']['seamAuditM103']='plan/inventory/M1-03/nine-tile-seams.jpg；草色和冠层细节仍有块间差异；不启用'
  u['checks']['boundaryReviewM103']='整体轮廓复核；r03/r05/r06细小红区尚未逐点验证，不把粗查写作通过'
parent=next(u for u in q if u['id']=='M1-character15-pre-1-nw-rework')
parent['notes']='九块都有候选；最新配准r01-r05 unknown，r06-r09 pass；西北新3块密度通过，接缝仍有草色/冠层差异，红区细小点尚未核齐。旧运行大块保持，不启用。'
parent=next(u for u in q if u['id']=='M1-vegetation-character15-pre-1-ne-rework')
parent['notes']='拆九块；r01-r03已生成review（1pass/2unknown），r04-r09 todo。旧运行大块保持；必须整组接缝和红区核齐后再切换。'
parent['outputs']=['resources/pal98-hd/'+s['image'] for s in rd(E/'ne-segments.json')];parent['checks'].update(sheet='plan/inventory/M1-03/ne-review.jpg',report='plan/inventory/M1-03/ne-checks.json',partial=True)
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-M1-余杭-03 2026-12-04')
try:wr(HD/'scenes/manifest.json',mf)
finally:lock.unlink()
wr(R/'plan/queue/M1-maps.json',q)
raw=['4663a4e5-ca53-42be-b398-9df44d2d3619','fcfb171d-2931-4f87-8879-4339096b241e','87b2570b-1464-4162-8c11-b6d391ca4131','541726e3-ddea-45c9-9b76-723986ad9092','1efc6137-9ed0-4aa8-9923-540460a3d377','6cd25500-848d-43a1-9f4c-f068a69140e4','8fe65a13-2fe6-4fc4-b5d0-ca5af8c0a52a','6ce8a387-c9ca-4c03-9ac8-f4a386c4f95c','c30ea532-3183-40af-8d54-181d9a5ec93b']
ids=['nw-r07-v1','nw-r08-v1','nw-r09-v1','nw-r08-v2','nw-r09-v2','nw-r08-v3','ne-r01-v1','ne-r02-v1','ne-r03-v1'];log=[]
for suffix,uuid in zip(ids,raw):
 p=HD/f'scenes/M1-map1-{suffix}.png';g=rd(E/(p.stem+'-generation.json'));g['source']='C:/Users/lxx/.codex/generated_images/01a2400a-8c11-7e31-bb4e-659b6ee1bd9c/exec-'+uuid+'.png'
 region,chunk,ver=suffix.split('-');n=int(chunk[1:]);v=int(ver[1:])
 if region=='nw':
  actual=[f'plan/scratch/C1-02/map1-r{n:02d}-original.png','resources/pal98-hd/scenes/character13-shilipo-se-v4.png']
  if v==2:actual=[f'plan/inventory/M1-03/r{n:02d}-layout-4x.png',actual[1]]
  if n==8 and v==3:actual=['resources/pal98-hd/scenes/M1-map1-nw-r08-v2.png','resources/pal98-hd/scenes/M1-map1-nw-r05-v2.png','plan/inventory/M1-03/r08-layout-4x.png']
  g['generationReferences']=actual
 g['sourceSHA256'].update({ref:hashlib.sha256((R/ref).read_bytes()).hexdigest() for ref in g['generationReferences']});wr(E/(p.stem+'-generation.json'),g);log.append(g)
wr(E/'generation-log.json',log)
wr(E/'batch-review.json',{'generatedCalls':9,'newUnits':6,'existingCandidatesReviewed':6,'latestRegistration':{'pass':4,'unknown':2,'fail':0},'density':'6/6 pass','activeCandidates':0,'runtimeMappingChanged':False,'chapter1Accepted':False,'systemicCorrection':'原版4倍底图锁几何；邻块参照锁冠层尺度；没有accepted-auto地图需要回查','seams':'尚未通过；不以配准pass代替接缝和红区确认','evidence':['new-review.jpg','ne-review.jpg','nine-tile-seams.jpg','overlap-diagnostics.json']})
p=R/'plan/待确认.md';txt=p.read_text(encoding='utf-8');lines=txt.splitlines()
for i,l in enumerate(lines):
 if '| M1 map1西北新植被 |' in l:lines[i]='| 2026-12-04 | M1 map1西北新植被 | 九块候选齐；r06-r09配准pass、r01-r05unknown；草色/冠层接缝和细小红区未验收 | plan/inventory/M1-03/nine-tile-seams.jpg | 不启用；按章审图，不把unknown写成通过 |'
p.write_text('\n'.join(lines)+'\n',encoding='utf-8')
updates={'当前阶段':'第1章持续模式；余杭西北九块候选齐，东北前三块候选完成；接缝/红区未验收，第1章未可验收','M1 地图队列':f'{len(q)}单元；西北9 review（r06-r09配准pass，前5 unknown）；东北9子块：3 review（1pass/2unknown）+6 todo；旧室外返修继续','下一个窗口':'仙剑98重制-M1-余杭-04；先同步review；西北接缝与细小红区继续核，东北r04-r09优先生成；再推进第1章返修','冻结检查':'1817个基线已跟踪HD非JSON非TXT字节未变，核心5/5；plan/inventory/M1-03/freeze-check.json','入口与基线':'本窗返修前1e84077；收尾提交见仙剑98重制-M1-余杭-03交接卡。只本地，不推送'}
p=R/'plan/STATUS.md';lines=p.read_text(encoding='utf-8').splitlines()
for i,l in enumerate(lines):
 if l.startswith('| '):
  key=l.split('|')[1].strip()
  if key in updates:lines[i]=f'| {key} | {updates[key]} | 2026-12-04 | Codex |'
 for marker in ['- 当前证据：plan/inventory/C1-02/；本窗18次生图']:
  if l.startswith(marker):lines[i]='- 当前证据：plan/inventory/M1-03/；本窗9次生图，6新增地图子块：4pass/2unknown，密度全pass、全部inactive。原版4倍布局底图修正栅栏/民居偏移；第1章未验收，未试玩。'
p.write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('Saved six review candidates; queue units',len(q))
