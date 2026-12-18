from pathlib import Path
import json,hashlib
from PIL import Image
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd';E=R/'plan/inventory/C1-02'
def rd(p):return json.loads(p.read_text(encoding='utf-8'))
def wr(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
mf=rd(HD/'scenes/manifest.json');q=rd(R/'plan/queue/M1-maps.json')
logs=rd(E/'maps-generation-log.json');targets=rd(E/'map1-targets.json')
for v in logs:
 n=int(v['key'][-2:]);t=targets[n-1];p=R/v['image'];im=Image.open(p);im.load(); pp=p.with_suffix('.prompt.txt');pp.write_text(v['prompt']+'\n',encoding='utf-8');v.update(size=list(im.size),sha256=sha(p),status='rework',reason='用户2026-12-04第⑦项：暗沉、无花、树冠单一；v1取消，旧图保留')
 mf['segments'].append({**t,'id':t['id']+'-v1','image':p.relative_to(HD).as_posix(),'active':False,'generatedSize':v['size'],'pixelsPerLogicalPixel':[im.width/t['width'],im.height/t['height']],'sha256':v['sha256'],'sourceMapChunkSHA256':rd(R/'pal-25d/data/map1-depth.json')['sourceMapChunkSHA256'],'promptRecord':{'file':pp.relative_to(HD).as_posix()},'review':'rework-user-vegetation-v2','tool':'builtin image_gen'})
parent=next(x for x in q if x['id']=='M1-character15-pre-1-nw-rework');parent['children']=[t['id'] for t in targets];parent['notes']='原版树林误画成湖；拆九块，旧运行映射保留。用户2026-12-04要求新第⑦项返修，r02–r06 v1均rework；r01尚未生成。以三层文字约束及十里坡植被金样重做，不照搬原配色，不喂预览图。';parent['outputs']=[v['image'] for v in logs]
for i,t in enumerate(targets):
 v=next((v for v in logs if v['key']==f'map1-r{i+1:02d}'),None)
 q.append({'id':t['id'],'order':40+(i+1)/100,'type':'map-region','target':{k:t[k] for k in ['map','x','y','width','height','worldOriginInFull','overlap','feather']},'chapter':1,'refs':['resources/pal98-reference/map-1-composite-full.png','resources/pal98-hd/scenes/character13-shilipo-se-v4.png'],'spec':'plan/美术规格-2.5D兼容.md','status':'rework' if v else 'todo','attempts':1 if v else 0,'outputs':[v['image']] if v else [],'checks':{'vegetationReview':'fail: user correction' if v else 'pending'},'notes':'按2026-12-04三层植被新规格；仅布局沿原版，地面花草及多层树冠按金样；未启用，整组接缝后切换。','tone':'bright','toneVerified':False,'parent':parent['id']})
s=rd(E/'map20-segment.json');mf['segments'].append(s);u=next(u for u in q if u['id']=='M1-map20-r01');u.update(status='review',attempts=1,outputs=['resources/pal98-hd/'+s['image'],'plan/inventory/C1-02/map20-registration.jpg'],checks=rd(E/'map20-checks.json'),notes='床榻独立候选未启用；密度通过，原配准工具小于采样格导致tiles=0/unknown，不能宣称配准通过。室内无植被，需实际场景检查。')
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-C1-人物圣经-02 2026-12-04')
try:wr(HD/'scenes/manifest.json',mf)
finally:lock.unlink()
wr(R/'plan/queue/M1-maps.json',q);wr(E/'maps-generation-log.json',logs)
print('Registered inactive map candidates and nine child units; v1 vegetation rejected')
