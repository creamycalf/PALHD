from pathlib import Path
import sys,json,hashlib
from person_shared import save_unit
R=Path(__file__).resolve().parents[2];H=R/'resources/pal98-hd';E=R/'plan/inventory/立绘人物';rd=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for n in [99,526]:
 reports=[]
 for v in ['v1','v2']:
  p=H/f'actors/named-2026-12-06/mgo{n}-rule19-{v}.png';r=rd(E/f'P19-mgo{n}-{v}.json');reasons={}
  for fr,row in r['results'].items():
   if not row['flags']:continue
   reasons[fr]={'flags':row['flags'],'toolNotes':row['notes'],'review':'未豁免：原同帧动作需再核，保留提示，候选不接入。' if n==99 else '白/绿/红/金色类保留，但原版红背片、裙摆和袖宽的面积/位置差异未消除；朝向/迈步提示不豁免，候选不接入。'}
  refs=['resources/pal98-hd/actors/hero-samples-2026-12-07/李逍遥-mgo2-A原版比例.png',f'plan/inventory/立绘人物/mgo{n}-rule19-original.png'];reports.append({'version':v,'image':p.relative_to(R).as_posix(),'sha256':sha(p),'prompt':f'plan/inventory/立绘人物/mgo{n}-rule19-{v}.prompt.txt','sourceReferences':refs,'referenceSHA256':{x:sha(R/x) for x in refs},'tool':'builtin image_gen','integrated':False,'technicalCheck':r,'perFlaggedFrameReview':reasons})
 wr(E/f'mgo{n}-rule19-generation.json',reports)
 q=rd(R/'plan/queue/C2-sprites.json');u=next(x for x in q if x['id']==f'C2-mgo{n}');u.setdefault('history',[]).append({k:u.get(k) for k in ['status','checks','outputs','notes']});u.update(status='needs-human',notes='第19条A版比例重画：两稿已用完，v2比例改善；99同腿步态仍有问题，526袖袍/裙摆色块及动作提示未消除。候选不接入，保留旧图与映射，停等用户。',aProportionRework={'rule':19,'attempts':2,'integrated':False,'userConfirmation':'pending'});u.setdefault('outputs',[]).extend([x['image'] for x in reports]+[f'plan/inventory/立绘人物/mgo{n}-rule19-generation.json','plan/inventory/立绘人物/P19-A-comparison.png']);u['checks']={'registration':'candidate files recorded only; runtime unchanged','technicalValidation':f"check_candidate v1/v2 flagged={reports[0]['technicalCheck']['flagged']}/{reports[1]['technicalCheck']['flagged']}",'visualReview':u['notes'],'userConfirmation':'pending'};save_unit(u)
q=rd(R/'plan/queue/C2-sprites.json');u=next(x for x in q if x['id']=='C2-mgo593');u.setdefault('checks',{})['aProportionReview']='P19以A版李逍遥对照：当前头宽、肩宽及身体比例无明显细长/过大头；盾剑占总包围盒，不按武器顶端统一身高。暂保留登记；未实走或用户确认。';u['checks']['aProportionSheet']='plan/inventory/立绘人物/P19-A-comparison.png';save_unit(u)
main=rd(H/'manifest.json');wr(E/'P19-runtime-mapping-hashes.json',{p:sha(H/p) for p in ['manifest.json']+main.get('packs',[])})
p=R/'plan/STATUS.md';s=p.read_text(encoding='utf-8');lines=[]
for line in s.splitlines():
 if line.startswith('| C2 精灵队列 |'):line=line.replace(' | 2026-12-07 |','；立绘P19：99/526各两稿待用户看，均未接入，593以A版复核保留登记；主角名单不画不改 | 2026-12-07 |')
 lines.append(line)
p.write_text('\n'.join(lines)+'\n',encoding='utf-8')
p=R/'plan/handoffs/仙剑98重制-立绘人物-汇总.md';s=p.read_text(encoding='utf-8').replace('已存档至第十八点','已存档至第十九点');s+='\n- P19按第19/20/21条：99/526各两稿候选检查完成，needs-human不接入；593改用A版复核，本轮未动登记。516及主角名单不画不改，月如7转主角窗口；用户要求本卡后停等审图。\n';p.write_text(s,encoding='utf-8')
card='''# 立绘人物存档 P19
- 2026-12-07；按第19/20/21条，只做99/526候选与593 A版比例复核；本卡后按用户要求停等审图。
- 99旧图偏写实、P15两稿偏大头/动作错误；A版两稿比例改善但同腿迈步仍错，needs-human，未接入。
- 526 P15头大；A版v1偏细长，v2有所改善；检查仍有袖袍/裙摆/红背片色块与朝向动作提示，needs-human，未接入。
- 第20条四张候选均跑check_candidate：99 v1/v2各5帧提示；526 v1/v2各11帧提示；逐帧解释及保留问题见mgo<N>-rule19-generation.json。
- 检查图：plan/inventory/立绘人物/P19-mgo99-v1.jpg、P19-mgo99-v2.jpg、P19-mgo526-v1.jpg、P19-mgo526-v2.jpg。
- 对照表：plan/inventory/立绘人物/P19-A-comparison.png（原版/现在/v1/v2/A同高归一化）；不是实际屏幕人物高度测量。
- 593与A版对比头肩比例无明显不搭，暂保留原登记；盾剑影响全图包围盒，不以武器顶端算身体身高；未实走/用户确认。
- 旧99两稿、P15的526及所有旧图保留；manifest不写入，映射哈希P19-runtime-mapping-hashes.json。
- 516及第21条全部主角组不画、不改登记；第16条月如行走转主角窗口。本轮516只读复核未生图。
- 562/207及后续复用照原计划，待用户审图后恢复；本轮不扩展处理。
## 场景动态与人物落脚
- 无事件/碰撞/原数据改动；只读对照与候选生成，未实走。
## 宽屏与分辨率适配
- 无分辨率实测；渲染代码不改。
## 过场动画（后置）
- 无变化。
## 剧情场景音乐参考（音乐音效最后）
- 无变化。
- 本地提交见本卡对应P19提交；不推送。
''';(R/'plan/handoffs/仙剑98重制-立绘人物-P19.md').write_text(card,encoding='utf-8')
print('P19 saved; no manifest writes')
