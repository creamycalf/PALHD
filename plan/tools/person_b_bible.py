"""Register person B ensemble concepts, without runtime integration or C1 entries."""
from pathlib import Path
import json, hashlib, sys, shutil
from PIL import Image
R=Path(__file__).resolve().parents[2]
HD=R/'resources/pal98-hd'
E=R/'plan/inventory/人物B'; E.mkdir(exist_ok=True)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
name, source, prompt=sys.argv[1:4]
version=sys.argv[4] if len(sys.argv)>4 else 'v1'
dst=HD/f'characters/bible/群像-{name}-{version}.png'
if not dst.exists(): shutil.copy2(source,dst)
im=Image.open(dst); im.load()
review=E/f'群像-{name}-{version}-review.jpg'
im.thumbnail((1500,1500));im.convert('RGB').save(review)
pp=dst.with_suffix('.prompt.txt'); pp.write_text(prompt,encoding='utf-8')
refs=[HD/'characters/bible/李逍遥-v1.png']+[R/f'plan/inventory/人物/原版人物候选-{n}.jpg' for n in [1,2,3]]
if version!='v1': refs.append(HD/f'characters/bible/群像-{name}-v1.png')
if name=='村民男' and version!='v1': refs.append(R/'plan/inventory/人物/mgo14-original-grid.png')
if name=='店家与商贩' and version!='v1': refs.append(R/'plan/inventory/人物/mgo6-original-grid.png')
data={'name':name,'image':dst.relative_to(HD).as_posix(),'sha256':sha(dst),'active':False,'tool':'builtin image_gen','generatorArtifactPath':source,'promptRecord':{'file':pp.relative_to(HD).as_posix()},'sourceSHA256':{p.relative_to(R).as_posix():sha(p) for p in refs},'checks':{'registration':'registered','decode':'pass','technicalValidation':'concept sheet; sprite checks not applicable','aiReview':'pending','userConfirmation':'pending chapter review'},'reviewSheet':review.relative_to(R).as_posix()}
dp=dst.with_suffix('.json');dp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-人物B 2026-12-05')
try:
 mf=HD/'characters/bible/manifest.json'; obj=json.loads(mf.read_text(encoding='utf-8-sig'))
 assert not any(x.get('id')=='人物B-群像-'+name+'-'+version for x in obj['candidates'])
 obj['candidates'].append({'id':'人物B-群像-'+name+'-'+version,'image':data['image'],'active':False,'sha256':data['sha256'],'data':{'file':dp.relative_to(HD).as_posix()},'promptRecord':data['promptRecord'],'review':'generated'})
 mf.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
finally:lock.unlink()
print(dst,Image.open(dst).size)
