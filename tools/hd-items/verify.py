"""Audit generated item metadata and geometry without editing images."""
from pathlib import Path
import json,hashlib
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
folder=ROOT/'resources/pal98-hd'
m=json.loads((folder/'items/manifest.json').read_text('utf8'))
original=json.loads((ROOT/'resources/pal98-catalog/ball/manifest.json').read_text('utf8'))
empty=[]
for group in original['assets']:
 im=Image.open(ROOT/'resources/pal98-catalog'/group['atlas']).convert('RGBA')
 if not im.getchannel('A').getbbox():
  empty.append({'chunk':group['chunk'],'sourceSHA256':group['sourceSHA256'],'atlas':group['atlas'],'pixelCount':im.width*im.height,'nonzeroAlphaPixels':0,'policy':'Keep original transparent slot; no invented artwork or generated-coverage claim.'})
empty_ids={f'ball:{e["chunk"]}:0' for e in empty}
original={f['id']:f for a in original['assets'] for f in a['frames']}
errors=[]
for key,asset in m['assets'].items():
 p=folder/asset['image'];im=Image.open(p)
 if im.mode!='RGBA' or im.getchannel('A').getextrema()[0]!=0:errors.append([key,'not transparent'])
 if asset['logicalSize']!=original[key]['sourceSize'] or asset['anchor']!=original[key]['anchor']:errors.append([key,'changed logical geometry'])
 x,y,w,h=asset['sourceRect']
 if min(x,y)<0 or min(w,h)<=0 or x+w>im.width or y+h>im.height:errors.append([key,'invalid crop'])
 provenance=m['provenance'][asset['image']]
 if hashlib.sha256(p.read_bytes()).hexdigest()!=provenance['sha256']:errors.append([key,'hash mismatch'])
 if not provenance['prompt']:errors.append([key,'missing prompt'])
report={'generated':len(m['assets']),'originalSlots':len(original),'visibleOriginalSlots':len(original)-len(empty_ids),'preservedEmptySlots':empty,'remaining':len(set(original)-empty_ids-set(m['assets'])),'errors':errors,'scope':'File/alpha/metadata audit; does not prove per-pixel semantic fidelity or in-engine visual acceptance.'}
(folder/'items/verification.json').write_text(json.dumps(report,indent=2),'utf8')
(folder/'items/empty-slots.json').write_text(json.dumps({'archive':'BALL','structuralSlots':len(original),'visibleSlots':len(original)-len(empty_ids),'emptySlots':empty},indent=2),'utf8')
print(json.dumps(report))
assert not errors
