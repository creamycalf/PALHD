from pathlib import Path
import json,sys,shutil
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/立绘人物';seq,n,note=sys.argv[1],int(sys.argv[2]),sys.argv[3];sys.path.insert(0,str(R/'pal-25d/tools'));import batch_sheet as b
b.DATA=E/'runtime';(b.DATA/'sprites').mkdir(parents=True,exist_ok=True)
for ext in ['json','jpg']:shutil.copy2(E/f'mgo-{n}.{ext}',b.DATA/'sprites'/f'mgo-{n}.{ext}')
pages,_=b.sprite_pages([n]);pages[0].thumbnail((1600,1600));pages[0].save(E/f'P{seq}-review.jpg')
r=json.loads((E/f'mgo-{n}.json').read_text(encoding='utf-8-sig'));lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-立绘人物')
try:
 p=R/'plan/STATUS.md';lines=p.read_text(encoding='utf-8').splitlines();new=f'| C2 精灵队列 | 立绘人物P{seq}：mgo{n} {note}；尚未实走或用户验收，其余按队列继续 | 2026-12-06 | Codex立绘人物窗口 |';p.write_text('\n'.join(new if x.startswith('| C2 精灵队列 |') else x for x in lines)+'\n',encoding='utf-8')
finally:lock.unlink()
text=f'''# 立绘人物存档 P{seq}
- 2026-12-06；本组mgo{n}。{note}
- 已登记：见本组生成记录或复用复核记录；技术验证：{r['frames']}帧，{len(r['flagged'])}帧脚本提示；目检：见备注，原提示保留；用户确认：未确认。
- 审图：plan/inventory/立绘人物/P{seq}-review.jpg；原图、旧版本保留，只提交本窗口文件，不推送。
## 场景动态与人物落脚
- 不改原引擎、事件或碰撞；未做实走，不称验收通过。
## 宽屏与分辨率适配
- 未做分辨率实测；pal-25d文件不修改。
## 过场动画（后置）
- 无变化。
## 剧情场景音乐参考（音乐音效最后）
- 无变化。
- 提交：见仙剑98重制-立绘人物-P{seq}对应提交。
'''
(R/f'plan/handoffs/仙剑98重制-立绘人物-P{seq}.md').write_text(text,encoding='utf-8')
