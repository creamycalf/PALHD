from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/主角';sys.path.insert(0,str(R/'plan/tools'));from person_shared import save_unit
q=json.loads((R/'plan/queue/C2-sprites.json').read_text(encoding='utf-8-sig'));u=next(x for x in q if x['id']=='C2-mgo5');u.update(generatedDrafts=2,generationAttempts=2);u['checks'].update(registration='两份候选存档，未接入',technicalValidation='候选步态目检不合格；脚本结果针对旧映射，不能算新稿通过',userConfirmation='pending');u['preparation'].update(status='two-candidates-rejected',generated=True);u.setdefault('outputs',[]).extend(['plan/inventory/主角/mgo5-v1-draft1.json','plan/inventory/主角/mgo5-v2-generation.json']);save_unit(u)
for n,version,filename in [(242,'v2','mgo-0242-v2-draft2.png'),(5,'v2','mgo-0005-v2-draft2.png')]:
 im=Image.open(R/'resources/pal98-hd/actors/hero-2026-12-05'/filename).convert('RGBA');im.thumbnail((1450,1450));out=Image.new('RGBA',(im.width,im.height+40),(65,68,70,255));out.alpha_composite(im,(0,40));ImageDraw.Draw(out).text((8,5),'两稿到限，候选未接入；不是验收通过图',font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18),fill=(255,160,150));out.convert('RGB').save(E/f'mgo{n}-{version}-review.jpg')
summary=R/'plan/handoffs/仙剑98重制-主角-汇总.md';lines=summary.read_text(encoding='utf-8-sig').splitlines()
changes={'- 2026-12-06；':'- 2026-12-06；最新存档为第十三点。只做主角剧情，不推送。','- 李逍遥跳扑与坐起只产生':'- 李逍遥跳扑与坐起第二稿已实际产生，但仍带棕色模糊背景，两稿均未接入，转待人工；旧映射保留。','- 阿奴只备妥':'- 阿奴两稿已产生；第二稿羽毛边距改善，但相反迈步仍不清晰，两稿均未接入，转待人工。没有制作战斗人物、敌人或首领。','- 下一步：':'- 指定清单均已按顺序处理；林月如普通行走、李逍遥跳扑和阿奴行走等待人工处理，不再超过两稿重复生图；此前跳落组继续挂起。'}
for i,line in enumerate(lines):
 for prefix,new in changes.items():
  if line.startswith(prefix):lines[i]=new
summary.write_text('\n'.join(lines)+'\n',encoding='utf-8')
p=R/'plan/handoffs/仙剑98重制-主角-P13.md';p.write_text(p.read_text(encoding='utf-8')+'- 候选未接入，技术脚本针对旧映射并非候选；未完成实走，不称验收通过。两份成图、提示词与哈希均保留。\n',encoding='utf-8')
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-主角')
try:
 p=R/'plan/STATUS.md';lines=p.read_text(encoding='utf-8').splitlines();row=f'| C2 精灵队列 | {len(q)}组；主角P13：8组72帧已登记接入、未验收；mgo7/242/5两稿到限均未接入待人工，旧映射保留；193挂起；245第10帧facing提示保留；未实走 | 2026-12-06 | Codex主角窗口 |';p.write_text('\n'.join(row if x.startswith('| C2 精灵队列 |') else x for x in lines)+'\n',encoding='utf-8')
finally:lock.unlink()
print('Final review states saved; no candidate integrated')
