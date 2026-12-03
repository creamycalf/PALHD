"""Audit enemy HD records; inspect alpha and geometry without editing images."""
from pathlib import Path
import json,hashlib
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
folder=ROOT/'resources/pal98-hd'
path=folder/'enemy-battle/manifest.json'
m=json.loads(path.read_text('utf8'))
c=json.loads((ROOT/'resources/pal98-catalog/abc/manifest.json').read_text('utf8'))
original={f['id']:f for g in c['assets'] for f in g['frames']}
empty=[]
for g in c['assets']:
 im=Image.open(ROOT/'resources/pal98-catalog'/g['atlas']).convert('RGBA')
 for f in g['frames']:
  x,y,w,h=f['rect']
  if not im.crop((x,y,x+w,y+h)).getchannel('A').getbbox():
   empty.append({'id':f['id'],'sourceChunkSHA256':g['sourceSHA256'],'atlas':g['atlas'],'rect':f['rect'],'nonzeroAlphaPixels':0,'policy':'Preserve original transparent frame and native animation timing.'})
errors=[]
for key,a in m['assets'].items():
 im=Image.open(folder/a['image'])
 if im.mode!='RGBA' or im.getchannel('A').getextrema()[0]!=0:errors.append([key,'missing transparency'])
 if a['logicalSize']!=original[key]['sourceSize'] or a['anchor']!=original[key]['anchor']:errors.append([key,'changed logical geometry'])
 x,y,w,h=a['sourceRect']
 if min(x,y)<0 or min(w,h)<=0 or x+w>im.width or y+h>im.height:errors.append([key,'invalid source crop'])
 if not im.crop((x,y,x+w,y+h)).getchannel('A').getbbox():errors.append([key,'empty generated frame'])
 p=m['provenance'][a['image']]
 if hashlib.sha256((folder/a['image']).read_bytes()).hexdigest()!=p['sha256']:errors.append([key,'changed generated PNG'])
 if not p['prompt']:errors.append([key,'missing prompt'])
complete=[g['chunk'] for g in c['assets'] if all(f['id'] in m['assets'] or f['id'] in {e['id'] for e in empty} for f in g['frames'])]
for reuse in m.get('exactFrameReuse',[]):
 hashes=[]
 for key in [reuse['source'],reuse['target']]:
  g=next(g for g in c['assets'] if any(f['id']==key for f in g['frames']))
  f=original[key];x,y,w,h=f['rect']
  hashes.append(hashlib.sha256(Image.open(ROOT/'resources/pal98-catalog'/g['atlas']).crop((x,y,x+w,y+h)).tobytes()).hexdigest())
 if hashes[0]!=hashes[1] or hashes[0]!=reuse['sourceRGBA_SHA256']:errors.append([reuse['target'],'invalid source reuse evidence'])
 if m['assets'][reuse['source']]!=m['assets'][reuse['target']]:errors.append([reuse['target'],'reuse registration differs'])
r={'sourceGroups':len(c['assets']),'sourceStructuralFrames':len(original),'sourceVisibleFrames':len(original)-len(empty),'preservedEmptyFrames':len(empty),'completeGroups':complete,'generatedVisibleFrames':len(m['assets']),'remainingVisibleFrames':len(original)-len(empty)-len(m['assets']),'errors':errors,'scope':'File, alpha, unchanged logical geometry and generated PNG hash audit; per-pose visual reviews are separate and in-engine acceptance remains pending.'}
(folder/'enemy-battle/verification.json').write_text(json.dumps(r,indent=2),'utf8')
(folder/'enemy-battle/empty-frames.json').write_text(json.dumps(empty,indent=2),'utf8')
print(json.dumps(r));assert not errors
