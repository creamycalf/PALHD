from pathlib import Path
import sys,json,subprocess
from person_shared import save_unit
R=Path(__file__).resolve().parents[2];rd=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
for n,note in [(625,'蝎子第2–5帧原显示偏大且底沿偏低，按原身体范围等比修复；蝎尾细腿完整保留，不按人形处理。'),(491,'第6帧仅余旗幡残片，旧登记底沿偏低6.8，按原片段上移；不补人物，不把残片当完整站立。')]:
 subprocess.run([sys.executable,str(R/'plan/tools/named_reuse.py'),str(n),'P18登记复核：'+note+' 技术零提示，联系表自审通过；旧图字节、逻辑尺寸与锚点不变，未实走或用户确认。'],check=True)
q=rd(R/'plan/queue/C2-sprites.json');u=next(x for x in q if x['id']=='C2-mgo500');u.setdefault('history',[]).append({k:u.get(k) for k in ['status','notes','checks']});u.update(status='review',notes='P18撤回P17血迹缺失判断：原版6倍图深红连续长发区不能仅凭颜色判定为血；不补无依据血迹。现高清蛇尾断段与原版断段均保留；当前图像、映射未改，身份形态与血迹需原事件继续核对。');u.setdefault('checks',{})['visualReview']=u['notes'];u['outputs'].extend(['plan/inventory/立绘人物/mgo500-edit-target.png','plan/inventory/立绘人物/mgo500-original6x.png']);save_unit(u)
p=R/'plan/STATUS.md';s=p.read_text(encoding='utf-8');line='| C2 精灵队列 | 立绘人物P18：625四帧等比校准、491末帧上移，技术零提示且旧图不变；撤回500血迹判断，转review未生图未改映射；562/207分类及593比例仍待核；未实走或用户确认 | 2026-12-07 | Codex立绘人物窗口 |';p.write_text('\n'.join(line if x.startswith('| C2 精灵队列 |') else x for x in s.splitlines())+'\n',encoding='utf-8')
p=R/'plan/handoffs/仙剑98重制-立绘人物-汇总.md';s=p.read_text(encoding='utf-8').replace('已存档至第十七点','已存档至第十八点');s=s.replace('500血迹缺失转rework。接下来mgo500局部血迹返修、625/491异常复核及第18条剩余分类比例核对','P18撤回500血迹判断（仅凭深红发色不足），转review不改图；625四帧、491末帧只修登记，技术零提示。接下来核562/207类别、593比例及第六章后续复用组');p.write_text(s,encoding='utf-8')
card='''# 立绘人物存档 P18
- 2026-12-07；625第2–5帧等比校准与底沿修正；491第6帧旗幡残片上移6.8；技术均零提示，自审通过。
- 旧图字节、锚点和逻辑尺寸不变；前后映射/哈希见mgo625-registration-review.json、mgo491-registration-review.json。
- 目检plan/inventory/立绘人物/P18-review.jpg，蝎尾细腿和旗幡残片完整保留；未实走或用户确认。
- 纠正P17：mgo500深红区连续长发，不能仅凭颜色判血。撤回血迹返修，转review；未生图，未改运行映射。
- mgo500原版6倍图、高清裁图已落盘；蛇尾断段两版均有，不能凭截图擅自连接。
- 下一步562/207身份类别及593比例核对，然后按章节复用剩余组；500等身份事件依据，不加无依据血。
## 场景动态与人物落脚
- 不改事件、原数据或碰撞；本轮仅显示登记与离线目检。
## 宽屏与分辨率适配
- 无分辨率实测；不改渲染代码。
## 过场动画（后置）
- 无变化。
## 剧情场景音乐参考（音乐音效最后）
- 无变化。
- 本地提交见本卡对应P18提交；未推送。
''';(R/'plan/handoffs/仙剑98重制-立绘人物-P18.md').write_text(card,encoding='utf-8')
