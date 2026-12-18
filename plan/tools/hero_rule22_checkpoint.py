from pathlib import Path
import json,hashlib
R=Path.cwd();E=R/'plan/inventory/主角/rule22-23';D=R/'resources/pal98-hd/actors/hero-A-2026-12-07';ledger=json.loads((E/'progress.json').read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();base=json.loads((E/'protected-start.json').read_text(encoding='utf-8'));bad=[p for p,h in base.items() if sha(R/p)!=h];assert not bad,bad
images=[]
for n,u in ledger.items():
 for ver in u['drafts']:
  p=D/f'mgo{n}-{ver}.png';lg=json.loads((E/f'mgo{n}-{ver}-generation.json').read_text(encoding='utf-8'));assert sha(p)==lg['sha256'];ch=json.loads((R/lg['check']).read_text(encoding='utf-8'));images.append({'image':str(p.relative_to(R)),'sha256':sha(p),'flaggedFrames':{fr:v['notes'] for fr,v in ch['results'].items() if v.get('flags')},'status':'needs-human, not enabled'})
audit={'processedUnits':[7,194,229],'generatedSheets':len(images),'networkFailuresWithoutImage':2,'manifestFilesUnchanged':len(base),'oldAssets':'not overwritten','queue':'not modified; local progress ledger only','git':'not staged or committed','nextPriority':[240,438,516,385,417,434,459,533],'deferredPhases':['remaining rule23 story groups','pending identities','battle and portrait status registration'],'images':images};(E/'P14-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
lines=['# 第22/23条本轮候选检查汇总','- 2026-12-07；3组、6张返回图片；2次连接错误未返回图片，原要求重试，不算额外视觉稿。','- 所有候选均运行原check_candidate.py（OUT重定向到本窗口目录；未改pal-25d工具）。每条提示见下表，均未放行。','|组／稿|提示帧及原因|检查图|','|---|---|---|']
for n,u in ledger.items():
 for ver in u['drafts']:
  p=E/'checks'/f'mgo{n}-{ver}.json';d=json.loads(p.read_text(encoding='utf-8'));notes='<br>'.join(f"{fr}："+'；'.join(v['notes']) for fr,v in d['results'].items() if v.get('flags'));lines.append(f'|{n}/{ver}|{notes}|[检查图](checks/mgo{n}-{ver}.jpg)|')
lines+=['','- 三组第二稿仍不合格，均needs-human，已写plan/exceptions.md。所有原图、认可A稿与在用映射保持；自动检查无提示部分也不称用户验收。','- mgo7步幅改善但腿位/模型连带变化未过；194鞭弧、侧向与原版不符；229剑/腿位及同框人物轮廓未过。']
(E/'P14-check-summary.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
card='''# 主角存档点 P14
- 2026-12-07；当前窗口上下文偏高，按执行计划收尾；未提交git，不推送。
- 用户已认可四基础A版外形，灵儿/月如不再是外形待选；行走同帧一致性仍单列，未实走，不称已验收。
- 本轮处理mgo7行走、194甩鞭、229剧情动作：每组返回两稿，共6张，技术/目检仍不合格，needs-human；已写plan/exceptions.md，不再超限重画。
- mgo7第二稿1/2/7/8/10共5帧提示，1/7/8可能迈错脚；步幅加大但没有按原版腿位可靠修正，站姿/上半身也有模型连带变化，未覆盖认可稿。
- 194两稿均3帧提示，鞭弧/位置不符；229两稿均5帧提示，剑/腿位/三人同框轮廓未过；禁止当作通过。
- 每组生图后立即落盘与SHA256；提示词、生成记录、检查JSON/JPG见plan/inventory/主角/rule22-23/及resources/pal98-hd/actors/hero-A-2026-12-07/。
- 检查图汇总：plan/inventory/主角/rule22-23/P14-check-summary.md；含6张JPG与所有逐帧提示，未用误报理由放行。
- 2次连接错误未返回图，均相同要求重试后返回，不是429，没有改用付费渠道。
- 审计P14-audit.json：旧图未覆盖，所有启用manifest文件哈希与开工一致，队列未改；候选状态只写本窗口progress.json。
- 下一组240，再438、516、385、417、434、459、533（第22条十组中194/229已到限）；然后第23条其他剧情组→待核身份→战斗/立绘表情状态登记。不要因前三组异常再重画它们。
- 第23条总表65剧情组，记录rule23-story-status.json；511/568名列李逍遥但注释女娲蛇身，画前核原事件。冻结F0不动，禁用旧披发图作参考。
- 未到后续阶段，不称身份核对或战斗/表情状态登记已完成；本轮没有运行时启用。
## 场景动态与人物落脚
- 原引擎、事件、碰撞不改；离线原版对照，未实走。
## 宽屏与分辨率适配
- 未做多分辨率实测，pal-25d文件未改。
## 过场动画（后置）
- 无变化。
## 剧情场景音乐参考（音乐音效最后）
- 无变化。
'''
(R/'plan/handoffs/仙剑98重制-主角-P14.md').write_text(card,encoding='utf-8')
lock=R/'plan/locks/manifest.lock'
with lock.open('x') as f:f.write('hero P14 STATUS only')
try:
 p=R/'plan/STATUS.md';ls=p.read_text(encoding='utf-8').splitlines();new='| C2 精灵队列 | 主角P14：四基础A外形用户已认可；mgo7/194/229各两稿仍不合格，检查图与异常已登记，未启用；下一240→其余第22条组→第23条剧情/待核/战斗表情登记；未实走验收，不提交git | 2026-12-07 | Codex主角窗口 |';p.write_text('\n'.join(new if x.startswith('| C2 精灵队列 |') else x for x in ls)+'\n',encoding='utf-8')
finally:lock.unlink()
print('P14 saved; 6 image hashes verified; all active manifest hashes unchanged')
