from pathlib import Path
import json,sys,hashlib
from person_shared import save_unit
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/立绘人物';H=R/'resources/pal98-hd';rd=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for n in [526,527]:
 q=rd(R/'plan/queue/C2-sprites.json');u=next(x for x in q if x['id']==f'C2-mgo{n}');r=rd(E/f'mgo-{n}.json');note='第18条头身比重画：v1全12帧，四向头宽一致，约三头身；身份衣饰与旧图一致，手交握与裙摆行走保留。带留白同比例目检通过，旧逻辑格预览横裁不作为正式绘制结论；未实走或用户确认。'
 if n==527:note+='12处color提示为白纱/绿裙面积变化，目检色类与原图一致，不另调色。'
 u.setdefault('history',[]).append({k:u.get(k) for k in ['status','checks','outputs','notes']});u.update(status='accepted-auto',notes=note,headProportionRework={'rule':18,'attempts':1,'version':'v1','status':'self-reviewed'});u['checks']={'registration':'registered','technicalValidation':f"12帧，{len(r['flagged'])}处提示，详见mgo-{n}.json",'visualReview':note,'userConfirmation':'pending'};u.setdefault('outputs',[]).extend([f'resources/pal98-hd/actors/named-2026-12-06/mgo{n}-rule18-v1.png',f'plan/inventory/立绘人物/mgo{n}-rule18-v1-generation.json','plan/inventory/立绘人物/P15-proportion-review.png',f'plan/inventory/立绘人物/mgo{n}-rule18-walk.gif']);save_unit(u)
 for suffix in ['v1-generation']:
  p=E/f'mgo{n}-rule18-{suffix}.json';d=rd(p);refs=[f'plan/inventory/立绘人物/mgo{n}-rule18-before.png','resources/pal98-hd/characters/bible/李逍遥-v1.png'];d.update(sourceReferences=refs,referenceSHA256={x:hashlib.sha256((R/x).read_bytes()).hexdigest() for x in refs});wr(p,d)
for n in [99,103]:
 p=R/'plan/exceptions.md';s=p.read_text(encoding='utf-8');line=f'\n- C2-mgo{n}：第18条两稿到限，重复迈步或背景不合格，未接入；plan/inventory/立绘人物/mgo{n}-rule18-rejected.json。\n';p.write_text(s+line,encoding='utf-8')
p=R/'plan/STATUS.md';s=p.read_text(encoding='utf-8');line='| C2 精灵队列 | 立绘人物P15：第18条526/527全12帧重画自审通过；99/103两稿待人工未接入；583原版非普通人形误列，保留旧图；593比例仍待审；未实走或用户确认 | 2026-12-07 | Codex立绘人物窗口 |';p.write_text('\n'.join(line if x.startswith('| C2 精灵队列 |') else x for x in s.splitlines())+'\n',encoding='utf-8')
p=R/'plan/handoffs/仙剑98重制-立绘人物-汇总.md';s=p.read_text(encoding='utf-8').replace('已存档至第十四点','已存档至第十五点');s=s.replace('接下来继续第18条mgo99/103/526/527/562/583/609重画及593比例复核','P15完成526/527全12帧重画自审；99/103两稿待人工未接入；583原版即非普通人形，误列排除，像素映射不变。接下来继续第18条mgo562/609身份类别核对后修正及593比例复核');p.write_text(s,encoding='utf-8')
card='''# 立绘人物存档 P15
- 2026-12-07；第18条：mgo526/527各全12帧，v1自审通过，未用户确认。
- 526技术零提示；527仅12处color提示，目检白纱、绿裙、金边身份色类一致，保留提示。
- mgo99/103各两稿到限：迈步同腿、背景或比例问题，needs-human；旧运行映射保留。
- mgo583核对原版6倍图，原版也是无脸深绿色轮廓，不按普通人形放大头，旧图映射不变；foot=4保留待实走。
- 审图P15-proportion-review.png；526/527原步态动图均在plan/inventory/立绘人物/，仅渲染预览。
- 检查工具裁到原逻辑格，新增头宽会被预览截断；正式HDAssets.draw常规绘制不设该裁框。已用带留白预览核全轮廓，不改引擎和逻辑尺寸。
- 下一步：mgo562/609核对类别后修正、593比例复核；207先核Boss例外，月如mgo7额度用完不追加。
## 场景动态与人物落脚
- 旧锚点和逻辑尺寸保留；按原版身体可见沿登记，未实走，不称验收。
## 宽屏与分辨率适配
- 本轮未实测；不修改渲染层。
## 过场动画（后置）
- 无变化。
## 剧情场景音乐参考（音乐音效最后）
- 无变化。
- 本地提交：见本卡对应P15提交，未推送。
''';(R/'plan/handoffs/仙剑98重制-立绘人物-P15.md').write_text(card,encoding='utf-8')
print('P15 metadata saved')
