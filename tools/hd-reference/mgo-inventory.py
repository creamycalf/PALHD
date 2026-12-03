"""Inventory original MGO source groups, usage, and exact RGBA+geometry duplicates."""
from pathlib import Path
from PIL import Image
import json,struct,hashlib,collections
ROOT=Path(__file__).resolve().parents[2];R=ROOT/'resources/pal98-runtime';OUT=ROOT/'resources/pal98-hd/actors/npc';OUT.mkdir(parents=True,exist_ok=True)
def chunk(name,n):
 b=(R/name).read_bytes();a,z=struct.unpack_from('<II',b,n*4);return b[a:z]
m=json.loads((ROOT/'resources/pal98-catalog/mgo/manifest.json').read_text('utf8'));sc=chunk('sss.mkf',1);ev=chunk('sss.mkf',0);scripts=chunk('sss.mkf',4);roles=chunk('data.mkf',3);words=(R/'word.dat').read_bytes()
def word(n):return words[n*10:n*10+10].decode('gb18030').strip('\x00 ')
roleRefs=collections.defaultdict(list)
for i in range(6):
 sprite=struct.unpack_from('<H',roles,2*6*2+i*2)[0];name=struct.unpack_from('<H',roles,3*6*2+i*2)[0];roleRefs[sprite].append({'role':i,'name':word(name),'source':'DATA3 initial player role'})
scriptRefs=collections.defaultdict(list)
for j in range(len(scripts)//8):
 op,a,b,c=struct.unpack_from('<4H',scripts,j*8)
 if op==0x65:scriptRefs[b].append({'entry':j,'op':'0x0065','role':a})
refs=collections.defaultdict(list)
for si in range(len(sc)//8-1):
 mapId,enter,teleport,start=struct.unpack_from('<4H',sc,si*8);end=struct.unpack_from('<H',sc,(si+1)*8+6)[0]
 for i in range(start,end):
  e=struct.unpack_from('<16H',ev,i*32);sprite=e[8]
  if sprite:refs[sprite].append({'scene':si+1,'map':mapId,'event':i+1,'x':e[1],'y':e[2],'state':e[6],'trigger':e[4],'auto':e[5],'framesPerDirection':e[9]})
seen={};assets=[]
for g in m['assets']:
 im=Image.open(ROOT/'resources/pal98-catalog'/g['atlas']).convert('RGBA');h=hashlib.sha256()
 for f in g['frames']:
  x,y,w,hh=f['rect'];h.update(struct.pack('<III',f['frame'],w,hh));h.update(im.crop((x,y,x+w,y+hh)).tobytes())
 digest=h.hexdigest();canonical=seen.setdefault(digest,g['chunk']);initial=roleRefs[g['chunk']];earliest=min([r['scene'] for r in refs[g['chunk']]],default=9999);priority=0 if initial else 1 if earliest<=15 else 2 if refs[g['chunk']] else 3
 assets.append({'chunk':g['chunk'],'frames':len(g['frames']),'atlas':g['atlas'],'exactRGBASequenceSHA256':digest,'canonicalChunk':canonical,'defaultRoles':initial,'scriptRoleChanges':scriptRefs[g['chunk']],'eventReferences':refs[g['chunk']],'priority':priority,'earliestScene':earliest,'status':'root-owned' if g['chunk'] in [2,193,627,628] else 'pending'})
assets.sort(key=lambda a:(a['priority'],a['earliestScene'],a['chunk']));report={'sourceArchiveSHA256':m['sourceSHA256'],'groups':len(assets),'frames':sum(a['frames']for a in assets),'uniqueExactGroups':len(seen),'duplicates':len(assets)-len(seen),'scopeNote':'Usage is initial SSS scene/events plus explicit 0x0065 player sprite changes; identity names are only assigned from actual DATA3 names. Pixel equality includes frame order and original dimensions.','assets':assets}
(OUT/'inventory.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');print(json.dumps({k:v for k,v in report.items() if k!='assets'},ensure_ascii=True));print([(a['chunk'],a['frames'],a['defaultRoles'],a['earliestScene'])for a in assets[:22]])
