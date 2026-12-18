from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];H=R/'resources/pal98-hd';E=R/'plan/inventory/立绘人物'
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
log=rd(E/'f2-v1-generation.json');p=H/'battle-party/yueru-2026-12-06/f2-v2-frame02.png';wr(E/'f2-v2-frame02-generation.json',{'image':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'prompt':'plan/inventory/立绘人物/f2-v2-frame02.prompt.txt','tool':'builtin image_gen','integrated':False,'visualReview':'侧仰倒地已纠正，但带棕色模糊背景，第二稿不合格'})
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-立绘人物')
try:
 for name,old in log['previousMapping'].items():
  p=H/name;m=rd(p);m['assets'].update(old);wr(p,m)
 qp=R/'plan/queue/C3-battle-sprites.json';before=qp.read_bytes();q=rd(qp);u=next(u for u in q if u['id']=='C3-f2');u.update(status='needs-human',attempts=2,notes='立绘人物P01：第一稿十帧技术零提示但第2帧误成俯卧；单帧第二稿纠正侧仰动作却带棕色模糊背景，两稿到限均未接入，旧F2映射保留。');u['outputs'].append('plan/inventory/立绘人物/f2-v2-frame02-generation.json');u['checks']={'registration':'候选存档，未接入；旧映射恢复','technicalValidation':'第一稿十帧技术零提示，不能替代动作与透明背景目检','visualReview':u['notes'],'userConfirmation':'pending'};assert qp.read_bytes()==before;wr(qp,q);assert rd(qp)==q
 p=R/'plan/STATUS.md';lines=p.read_text(encoding='utf-8').splitlines();row='| C3 战斗人物队列 | 立绘人物P01：月如f2首稿第2帧动作错误，单帧第二稿背景不合格，两稿到限未接入、待人工；旧F2/F0来源图及F2映射保留；其他reuse-ok不动 | 2026-12-06 | Codex立绘人物窗口 |';p.write_text('\n'.join(row if x.startswith('| C3 战斗人物队列 |') else x for x in lines)+'\n',encoding='utf-8')
finally:lock.unlink()
log.update(integrated=False,visualReview='第一稿第2帧不合格，第二稿带背景；两稿到限，恢复原映射');wr(E/'f2-v1-generation.json',log)
card='''# 立绘人物存档 P01
- 2026-12-06；按第15条，只本地不推送。
- 林月如f2第一稿十帧已生成、切帧并登记哈希；第2帧把原版侧仰倒地画成俯卧。
- 只重画第2帧的第二稿纠正了动作，但仍有棕色模糊背景，不合格；两稿到限转待人工。
- 已登记：仅候选存档，当前没有接入。旧F2十帧及F0来源图哈希不变，F2原映射已恢复。
- 技术验证：第一稿check_sprites十帧零提示，batch_sheet已看；零提示不能替代动作及背景目检。第二稿未通过目检，不报验收通过。
- 用户确认：未确认。两份原图、提示词、SHA256及原映射见plan/inventory/立绘人物/f2-v1-generation.json与f2-v2-frame02-generation.json。
- 下一步：C2返修212、207，随后251、402复用修复，再第5–9章60组reuse-fix。NPC圣经不做，reuse-ok及等用户组不碰。
## 场景动态与人物落脚
- 不改引擎、事件、碰撞。候选未接入，未做战斗实测。
## 宽屏与分辨率适配
- 未做分辨率实测，不称通过；pal-25d不修改。
## 过场动画（后置）
- 无变化。
## 剧情场景音乐参考（音乐音效最后）
- 无变化。
- 提交信息：仙剑98重制-立绘人物-P01。
'''
(R/'plan/handoffs/仙剑98重制-立绘人物-P01.md').write_text(card,encoding='utf-8');print('F2 old mappings restored; no frozen source changed')
