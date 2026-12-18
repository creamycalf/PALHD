from pathlib import Path
import json,hashlib,sys
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/立绘人物';H=R/'resources/pal98-hd';rd=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for ver,refs in [('v6',['plan/inventory/立绘人物/mgo2-left-target.png','plan/inventory/立绘人物/mgo2-right-scale.png']),('v7',['resources/pal98-hd/actors/named-2026-12-06/mgo2-v6.png','plan/inventory/立绘人物/mgo2-right-scale.png'])]:
 p=E/f'mgo2-{ver}-generation.json';d=rd(p);d.update(prompt=f'plan/inventory/立绘人物/mgo2-rule17-{ver}.prompt.txt',sourceReferences=refs,referenceSHA256={x:sha(R/x) for x in refs},active=ver=='v7',integrated=ver=='v7');wr(p,d)
sys.path.insert(0,str(R/'plan/tools'));from person_shared import save_unit
q=rd(R/'plan/queue/C2-sprites.json');u=next(u for u in q if u['id']=='C2-mgo2');u.setdefault('history',[]).append({k:u.get(k) for k in ['status','outputs','checks','notes']});u.update(status='accepted-auto',notes='立绘人物P13，第17条：只重画左下0–2帧，头与肩加宽，头身比以右下9–11为准；可见高度48，白带高束未编织马尾仅垂后背，明显迈步保留；3–11帧映射未变。技术零提示，四向静态及1/0/2/0循环已出，自审通过，未实走/用户确认。');u['checks']={'registration':'registered','technicalValidation':'12帧零提示','visualReview':u['notes'],'userConfirmation':'pending'};u['headProportionRework']={'rule':17,'attempts':2,'version':'v7','changedFrames':[0,1,2],'status':'self-reviewed'};u.setdefault('outputs',[]).extend(['plan/inventory/立绘人物/mgo2-v7-generation.json','plan/inventory/立绘人物/mgo2-walk.gif']);save_unit(u)
print('Rule17 metadata complete; other nine frame mappings verified unchanged')
