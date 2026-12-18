from pathlib import Path
import json,hashlib,shutil
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/人物B/P09'
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
reasons={16:'两轮仍有同腿迈步与背向腿脚不匹配',30:'两轮仍有杖侧/朝向及重复迈步问题',33:'两轮仍有同腿迈步，胸前色块提示未消除',59:'两轮仍有重复迈步及原版身侧轮廓缺失',99:'两轮右上迈步交替仍不可靠',103:'两轮背向迈步仍重复，朝向/色块提示未消除',113:'四向均双脚站稳；帧1迈步提示为脚本误报：原组站姿，不要求迈步；头帽衣色一致',117:'第二轮工具位置按原版纠正，四向双脚站稳；check_candidate四帧零提示',120:'只改帧7候选登记，foot恢复；帧2细物件为原版脚边阴影/鞋缘，手杖完整，帧3衣摆鞋宽差异，帧5抬脚轮廓差异；保留旧图',130:'候选登记两轮，落脚恢复但帧5/8仍jitter及腿脚缺块，未通过',147:'两轮托盘壶杯保留，但两个迈步仍同腿，不通过',443:'用户认可v1外形比例和完整手杖；新两轮局部修步态仍重复，失败稿不替代v1；v1已切12单帧按原版锚点装组，步态待人工'}
accepted={113,117,120};rows=[]
for n,reason in reasons.items():
 reports=[]
 for p in (R/'pal-25d/data/candidate-check').glob(f'mgo{n}-*.json'):
  if not (p.stem.endswith(('v3','v4','registration-candidate','registration-v2-candidate')) or (n==443 and p.stem=='mgo443-v1')):continue
  o=rd(p);dst=E/(p.stem+'-check.json');shutil.copy2(p,dst)
  jpg=p.with_suffix('.jpg')
  if jpg.exists():shutil.copy2(jpg,E/(p.stem+'-check.jpg'))
  notes={fr:{'flags':v['flags'],'decision':('accepted visual difference: '+reason) if n in accepted else ('unresolved: '+reason)} for fr,v in o['results'].items() if v['flags']}
  reports.append({'report':dst.relative_to(R).as_posix(),'flagged':o['flagged'],'frameDecisions':notes})
 files=[p for p in E.glob(f'mgo{n}-*.png')]+list(E.glob(f'mgo{n}-*.prompt.txt'))
 row={'mgo':n,'status':'accepted-auto' if n in accepted else 'needs-human','candidateOnly':True,'runtimeIntegration':False,'reason':reason,'reports':reports,'sourceSHA256':{p.relative_to(R).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files},'tool':'builtin image_gen' if n not in [120,130] else 'registration only','newDrafts':1 if n==113 else 0 if n in [120,130] else 2}
 wr(E/f'mgo{n}-review.json',row);rows.append(row)
lock=R/'plan/locks/queue.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-人物B P09')
try:
 p=R/'plan/queue/C2-sprites.json';q=rd(p)
 for row in rows:
  n=row['mgo'];u=next(u for u in q if u['target']['mgo']==n);assert u['category']=='npc-plain';u.setdefault('history',[]).append({k:u.get(k) for k in ['status','checks','notes','outputs']});u['status']=row['status'];u['notes']='P09 A版候选自审（未接入）：'+row['reason'];u.setdefault('checks',{})['P09CandidateReview']={'report':f'plan/inventory/人物B/P09/mgo{n}-review.json','runtimeIntegration':False,'userConfirmation':'443外形比例与v1手杖通过，步态未通过' if n==443 else 'pending'};u.setdefault('outputs',[]).append(f'plan/inventory/人物B/P09/mgo{n}-review.json')
 wr(p,q)
finally:lock.unlink()
p=R/'plan/exceptions.md';body=p.read_text(encoding='utf-8')
for row in rows:
 if row['status']=='needs-human':
  line=f"| C2-mgo{row['mgo']} | 人物B P09：{row['reason']}；候选未接入 | plan/inventory/人物B/P09/mgo{row['mgo']}-review.json |"
  if line not in body:body+='\n'+line+'\n'
p.write_text(body,encoding='utf-8')
heroes=rd(R/'pal-25d/data/hero-assets-2026-12-07.json')['mgo_story'];heroids=set()
for v in heroes.values():
 if isinstance(v,list):heroids.update(x for x in v if isinstance(x,int))
nextunits=[u['target']['mgo'] for u in sorted(q,key=lambda u:u.get('order',0)) if u.get('category')=='npc-plain' and u['status'] in ['needs-human','reuse-fix','review'] and u['target']['mgo'] not in reasons and u['target']['mgo'] not in heroids]
wr(E/'batch-summary.json',{'processed':list(reasons),'acceptedAuto':sorted(accepted),'needsHuman':[n for n in reasons if n not in accepted],'next':nextunits,'noGitCommit':True,'noActiveMappingWrites':True,'heroSkipBefore147':[2,3,5,7]});print('NEXT',nextunits[:10])
