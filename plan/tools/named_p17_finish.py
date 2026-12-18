from pathlib import Path
import sys,json,subprocess
from person_shared import save_unit
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/立绘人物';rd=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
notes={460:'登记修复：飞行蝙蝠两帧原登记含离体地影高度，导致放大下移；按原版身体范围等比缩放并恢复空中落点，保留飞行高度。',470:'登记修复：蓝色团状非人组第2/6/10/14帧显示偏大并下移，等比修复身体范围及底沿，不按人形改图。',623:'登记修复：御云持戟人物四帧旧登记含离体地影，等比缩放并上移至原版人物加云的身体底沿，不把云拉到地面。',624:'登记修复：御云绿衣人物八帧恢复离地位置；第2/4帧另等比修复高度，保留原云与动作。'}
for n,note in notes.items():
 subprocess.run([sys.executable,str(R/'plan/tools/named_reuse.py'),str(n),note+' 图像字节、锚点、逻辑尺寸不变；复查零提示，前后联系表目检通过；未实走或用户确认。'],check=True)
q=rd(R/'plan/queue/C2-sprites.json');u=next(x for x in q if x['id']=='C2-mgo500');u.setdefault('history',[]).append({k:u.get(k) for k in ['status','notes','checks']});u.update(status='rework',notes='P17原图对照发现：原版上身血迹明显，现高清图省略，不能只按foot提示复用；需按第7条局部恢复血迹并核对剧情。当前图片与映射未改。');u.setdefault('checks',{})['visualReview']=u['notes'];save_unit(u)
p=R/'plan/STATUS.md';s=p.read_text(encoding='utf-8');line='| C2 精灵队列 | 立绘人物P17：复用460/470/623/624共18帧只修登记，技术零提示且旧图字节不变；500原版血迹缺失转rework；625/491异常及562/207分类、593比例仍待核；未实走或用户确认 | 2026-12-07 | Codex立绘人物窗口 |';p.write_text('\n'.join(line if x.startswith('| C2 精灵队列 |') else x for x in s.splitlines())+'\n',encoding='utf-8')
p=R/'plan/handoffs/仙剑98重制-立绘人物-汇总.md';s=p.read_text(encoding='utf-8').replace('已存档至第十六点','已存档至第十七点');s=s.replace('再续旧复用队列mgo625及第六章460、470、491、500、623、624','P17已修复460/470/623/624共18帧登记，技术零提示；500血迹缺失转rework。接下来mgo500局部血迹返修、625/491异常复核及第18条剩余分类比例核对');p.write_text(s,encoding='utf-8')
card='''# 立绘人物存档 P17
- 2026-12-07；460/470/623/624四组共18帧仅修登记，自审通过，未用户确认。
- 460两帧、623四帧恢复飞行/御云身体范围和离地高度；624八帧上移其中2/4等比校高；470只修2/6/10/14。
- 旧图字节、原锚点、逻辑尺寸不变；四组重新检查均零提示；逐组前后映射与哈希见mgo<N>-registration-review.json。
- 前后目检：plan/inventory/立绘人物/P17-batch-before.jpg、P17-batch-after.jpg。
- mgo500原版上身血迹明显，高清省略，转rework，不以脚本只有foot而直接复用；本轮未改图或映射。
- 625蝎尾细腿、491旗幡末帧底沿还需细核；593技术零提示但比例仍待审；562类别及207 Boss例外未完成核实，不称完成。
- 下一步先500按原血迹局部返修（最多两稿），再625/491与第18条剩余项；月如7/f2与99/103不再加稿。
## 场景动态与人物落脚
- 空中单位底沿对原身体/云，不对地影；未实走，不称验收。
## 宽屏与分辨率适配
- 未做分辨率实测；渲染代码不改。
## 过场动画（后置）
- 无变化。
## 剧情场景音乐参考（音乐音效最后）
- 无变化。
- 本地提交见本卡对应P17提交；未推送。
''';(R/'plan/handoffs/仙剑98重制-立绘人物-P17.md').write_text(card,encoding='utf-8')
