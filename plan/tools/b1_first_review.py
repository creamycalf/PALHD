"""Build offline mappings and a single review sheet, without writing any live manifest."""
from pathlib import Path
import sys
import json
import hashlib
import numpy as np
from PIL import Image,ImageDraw,ImageFont

R=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(R/'pal-25d/tools'))
import check_sprites as cs
import check_candidate as cc

D=cs.HD/'actors/B1-1218'
P=R/'plan/inventory/B1-1218'
P.mkdir(exist_ok=True)
OUT=D/'offline'
OUT.mkdir(exist_ok=True)
cs.OUT=cc.OUT=OUT
orig=cs.load_orig()
assets=cs.load_assets()
queue=json.loads((R/'plan/queue/B1-actors.json').read_bytes())
paths={}
def record(p):
    k=p.relative_to(R).as_posix()
    paths[k]=hashlib.sha256(p.read_bytes()).hexdigest()
    return k

def frame(n,i):
    atlas,rows=orig[n]
    f=rows[i]
    x,y,w,h=f['rect']
    raw=cs.image(cs.CAT/atlas).crop((x,y,x+w,y+h))
    key=f['id']
    if n==361:
        record(cs.HD/assets[key]['image'])
        return raw,cs.hd_frame(assets[key])
    if n==3 or (n==208 and i<12):
        path=R/'pal-25d/data/gait-fix'/('3-A-v2' if n==3 else 'B1-208-v1')/f'frame{i:02d}.png'
        record(path)
        dest=D/f'{n}-gait-{i:02d}.png'
        if not dest.exists():
            dest.write_bytes(path.read_bytes())
        assert dest.read_bytes()==path.read_bytes()
        path=dest
        im=Image.open(path)
        x=y=0
    else:
        path=D/f'{n}-v1.png'
        im=cs.image(path)
        c=4 if n==208 else 5
        a,b=im.width/c,im.height/4
        x,y=round(i%c*a),round(i//c*b)
        im=im.crop((x,y,round((i%c+1)*a),round((i//c+1)*b)))
    record(path)
    box=im.getchannel('A').point(lambda a:255 if a>24 else 0).getbbox()
    l,t,r,b=box
    sw,sh=r-l,b-t
    os=cs.opaque_stats(np.asarray(raw),1,True)
    h0=float(os['h'])
    w0=h0*sw/sh
    a0=assets[key]
    lw,lh=a0['logicalSize']
    ax,ay=a0['anchor']
    ox,oy=f['anchor']
    cx=(os['left']+os['right'])/2+ax-ox
    bottom=os['bottom']+ay-oy
    bx=max(0,min(lw-w0,cx-w0/2)) if w0<=lw else (lw-w0)/2
    assets[key]=dict(image=path.relative_to(cs.HD).as_posix(),sourceRect=[x+l,y+t,sw,sh],
                     logicalSize=[lw,lh],anchor=[ax,ay],spriteBounds=[float(bx),float(bottom-h0),w0,h0],
                     source='ours' if n==3 else 'gen',sha256=paths[path.relative_to(R).as_posix()],
                     active=False,review='offline',overflow=round(max(0,w0-lw),2))
    return raw,im.crop(box)

def paste(im,x,y,w,h,pixel=False):
    ratio=min(w/im.width,h/im.height)
    size=tuple(max(1,round(v*ratio)) for v in im.size)
    im=im.resize(size,Image.Resampling.NEAREST if pixel else Image.Resampling.LANCZOS)
    canvas.paste(im,(x+(w-im.width)//2,y+h-im.height),im)

canvas=Image.new('RGB',(1600,1560),'#f6f1e5')
draw=ImageDraw.Draw(canvas)
def label(x,y,s,sz,color='#173e42'):
    draw.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',sz),fill=color)
label(38,20,'剧情人物  /  第一批',37)
label(1080,34,'左侧原帧   ·   右侧候选   /   未接入',23)
y=90
meta={}
for n,title,ncols,cellh in [(208,'李逍遥    端盘与收酒     ·     末帧双手收至胸前',8,160),
                             (228,'李逍遥与赵灵儿    受伤与救治     ·     头朝右下俯卧',5,125),
                             (361,'李逍遥    表情与衣杆     ·     现用版本复核',5,135),
                             (3,'赵灵儿    四向步态     ·     每三帧为一组',6,129)]:
    label(38,y,f'{n:03}    {title}',23)
    y+=40
    count=len(orig[n][1])
    figs=[]
    for i in range(count):
        raw,hd=frame(n,i)
        figs.append((i,cc.figure(np.asarray(hd))))
        w=1524//ncols
        x=38+(i%ncols)*w
        top=y+(i//ncols)*cellh
        draw.rounded_rectangle((x,top,x+w-5,top+cellh-6),radius=7,fill='#d9e3df' if (i//3)%2 and n==3 else '#e7e7dc')
        label(x+6,top+3,str(i).zfill(2),14,'#586663')
        paste(raw,x+4,top+21,int(w*.36),int(cellh*.55),True)
        paste(hd,x+int(w*.36),top+5,int(w*.61),cellh-17)
    y+=cellh*((count+ncols-1)//ncols)+12
    report=cs.check_chunk(n,assets,orig)
    cc.run(f'B1-{n}',n,figs,False,f'B1 {n}')
    keys={f['id']:assets[f['id']] for f in orig[n][1]}
    meta[n]=dict(frames=count,flags={r['frame']:r['flags'] for r in report['flagged']},
                 errors=report['errors'],mapping=keys,original=record(cs.CAT/orig[n][0]))
    print('SUMMARY',n,meta[n]['flags'],'overflow',[(k,a['overflow']) for k,a in keys.items() if a.get('overflow')])
assert y<=canvas.height
canvas.crop((0,0,1600,y)).save(P/'overview.jpg',quality=94,subsampling=0)
for u in queue[:4]:
    n=u['target']['mgo']
    d=meta[n]
    test=json.loads((OUT/f'B1-{n}.json').read_bytes())
    d.update(references=u['refs'],reviewOnly=n==361,
             shapeWarnings={i:r['flags'] for i,r in test['results'].items() if r['flags']})
    if n in (208,228):
        d.update(sheet=record(D/f'{n}-v1.png'),prompt=record(D/f'{n}-v1.prompt.txt'))
    if n in (3,208):
        gait='3-A-v2' if n==3 else 'B1-208-v1'
        d['gaitReport']=record(R/f'pal-25d/data/gait-fix/{gait}/report.json')
    for ref in u['refs']:record(R/ref)
for path in D.glob('*'):
    if path.is_file():record(path)
for p in OUT.glob('*.json'):record(p)
record(P/'overview.jpg')
(P/'audit.json').write_text(json.dumps(dict(sets=meta,sha256=paths),ensure_ascii=False,indent=2,default=float),encoding='utf8',newline='\n')
