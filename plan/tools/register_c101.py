"""Save and register C1-01 reference candidates; no runtime manifest edits."""
from pathlib import Path
import json,hashlib,shutil
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd';E=R/'plan/inventory/C1-01';B=HD/'characters/bible'
def rd(p):return json.loads(p.read_text(encoding='utf-8'))
def wr(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
log=rd(E/'generation-log.json')
for v in log:
 p=B/f"{v['name']}.png"
 if not p.exists():shutil.copy2(v['source'],p)
 pp=p.with_suffix('.prompt.txt');pp.write_text(v['prompt']+'\n',encoding='utf-8')
 im=Image.open(p);im.load();v.update(image=p.relative_to(HD).as_posix(),sha256=sha(p),size=list(im.size),decode='pass',promptRecord={'file':pp.relative_to(HD).as_posix()})
 if 'rgm' in v['key']:
  a=im.convert('RGBA').getchannel('A');v.update(alphaExtrema=list(a.getextrema()),transparentPixels=a.histogram()[0])
wr(E/'generation-log.json',log)
by={v['key']:v for v in log}
groups={'林月如':['c1_yueru_story_fix','c1_yueru_battle_fix','c1_yueru_boss82_fix','c1_yueru_boss85','c1_yueru_costume'], '阿奴':['c1_anu_story_fix','c1_anu_battle']}
notes={'林月如':'唯一立绘金样派生；剧情/我方Q、两Boss非Q、MGO245换装候选；全套帧未动。战斗发束运动/敌方动作角度与比例需用户审定，不代表运行验收。', '阿奴':'按HD RGM27修正金耳环、红白+绿分层项链、蓝灰眼睛；战斗三姿势统一裙装。仅圣经，不改立绘/运行帧。'}
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
mf=rd(B/'manifest.json')
for name,keys in groups.items():
 chosen=[by[k] for k in keys];old=rd(B/f'{name}.json');archive=B/f'{name}-before-C1-01.json'
 if not archive.exists():shutil.copy2(B/f'{name}.json',archive)
 variants=[{k:v[k] for k in ['image','sha256','size','promptRecord']}|{'id':v['name'],'status':'review','active':False} for v in chosen]
 sheet=Image.new('RGB',(1560,390*((len(keys)+2)//3)),(45,48,48));d=ImageDraw.Draw(sheet)
 for i,v in enumerate(chosen):
  im=Image.open(HD/v['image']).convert('RGBA');im.thumbnail((510,350));x=i%3*520;y=i//3*390;d.text((x+5,y+5),v['name'],font=font,fill='white');sheet.paste(im,(x+(520-im.width)//2,y+30),im)
 sp=E/('yueru-models-review.jpg' if name=='林月如' else 'anu-models-review.jpg');sheet.save(sp,quality=90)
 refs=old.get('sourceReferences',[])
 refs=list(dict.fromkeys(refs+(['resources/pal98-hd/characters/bible/林月如-portrait-golden-v1.png','plan/inventory/C1-01/yueru-boss-costume-inputs.jpg'] if name=='林月如' else ['resources/pal98-hd/portraits/rgm-0027-v1.png'])))
 old.update(status='review',golden=False,active=False,image=chosen[0]['image'],variants=variants,sourceReferences=refs,sourceSHA256={r:sha(R/r) for r in refs if (R/r).exists()},previousVersion=archive.relative_to(HD).as_posix(),checks={'decode':'pass','aiReview':notes[name],'sheet':sp.relative_to(R).as_posix(),'userConfirmation':'pending','runtimeIntegration':'none'})
 wr(B/f'{name}.json',old)
 entry=next(x for x in mf['candidates'] if x['id']==old['id']);entry.update(image=chosen[0]['image'],review='review',variants=variants,active=False)
 for fn in ['C1-bible','G0-golden']:
  p=R/f'plan/queue/{fn}.json';q=rd(p);u=next(x for x in q if x['target'].get('name')==name)
  u.update(status='review',outputs=['resources/pal98-hd/'+v['image'] for v in chosen]+[sp.relative_to(R).as_posix()],checks=old['checks'],notes=notes[name]);u['attempts']=u.get('attempts',0)+len(chosen);wr(p,q)
portraits=[];p=R/'plan/queue/P1-portraits.json';q=rd(p)
for u in q:
 n=u['target']['rgm'];v=by[f'c1_rgm{n}'];u.update(status='review',attempts=1,outputs=['resources/pal98-hd/'+v['image'],'plan/inventory/C1-01/yueru-portraits-review.jpg'],checks={'decode':'pass','alphaExtrema':v['alphaExtrema'],'aiReview':'同一脸/发型/衣装与金样一致，六表情可区分；原版各帧神态/语气语境尚需逐条复核，未接入运行时','userConfirmation':'pending'},notes='仅月如获授权；新候选未切换运行manifest，旧立绘保持原字节。')
 portraits.append({'id':u['id'],'image':v['image'],'sha256':v['sha256'],'promptRecord':v['promptRecord'],'active':False,'review':'review'})
wr(p,q)
mf['portraitCandidatesC101']=portraits
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-C1-人物圣经-01 2026-12-04')
try:wr(B/'manifest.json',mf)
finally:lock.unlink()
wr(E/'validation.json',{'images':len(log),'selectedModels':7,'portraitCandidates':6,'decode':'pass','runtimeManifestChanged':False,'checksNote':'概念图不适用check_sprites运行帧断言；现有帧只跑基线，不能冒称新图已验收'})
print('Registered reference-only models and portrait candidates')
