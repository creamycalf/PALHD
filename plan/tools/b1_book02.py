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

D=cs.HD/'actors/B1-book02'
P=R/'plan/inventory/B1-book02'
P.mkdir(exist_ok=True)
OUT=D/'offline'
OUT.mkdir(exist_ok=True)
cs.OUT=cc.OUT=OUT
orig=cs.load_orig()
assets=cs.load_assets()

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
    name,c,rows,start=layout[n]
    path=D/f'{name}-v1.png'
    im=cs.image(path)
    a,b=im.width/c,im.height/rows
    j=start+i
    x,y=round(j%c*a),round(j//c*b)
    im=im.crop((x,y,round((j%c+1)*a),round((j//c+1)*b)))
    alpha=np.array(im.getchannel('A'))
    assert max(alpha[0].max(),alpha[-1].max(),alpha[:,0].max(),alpha[:,-1].max())<25,(n,i)
    record(path)
    box=im.getchannel('A').point(lambda a:255 if a>24 else 0).getbbox()
    l,t,r,b=box
    sw,sh=r-l,b-t
    os=cs.opaque_stats(np.asarray(raw),1,True)
    h0=float(os['h'])
    w0=h0*sw/sh
    a0=assets.get(key,{})
    lw,lh=a0.get('logicalSize',f['sourceSize'])
    if w0>lw:
        h0*=lw/w0
        w0=float(lw)
    ax,ay=a0.get('anchor',f['anchor'])
    ox,oy=f['anchor']
    cx=(os['left']+os['right'])/2+ax-ox
    bottom=os['bottom']+ay-oy
    bx=max(0,min(lw-w0,cx-w0/2)) if w0<=lw else (lw-w0)/2
    assets[key]=dict(image=path.relative_to(cs.HD).as_posix(),sourceRect=[x+l,y+t,sw,sh],
                     logicalSize=[lw,lh],anchor=[ax,ay],spriteBounds=[float(bx),float(bottom-h0),w0,h0],
                     source='gen',sha256=paths[path.relative_to(R).as_posix()],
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

label(38,20,'主角剧情动作  /  第二批     12 组  28 帧',34)
label(1030,28,'左侧原帧    右侧候选    未接入',24)
layout={}
meta={}
for name,c,r,ids in [('ling',2,4,[210,235,238,364]),('walk',2,3,[398,394]),
                     ('li',3,2,[390,550,608]),('yue',2,4,[438,194,629])]:
    start=0
    for n in ids:
        layout[n]=(name,c,r,start)
        start+=len(orig[n][1])
    assert start==c*r
j=0
for n,(name,c,r,start) in layout.items():
    figs=[]
    atlas,frames=orig[n]
    record(cs.CAT/atlas)
    for i,f in enumerate(frames):
        raw,hd=frame(n,i)
        x,y=24+j%4*390,88+j//4*200
        draw.rounded_rectangle((x,y,x+380,y+193),8,fill='#e4e7dc' if list(layout).index(n)%2 else '#dae5e2')
        label(x+8,y+4,f'{n} / {i:02}',17)
        paste(raw,x+6,y+37,132,128,True)
        paste(hd,x+145,y+10,226,171)
        figs.append((i,cc.figure(np.asarray(hd))))
        j+=1
    report=cs.check_chunk(n,assets,orig)
    cc.run(f'book02-{n}',n,figs,False,str(n))
    shape=json.loads((OUT/f'book02-{n}.json').read_bytes())
    keys={f['id']:assets[f['id']] for f in frames}
    meta[n]=dict(mapping=keys,prompt=record(D/f'{name}-v1.prompt.txt'),
                 flags={a['frame']:a['flags'] for a in report['flagged']},
                 errors=report['errors'],shapeWarnings={i:t['flags'] for i,t in shape['results'].items() if t['flags']})
    print('RESULT',n,meta[n]['flags'],report['errors'],max(a['overflow'] for a in keys.values()))
canvas.crop((0,0,1600,1500)).save(P/'overview.jpg',quality=94,subsampling=0)
for f in sorted(D.iterdir()):
    if f.is_file(): record(f)
for f in sorted(OUT.glob('*.json')):record(f)
record(P/'overview.jpg')
(P/'audit.json').write_bytes(json.dumps(dict(sets=meta,sha256=paths),ensure_ascii=False,indent=2,default=float).encode())
