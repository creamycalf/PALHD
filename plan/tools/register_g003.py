"""Register the G0-03 approval sheets from a saved generation log; never enable sprites."""
from pathlib import Path
import json, hashlib, shutil, sys
from PIL import Image, ImageOps, ImageDraw, ImageFont

R = Path(__file__).resolve().parents[2]
HD = R / 'resources/pal98-hd'
E = R / 'plan/inventory/G0-03'
WIN = '仙剑98重制-G0-定标-03'
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def write(p, v): p.write_text(json.dumps(v, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

log = read(E/'generation-log.json')
for v in log:
    out = HD/'characters/bible'/f"{v['name']}.png"
    if not out.exists(): shutil.copy2(v['source'], out)
    out.with_suffix('.prompt.txt').write_text(v['prompt']+'\n', encoding='utf-8')
    im = Image.open(out); im.load()
    v.update(file=out.relative_to(R).as_posix(), sha256=sha(out), size=list(im.size), decode='pass')
    if v['type']=='portrait':
        a=im.convert('RGBA').getchannel('A')
        v['alphaExtrema']=list(a.getextrema())
        v['transparentPixels']=a.histogram()[0]
write(E/'generation-log.json',log)
cfg=read(E/(sys.argv[1] if len(sys.argv)>1 else 'registration-config.json'))
mf=HD/'characters/bible/manifest.json';manifest=read(mf)
qfiles=[R/'plan/queue/G0-golden.json',R/'plan/queue/C1-bible.json']
queues=[read(p) for p in qfiles]
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
for c in cfg:
    chosen=[v for v in log if v['key'] in c['keys']]
    assert len(chosen)==len(c['keys'])
    paths=[R/v['file'] for v in chosen]
    cols=3 if len(paths)>2 else 2
    cw,ch=520,390
    sheet=Image.new('RGB',(cols*cw,((len(paths)+cols-1)//cols)*ch),(44,47,48));d=ImageDraw.Draw(sheet)
    for i,(p,v) in enumerate(zip(paths,chosen)):
        im=Image.open(p).convert('RGBA');im.thumbnail((cw-12,ch-36))
        x=i%cols*cw;y=i//cols*ch
        d.text((x+6,y+5),v['name'],font=font,fill='white')
        sheet.paste(im,(x+(cw-im.width)//2,y+32),im)
    sp=E/f"{c['slug']}-review.jpg";sheet.save(sp,quality=90)
    data={'id':c['id'],'name':c['name'],'status':'review','golden':False,'active':False,
          'mgo':c['mgo'],'f':c['f'],'rgm':c['rgm'],'sourceReferences':c['refs'],
          'sourceSHA256':{p:sha(R/p) for p in c['refs']},
          'storyProportionSource':'characters/bible/李逍遥-v1.png',
          'battleProportionSource':'battle-party/xiaoyao-compact-v1/f0-3-6.png',
          'identity':c['identity'],'variants':[], 'userConfirmation':'pending',
          'checks':{'decode':'pass','aiReview':c['aiReview'],'sheet':sp.relative_to(R).as_posix(),
                    'runtimeFrames':'unchanged; bible approval required before full frame production'},
          'history':c.get('history',[]),'tool':'builtin image_gen'}
    for v in chosen:
        p=R/v['file']
        data['variants'].append({'id':v['name'],'type':v['type'],'image':p.relative_to(HD).as_posix(),
            'sha256':v['sha256'],'size':v['size'],'promptRecord':{'file':p.with_suffix('.prompt.txt').relative_to(HD).as_posix()}})
    data['image']=data['variants'][0]['image']
    dp=HD/'characters/bible'/f"{c['name']}.json";write(dp,data)
    entry={'id':c['id'],'image':data['image'],'active':False,'golden':False,'review':'review',
           'data':{'file':dp.relative_to(HD).as_posix()},'variants':data['variants']}
    old=next((x for x in manifest['candidates'] if x['id']==c['id']),None)
    if old:
        if old.get('image') != entry['image']: entry['history'] = [old]
        elif old.get('history'): entry['history'] = old['history']
        manifest['candidates'].remove(old)
    manifest['candidates'].append(entry)
    for queue in queues:
        u=next(x for x in queue if x['target'].get('name')==c['name'])
        u.update(status='review',attempts=c['calls'],outputs=[p.relative_to(R).as_posix() for p in paths]+[dp.relative_to(R).as_posix(),sp.relative_to(R).as_posix()],checks=data['checks'],notes=c['notes'])
        u['target'].update(mgo=c['mgo'],f=c['f'],rgm=c['rgm'])
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write(WIN+' 2026-12-03')
try:write(mf,manifest)
finally:lock.unlink()
for p,q in zip(qfiles,queues):write(p,q)
print('Registered',len(cfg),'bibles; runtime frames unchanged')
