"""Check one group without writing renderer files; write owned checkpoint metadata."""
from pathlib import Path
import json,sys
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/主角';sys.path.insert(0,str(R/'pal-25d/tools'))
import check_sprites as c
n=int(sys.argv[1]);seq=sys.argv[2];version=sys.argv[3];note=sys.argv[4];status=sys.argv[5] if len(sys.argv)>5 else 'review'
c.OUT=E; r=c.check_chunk(n,c.load_assets(),c.load_orig());r['sheet']=f'plan/inventory/主角/mgo-{n}.jpg'
(E/f'mgo-{n}.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
import batch_sheet as b
b.DATA=E/'runtime';b.OUT=E
import shutil
(b.DATA/'sprites').mkdir(parents=True,exist_ok=True)
for ext in ['json','jpg']:shutil.copy2(E/f'mgo-{n}.{ext}',b.DATA/f'sprites/mgo-{n}.{ext}')
pages,_=b.sprite_pages([n]);pages[0].thumbnail((1600,1600));pages[0].save(E/f'mgo{n}-{version}-review.jpg')
if r['frames']>12:
 from PIL import Image,ImageDraw
 assets=c.load_assets();ids=sorted(int(k.split(':')[2]) for k in assets if k.startswith(f'mgo:{n}:'));cols=5 if len(ids)>16 else 4
 out=Image.new('RGBA',(cols*300,((len(ids)+cols-1)//cols)*300),(65,68,70));d=ImageDraw.Draw(out)
 for j,i in enumerate(ids):
  frame=c.hd_frame(assets[f'mgo:{n}:{i}']);frame.thumbnail((280,265));xx=j%cols*300;yy=j//cols*300;out.alpha_composite(frame,(xx+(300-frame.width)//2,yy+290-frame.height));d.text((xx+6,yy+5),f'mgo{n}:{i} HD normal 4x',fill='white')
 out.convert('RGB').save(E/f'mgo{n}-{version}-review.jpg')
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-主角')
try:
 qp=R/'plan/queue/C2-sprites.json';before=qp.read_bytes();q=json.loads(before.decode('utf-8-sig'));u=next(x for x in q if x['id']==f'C2-mgo{n}');assert u['category']=='hero'
 u.update(status=status,checks={'registration':'registered','technicalValidation':f"{r['frames']}帧，{len(r['flagged'])}帧提示；详见本窗口检查结果",'visualReview':note,'userConfirmation':'pending'},notes=f'主角P{seq}：'+note)
 if 'expressionRework' in u:
  gp=E/f'mgo{n}-{version}-generation.json';g=json.loads(gp.read_text(encoding='utf-8')) if gp.exists() else {}
  u['expressionRework'].update(status='edited-reviewed-user-pending',version=version,attempts=u['expressionRework'].get('attempts',0)+1,changedFrames=[int(x) for x in g.get('frames',{})])
 assert qp.read_bytes()==before;qp.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');assert json.loads(qp.read_text(encoding='utf-8'))==q
 sp=R/'plan/STATUS.md';lines=sp.read_text(encoding='utf-8').splitlines();lines=[f'| C2 精灵队列 | 主角P{seq}：mgo{n} {note}；193挂起；未按章验收 | 2026-12-06 | Codex主角窗口 |' if x.startswith('| C2 精灵队列 |') else x for x in lines];sp.write_text('\n'.join(lines)+'\n',encoding='utf-8')
finally:lock.unlink()
card=f'''# 主角存档点 P{seq}
- 2026-12-06；本组mgo{n}，仅主角剧情渲染；不推送。
- {note}
- 已登记/技术验证/目检/用户确认分开：状态{status}；原检查脚本{r['frames']}帧，{len(r['flagged'])}帧提示；用户未确认。
- 生成图、哈希、提示词、旧映射：plan/inventory/主角/mgo{n}-{version}-generation.json；否决稿原样保留。
- 审图：plan/inventory/主角/mgo{n}-{version}-review.jpg；脚本输出全部转本窗口目录。
## 场景动态与人物落脚
- 原引擎、事件、碰撞、锚点不改；实走仍待浏览器连接恢复，不称实走通过。
## 宽屏与分辨率适配
- 未做分辨率试玩，不称通过；pal-25d不写入。
## 过场动画（后置）
- 无变化。
## 剧情场景音乐参考（音乐音效最后）
- 无变化。
- 提交：见“仙剑98重制-主角-P{seq}”对应提交。
'''
(R/f'plan/handoffs/仙剑98重制-主角-P{seq}.md').write_text(card,encoding='utf-8');print(json.dumps({'n':n,'flags':[(x['frame'],x['flags']) for x in r['flagged']]}))
