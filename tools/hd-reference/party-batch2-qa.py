"""Metadata-only atlas corrections and provenance/geometry verification. No pixel writes."""
from pathlib import Path
import json, hashlib
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
pack=ROOT/'resources/pal98-hd/battle-party/manifest.json'
m=json.loads(pack.read_text('utf8'))
def bounds(key,region):
    a=m['assets'][key]; im=np.array(Image.open(ROOT/'resources/pal98-hd'/a['image']))
    x,y,r,b=region; yy,xx=np.where(im[y:b,x:r,3]>96)
    l=max(x,x+int(xx.min())-3);t=max(y,y+int(yy.min())-3)
    rr=min(r,x+int(xx.max())+4);bb=min(b,y+int(yy.max())+4)
    a['sourceRect']=[l,t,rr-l,bb-t]
    a['registrationNote']='Metadata-only cell boundary correction after actual Canvas review; PNG unchanged.'
bounds('f:8:5',(0,512,500,1024))
bounds('f:8:6',(500,512,1024,1024))
im=Image.open(ROOT/'resources/pal98-hd/battle-party/f-0014-v1.png')
w,h=im.size
bounds('f:14:0',(0,0,1000,h))
bounds('f:14:1',(1000,0,w,h))
chunks=[3,8,9,10,11,12,13,14]
original=json.loads((ROOT/'resources/pal98-catalog/f/manifest.json').read_text('utf8'))
checked=[]; empty=[]; hashes={}
for g in original['assets']:
    if g['chunk'] not in chunks: continue
    src=Image.open(ROOT/'resources/pal98-catalog'/g['atlas'])
    for f in g['frames']:
        x,y,w,h=f['rect']; bb=src.crop((x,y,x+w,y+h)).getchannel('A').getbbox()
        if bb is None:
            assert f['id'] not in m['assets'];empty.append(f['id']);continue
        a=m['assets'][f['id']]
        assert a['logicalSize']==f['sourceSize'] and a['anchor']==f['anchor']
        assert a['spriteBounds']==[bb[0],bb[1],bb[2]-bb[0],bb[3]-bb[1]]
        im=Image.open(ROOT/'resources/pal98-hd'/a['image']); xx,yy,ww,hh=a['sourceRect']
        assert xx>=0 and yy>=0 and ww>0 and hh>0 and xx+ww<=im.width and yy+hh<=im.height
        assert im.mode=='RGBA'
        p=m['provenance'][a['image']]
        sha=hashlib.sha256((ROOT/'resources/pal98-hd'/a['image']).read_bytes()).hexdigest()
        assert sha==p['sha256'] and p['sourceChunkSHA256']==g['sourceSHA256']
        hashes[a['image']]=sha;checked.append(f['id'])
        a['review']='canvas-reviewed-original-geometry-verified'
pack.write_text(json.dumps(m,ensure_ascii=False,indent=2),'utf8')
qa={'completedChunks':chunks,'completedNonemptyFrames':len(checked),'preservedEmptyFrames':empty,'checkedFrames':checked,'sha256':hashes,'tool':'builtin image_gen','visualEvidence':[f'qa/atlas-f-{n}.png' for n in chunks],'checks':{'originalLogicalSizeAnchorBounds':'passed','sourceChunkAndGeneratedSHA256':'passed','rgbaAndSourceRectWithinImage':'passed','originalEmptyFramesRemainUnregistered':'passed'},'corrections':['F8 builtin background cleanup v2; displayed RGB haze is transparent in actual Canvas.','F8 frames5/6 and F14 frames0/1 sourceRect boundaries adjusted to include full fingers/fan without adjacent sprite contamination. PNG pixels unchanged.'],'limitations':['Static actual HDAssets Canvas review performed; full gameplay summon playback and timing not tested.','HD rendering interprets fine costume/face ornament details from low resolution originals; no pixel-exact silhouette equivalence claimed.'],'remainingChunks':[15,16,17,18]}
(ROOT/'qa/battle-party-batch2.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2),'utf8')
print('Verified',len(checked),'nonempty frames;',len(empty),'original empty frames preserved')
