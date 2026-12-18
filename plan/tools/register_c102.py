from pathlib import Path
import json,hashlib
from PIL import Image
R=Path(__file__).resolve().parents[2]; HD=R/'resources/pal98-hd'; B=HD/'characters/bible'; E=R/'plan/inventory/C1-02'
def rd(p): return json.loads(p.read_text(encoding='utf-8'))
def wr(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
log=rd(E/'generation-log.json'); q=rd(R/'plan/queue/C1-bible.json'); mf=rd(B/'manifest.json')
details={'秀兰':'短低马尾、蓝紫背心浅蓝长袖，与香兰单侧长辫区分。','酒剑仙':'青灰道袍、白交领、细翘须尖山羊胡、淡蓝束髻，成熟笑眼。','张四':'绿赭菱纹头带、黑长发、赭棕短衣白交领，成年船夫。','香兰':'右肩单长辫、浅蓝纹领与袖边、钴蓝衣裤，与秀兰不同人。','苗人首领':'按HD RGM59黑包头、胡须、黑衣和宽实身形；仅剧情Q设定，冻结战斗五帧不变。','王小虎':'额前单撮叶形发、其余剃头、赭衣白领蓝裤，幼童身份。'}
for v in log:
 p=R/v['image']; im=Image.open(p); im.load(); name=v['name']; u=next(x for x in q if x['target'].get('name')==name)
 refs=list(dict.fromkeys(u['sourceReferences']+['resources/pal98-hd/characters/bible/李逍遥-v1.png','plan/inventory/C1-02/identity-inputs.jpg']+[f'resources/pal98-catalog/mgo/{n:04d}.png' for n in u['target']['mgoCandidates']]))
 pp=p.with_suffix('.prompt.txt'); pp.write_text(v['prompt']+'\n',encoding='utf-8')
 v.update(sha256=sha(p),size=list(im.size),decode='pass',sourceSHA256={r:sha(R/r) for r in refs},tool='builtin image_gen',promptRecord=pp.relative_to(R).as_posix())
 # 不把候选MGO升级为确定身份，不把概念图检查冒充运行精灵检查。
 checks={'decode':'pass','size':list(im.size),'sha256':v['sha256'],'aiReview':details[name]+' 联系表正侧背齐备、同组等高落脚、身份及配色可辨，无明显缺肢穿模或脚影；以实际轮廓为准，不以图内头身数字代替。','sheet':'plan/inventory/C1-02/bibles-review.jpg','runtimeSpriteChecks':'not applicable: standalone design sheet','userConfirmation':'pending chapter review','identityMapping':'candidate MGO not event-verified','integration':'reference-only; active=false'}
 status='review' if name=='苗人首领' else 'accepted-auto'
 note=details[name]+' MGO映射需原事件核实后才制作全套；未改立绘或运行帧。'
 data={'id':u['id'],'name':name,'status':status,'active':False,'golden':False,'category':u['category'],'mgo':u['target']['mgo'],'mgoCandidates':u['target']['mgoCandidates'],'f':[],'rgm':u['target']['rgm'],'image':p.relative_to(HD).as_posix(),'sha256':v['sha256'],'size':v['size'],'views':['front','side','back'],'sourceReferences':refs,'sourceSHA256':v['sourceSHA256'],'identity':details[name],'checks':checks,'prompt':v['prompt'],'tool':'builtin image_gen','frozenAssetsModified':False}
 if name=='苗人首领': data['frozenBattle']={'abc':[87],'policy':'unchanged; no battle redesign','reason':'HD衣装与候选MGO21/207存在差异，确认映射前不制作全套'}
 dp=B/f'{name}.json'; assert not dp.exists(),dp; wr(dp,data)
 mf['candidates'].append({'id':u['id'],'image':data['image'],'active':False,'sha256':v['sha256'],'data':{'file':dp.relative_to(HD).as_posix()},'promptRecord':{'file':pp.relative_to(HD).as_posix()},'review':status,'golden':False})
 u.update(status=status,attempts=u.get('attempts',0)+1,outputs=[v['image'],dp.relative_to(R).as_posix(),pp.relative_to(R).as_posix(),'plan/inventory/C1-02/bibles-review.jpg'],checks=checks,notes=note)
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-C1-人物圣经-02 2026-12-04')
try: wr(B/'manifest.json',mf)
finally: lock.unlink()
wr(R/'plan/queue/C1-bible.json',q);wr(E/'generation-log.json',log)
wr(E/'validation.json',{'generatedImages':len(log),'decode':'pass','aiPass':5,'review':1,'sheet':'plan/inventory/C1-02/bibles-review.jpg','runtimeManifestChanged':False,'mappingVerified':False})
print('Registered five accepted-auto bibles and one review; runtime unchanged')
