"""Audit all F frames; only metadata may be changed, never PNG pixels."""
from pathlib import Path
import json,hashlib
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
HD=ROOT/'resources/pal98-hd'
path=HD/'battle-party/manifest.json'
m=json.loads(path.read_text('utf8'))
# Final raised hands slightly cross the regular row split. Use the empty gap.
im=Image.open(HD/'battle-party/f-0018-v2.png'); alpha=np.array(im)[:,:,3]
for frame,y,b in [(3,500,940),(6,940,im.height)]:
    yy,xx=np.where(alpha[y:b,:349]>96)
    l=max(0,int(xx.min())-3);t=max(y,y+int(yy.min())-3)
    r=min(349,int(xx.max())+4);bb=min(b,y+int(yy.max())+4)
    a=m['assets'][f'f:18:{frame}'];a['sourceRect']=[l,t,r-l,bb-t]
    a['registrationNote']='Metadata-only row split adjustment at y940 preserves raised hands without neighboring frame contamination.'
source=json.loads((ROOT/'resources/pal98-catalog/f/manifest.json').read_text('utf8'))
checked=[];empty=[];hashes={};counts={}
for g in source['assets']:
    src=Image.open(ROOT/'resources/pal98-catalog'/g['atlas']);counts[g['chunk']]=0
    for f in g['frames']:
        x,y,w,h=f['rect'];bb=src.crop((x,y,x+w,y+h)).getchannel('A').getbbox()
        if bb is None:
            assert f['id'] not in m['assets'];empty.append(f['id']);continue
        a=m['assets'][f['id']]
        assert a['logicalSize']==f['sourceSize'] and a['anchor']==f['anchor']
        assert a['spriteBounds']==[bb[0],bb[1],bb[2]-bb[0],bb[3]-bb[1]]
        png=HD/a['image'];im=Image.open(png);xx,yy,ww,hh=a['sourceRect']
        assert im.mode=='RGBA' and xx>=0 and yy>=0 and ww>0 and hh>0 and xx+ww<=im.width and yy+hh<=im.height
        p=m['provenance'][a['image']];sha=hashlib.sha256(png.read_bytes()).hexdigest()
        assert sha==p['sha256'] and p['sourceChunkSHA256']==g['sourceSHA256']
        hashes[a['image']]=sha;checked.append(f['id']);counts[g['chunk']]+=1
        if g['chunk']>=15:a['review']='canvas-reviewed-original-geometry-verified'
assert len(checked)==142 and len(empty)==7
raw=Path('C:/Users/lxx/.codex/generated_images/01a1dcc6-44cd-7bc2-a695-d79853402bb3')
raw_hashes={hashlib.sha256(p.read_bytes()).hexdigest() for p in raw.glob('*.png')}
new_images={a['image'] for k,a in m['assets'].items() if int(k.split(':')[1])>=15}
assert all(hashes[p] in raw_hashes for p in new_images)
path.write_text(json.dumps(m,ensure_ascii=False,indent=2),'utf8')
qa={'totalSourceFrames':149,'coveredNonemptyFrames':142,'coverageOfVisibleFrames':1.0,'preservedEmptyFrames':empty,'framesPerChunk':counts,'newChunks':[15,16,17,18],'newFrames':20,'newPNGs':sorted(new_images),'sha256':hashes,'checks':{'all142OriginalSizesAnchorsBounds':'passed','all142RGBAAndSamplingRectangles':'passed','all142GeneratedAndSourceChunkSHA256':'passed','finalBatchPNGsByteIdenticalToBuiltinRaw':'passed','all7OriginalEmptyFramesUnregistered':'passed'},'visualEvidence':[f'qa/atlas-f-{n}.png' for n in range(19)],'corrections':['F18 v1 rejected for opaque white background in last row. Builtin edit v2 restores transparency and thin tail.','F18 frames3/6 metadata-only row split correction includes raised hands without contamination. PNG unchanged.','F18 frame1 independently regenerated v3 to retain the small ivory light orb already visible in the original first charging phase.'],'limitations':['Static actual HDAssets Canvas comparisons observed. Full game summon animation playback and timing not tested.','Fine painted details and poses are visual interpretations, not pixel-exact source silhouette reconstruction.'],'remainingFChunks':[]}
(ROOT/'qa/battle-party-final.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2),'utf8')
print('PASS: all 142 visible frames covered; 7 empty preserved; original geometry and SHA verified.')

