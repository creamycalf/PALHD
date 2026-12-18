from pathlib import Path
import sys,json,hashlib
from person_shared import save_unit
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/立绘人物';rd=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
q=rd(R/'plan/queue/C2-sprites.json');u=next(x for x in q if x['id']=='C2-mgo609');u.setdefault('history',[]).append({k:u.get(k) for k in ['status','checks','outputs','notes']});note='第18条头身比重画：两稿取v2，全12帧；第二稿纠正背向第3–5帧转头，四向头部大小一致；保留老妇皱纹笑眼、金头带、灰发、蓝袍棕披肩与右手拐杖。技术零提示，带留白同比例目检通过；未实走或用户确认。';u.update(status='accepted-auto',notes=note,headProportionRework={'rule':18,'attempts':2,'version':'v2','status':'self-reviewed'},checks={'registration':'registered','technicalValidation':'12帧零提示','visualReview':note,'userConfirmation':'pending'});u.setdefault('outputs',[]).extend(['resources/pal98-hd/actors/named-2026-12-06/mgo609-rule18-v2.png','plan/inventory/立绘人物/mgo609-rule18-v2-generation.json','plan/inventory/立绘人物/P16-proportion-review.png','plan/inventory/立绘人物/mgo609-rule18-walk.gif']);save_unit(u)
p=E/'mgo609-rule18-v2-generation.json';d=rd(p);refs=['resources/pal98-hd/actors/named-2026-12-06/mgo609-rule18-v1.png'];d.update(sourceReferences=refs,referenceSHA256={x:hashlib.sha256((R/x).read_bytes()).hexdigest() for x in refs});wr(p,d)
p=R/'plan/STATUS.md';s=p.read_text(encoding='utf-8');line='| C2 精灵队列 | 立绘人物P16：第18条526/527/609共36帧重画自审通过；99/103两稿待人工未接入；583原版非普通人形保留；562类别、207 Boss例外及593比例仍待核；未实走或用户确认 | 2026-12-07 | Codex立绘人物窗口 |';p.write_text('\n'.join(line if x.startswith('| C2 精灵队列 |') else x for x in s.splitlines())+'\n',encoding='utf-8')
p=R/'plan/handoffs/仙剑98重制-立绘人物-汇总.md';s=p.read_text(encoding='utf-8').replace('已存档至第十五点','已存档至第十六点').replace('接下来继续第18条mgo562/609身份类别核对后修正及593比例复核','P16完成609全12帧重画两稿取v2，自审通过技术零提示。接下来核对562身份类别后修正及593比例复核');p.write_text(s,encoding='utf-8')
card='''# 立绘人物存档 P16
- 2026-12-07；第18条mgo609全12帧两稿取v2，纠正背向转头，技术零提示，自审通过，未用户确认。
- 保留老妇笑眼皱纹、金头带、灰发、棕披肩蓝袍及拐杖；锚点与逻辑尺寸不变；旧图及映射保留。
- 审图plan/inventory/立绘人物/P16-proportion-review.png；动图mgo609-rule18-walk.gif；生成记录mgo609-rule18-v2-generation.json。
- 本轮第18条共526/527/609三组36帧自审通过；99/103两稿到限未接入；583原版非普通人形保留。
- 后续562角冠黑金衣身份类别未核，先查原事件避免把Boss/非人改Q；207已有story=boss-non-chibi，须保留Boss例外；593整体比例尚待复核。
- 然后恢复旧复用队列625及第六章460/470/491/500/623/624；月如mgo7与f2不追加额度。
## 场景动态与人物落脚
- 未改事件、碰撞与原数据；仅渲染预览，未实走。
## 宽屏与分辨率适配
- 本轮无分辨率实测；渲染代码不改。
## 过场动画（后置）
- 无变化。
## 剧情场景音乐参考（音乐音效最后）
- 无变化。
- 本地提交见本卡对应P16提交；未推送。
''';(R/'plan/handoffs/仙剑98重制-立绘人物-P16.md').write_text(card,encoding='utf-8')
