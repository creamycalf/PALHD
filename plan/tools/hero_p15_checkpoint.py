from pathlib import Path
import json,hashlib
from PIL import Image
R=Path.cwd(); E=R/'plan/inventory/主角/rule22-23'; D=R/'resources/pal98-hd/actors/hero-A-2026-12-07'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
refs=['resources/pal98-hd/actors/hero-samples-2026-12-07/林月如-mgo7-A原版比例.png','resources/pal98-hd/characters/bible/林月如-portrait-golden-v1.png']
review={240:'首稿新增剑光且剑位与原版不符；第二稿仍有背景杂色、站姿腿位、剑尖和发束轮廓偏差，12帧提示未消除；不放行。',438:'首稿偏写实且头偏小；第二稿比例改善，但背向发束落在背中央，颈侧发束位置仍须复核。帧1原版背部白紫衣物区域变成手臂，提示保留；帧2原版站姿并非步行动画，腿脚提示不能直接称迈错脚，但裙摆及脚位轮廓未可靠对齐，未放行。'}
ledger=json.loads((E/'progress.json').read_text(encoding='utf-8')); lines=['# P15 候选检查汇总','- 2026-12-08；240、438各两稿；未启用、未实走、未用户确认。','|组/稿|逐帧提示与处置|检查图|','|---|---|---|']; imgs=[]
for n in [240,438]:
 for ver in ['v1','v2']:
  p=D/f'mgo{n}-{ver}.png'; im=Image.open(p); im.load(); prompt=D/f'mgo{n}-{ver}.prompt.txt'; jp=E/f'mgo{n}-{ver}-generation.json'; d=json.loads(jp.read_text(encoding='utf-8')); rr=refs+[f'plan/inventory/主角/rule22-23/mgo{n}-original.png']; ck=json.loads((E/'checks'/f'mgo{n}-{ver}.json').read_text(encoding='utf-8'))
  d.update(status='needs-human; two drafts exhausted; not enabled',visualReview=review[n],userConfirmation='pending',prompt=str(prompt.relative_to(R)),promptSHA256=sha(prompt),sourceReferences=rr,sourceSHA256={x:sha(R/x) for x in rr},dimensions=im.size,mode=im.mode)
  assert d['sha256']==sha(p)
  jp.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); imgs.append({'path':str(p.relative_to(R)),'sha256':sha(p),'flagged':ck['flagged']})
  notes='<br>'.join(f"{fr}："+'；'.join(v['notes'])+' → 未消除，保留待人工复核，不按误报放行。' for fr,v in ck['results'].items() if v.get('flags'))
  lines.append(f'|{n}/{ver}|{notes}|[检查图](checks/mgo{n}-{ver}.jpg)|')
 ledger[str(n)]={'drafts':['v1','v2'],'status':'needs-human','enabled':False,'notes':review[n]}
 lines.append(f'\n- mgo{n}目检：{review[n]}')
(E/'progress.json').write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); (E/'P15-check-summary.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
base=json.loads((E/'protected-start.json').read_text(encoding='utf-8')); changed=[p for p,h in base.items() if sha(R/p)!=h]; assert not changed,changed
(E/'P15-audit.json').write_text(json.dumps({'date':'2026-12-08','processed':[240,438],'generated':imgs,'activeManifestHashesUnchanged':True,'manifestFiles':len(base),'skippedExhausted':[7,194,229],'next':[516,385,417,434,459,533],'queue':'unchanged; local ledger only','git':'not staged or committed','rule23Remaining':'not completed'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
ex=R/'plan/exceptions.md'
with ex.open('a',encoding='utf-8') as f:
 for n in [240,438]: f.write(f'\n- 2026-12-08 主角P15 mgo{n}：两稿到限 needs-human；{review[n]} 证据：plan/inventory/主角/rule22-23/P15-check-summary.md。未启用。\n')
p=R/'plan/STATUS.md'; ls=p.read_text(encoding='utf-8').splitlines(); p.write_text('\n'.join('| C2 精灵队列 | 主角P15：240/438各两稿到限needs-human，检查/提示/哈希已登记；7/194/229跳过；下一516→385→417→434→459→533→第23条其余剧情/待核/战斗表情登记；映射未变，未实走验收，不提交git | 2026-12-08 | Codex主角窗口 |' if x.startswith('| C2 精灵队列 |') else x for x in ls)+'\n',encoding='utf-8')
card='''# 主角存档点 P15
- 2026-12-08；上下文偏高，按执行计划收尾；未暂存、未提交git、不推送。
- 已读执行计划、人物规则20–23和P14；7/194/229两稿到限跳过，未重画。
- 本轮240/438各两稿，共4张；均needs-human，不启用，不覆盖旧图。
- 240首稿9/12帧提示，第二稿12/12；剑位、腿位、发束及背景杂色未过。
- 438首稿4/4提示且偏写实；第二稿2/4提示、比例改善，衣物/脚位和背向颈侧发束仍待复核。
- 提示逐条处置与检查JPG：plan/inventory/主角/rule22-23/P15-check-summary.md。
- 提示词/图片哈希/原参考哈希已写generation.json；审计P15-audit.json确认启用manifest与P14基线一致。
- 状态写本窗口progress.json及exceptions；未改共享队列，未称accepted-auto或验收。
- 下一516（38帧，原版4x10末行2帧）→385→417→434→459→533；再第23条其余剧情→待核身份→战斗/立绘表情登记。
- 438/516仍保留原事件身份核对待办，不以本轮候选生成宣称已核清；511/568身份冲突仍待核。
- 检查用桌面应用内置Python：py -3.11无已安装解释器；pal-25d工具未修改。
## 场景动态与人物落脚
- 原事件/碰撞/引擎未改；仅离线对照，未实走。
## 宽屏与分辨率适配
- 本窗口无变化，未多分辨率实测。
## 过场动画（后置）
- 本窗口无变化。
## 剧情场景音乐参考（音乐音效最后）
- 本窗口无变化。
'''
(R/'plan/handoffs/仙剑98重制-主角-P15.md').write_text(card,encoding='utf-8');print('P15 saved; 4 candidates verified; active manifests unchanged')
