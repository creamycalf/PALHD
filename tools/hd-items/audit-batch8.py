"""Audit ABC57-64 art bytes, source geometry, and actual native battle evidence."""
from pathlib import Path
import hashlib,json
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];HD=ROOT/'resources/pal98-hd';CAT=ROOT/'resources/pal98-catalog'
RAW=Path('C:/Users/lxx/.codex/generated_images/01a1df71-0cd7-7b31-a6ea-539578cb7603')
raw_files={
 'abc-0057-v1.png':'exec-29ba9d7f-55c3-4eff-8ec8-fa3594150589.png',
 'abc-0057-jump-v2.png':'exec-be5f4319-3f3f-4565-b153-74cc24696581.png',
 'abc-0058-v2.png':'exec-e246a181-d067-42de-b6fd-83ccaa9a32f1.png',
 'abc-0059-v1.png':'exec-ec6bf2f1-cf02-4940-a397-4a526de308f6.png',
 'abc-0060-v2.png':'exec-9ff4d378-7e52-4fdc-b13a-bf3eafbf7a15.png',
 'abc-0061-v3.png':'exec-5a830754-9632-4f82-a75a-bb2b6dd18069.png',
 'abc-0062-v1.png':'exec-33e7625f-248d-43c5-9831-6e54020e7861.png',
 'abc-0062-cast-v2.png':'exec-7d218ba7-0989-4224-be0d-d9a4cc610ae6.png',
 'abc-0063-v1.png':'exec-4aa5ec8c-27ac-4d09-b44b-d0d7631bfb64.png',
 'abc-0064-v1.png':'exec-f5edb8bf-bdd1-44c9-8272-b73099ad6372.png'}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m_path=HD/'enemy-battle/manifest.json';m=json.loads(m_path.read_text('utf8'))
catalog=json.loads((CAT/'abc/manifest.json').read_text('utf8'))
images={};frames=[];native=[]
for g in catalog['assets']:
 if not 57<=g['chunk']<=64:continue
 source=Image.open(CAT/g['atlas']).convert('RGBA')
 report=json.loads((ROOT/f"qa/abc-{g['chunk']}-native-report.json").read_text('utf8'))
 assert not report['missing'] and not report['errors'] and report['invariance']['mismatches']==0
 native.append({k:report[k] for k in ['abc','team','expectedActiveFrames','observed','invariance']})
 for f in g['frames']:
  a=m['assets'][f['id']];x,y,w,h=f['rect'];bounds=source.crop((x,y,x+w,y+h)).getchannel('A').getbbox()
  assert a['logicalSize']==f['sourceSize'] and a['anchor']==f['anchor']
  assert a['spriteBounds']==[bounds[0],bounds[1],bounds[2]-bounds[0],bounds[3]-bounds[1]]
  image=HD/a['image'];provenance=m['provenance'][a['image']];digest=sha(image)
  assert digest==provenance['sha256'] and provenance['prompt']
  raw=RAW/raw_files[image.name];assert raw.exists() and sha(raw)==digest
  with Image.open(image) as im:
   sx,sy,sw,sh=a['sourceRect'];assert im.mode=='RGBA' and im.getchannel('A').getextrema()[0]==0
   assert sx>=0 and sy>=0 and sw>0 and sh>0 and sx+sw<=im.width and sy+sh<=im.height
   assert im.crop((sx,sy,sx+sw,sy+sh)).getchannel('A').getbbox()
  images[a['image']]={'sha256':digest,'rawSource':str(raw),'rawBytesMatch':True}
  a['review']='canvas-reviewed; native coverage in verification-batch8.json; normal-story encounter pending'
  frames.append({'id':f['id'],'logicalSize':a['logicalSize'],'anchor':a['anchor'],
    'sourceRGBA_SHA256':hashlib.sha256(source.crop((x,y,x+w,y+h)).tobytes()).hexdigest(),
    'observedInNativeBattle':f['frame'] in report['observed']})
assert len(frames)==23 and len(images)==10
assert m['assets']['abc:58:2']==m['assets']['abc:57:2']
report=dict(frames=frames,images=images,nativeBattles=native,registeredSlots=23,distinctOriginalPoses=22,
            originalSizesAnchorsAndBoundsUnchanged=True,
            notes=['ABC58 frame2 duplicates ABC57 frame2 byte-for-byte; retained but outside default DATA1 active range.',
                   'Normal story and battle balance are not accepted by high-HP isolated QA battles.'])
(HD/'enemy-battle/verification-batch8.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
m_path.write_text(json.dumps(m,ensure_ascii=False,indent=2),'utf8')
print(json.dumps({'registeredSlots':23,'originalPoses':22,'rawImagesVerified':len(images),'nativeBattles':len(native),'nativeFrameChecks':sum(r['invariance']['checked'] for r in native)},indent=2))
