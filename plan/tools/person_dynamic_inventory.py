"""Conservative read-only original script reachability for story sprite assignments."""
from pathlib import Path
import struct,json,re,hashlib
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/人物';b=(R/'resources/pal98-runtime/sss.mkf').read_bytes()
def c(n):a,z=struct.unpack_from('<II',b,n*4);return b[a:z]
sc,ev,code=c(1),c(0),c(4);ops=list(struct.iter_unpack('<4H',code))
source=(R/'engine/sdlpal/script.c').read_text(encoding='utf-8');interp=source[source.index('PAL_InterpretInstruction('):source.index('PAL_RunTriggerScript(',source.index('PAL_InterpretInstruction(')+1000)]
# Explicit conditional transfers from the source interpreter; no fabricated opcode table.
branches={0x1e:[1],0x20:[2],0x2e:[2],0x33:[0],0x34:[0],0x38:[0],0x3a:[0],0x58:[2],0x5d:[1],0x5e:[1],0x61:[0],0x64:[1],0x68:[0],0x74:[0],0x79:[1],0x81:[2],0x83:[2],0x84:[2],0x86:[2],0x91:[0],0x94:[2],0x95:[1],0x9c:[1],0x9e:[2]}
roots={1:set(),2:set()}
for s in range(48):
 ch=1 if s<=20 else 2;m,enter,tele,start=struct.unpack_from('<4H',sc,s*8);end=struct.unpack_from('<H',sc,(s+1)*8+6)[0];roots[ch].update([enter,tele])
 for e in range(start,end):roots[ch].update(struct.unpack_from('<2H',ev,e*32+8))
result=[]
for ch in [1,2]:
 seen=set();stack=[(r,None) for r in roots[ch] if r];parent={}
 while stack:
  i,prev=stack.pop()
  if i<=0 or i>=len(ops) or i in seen:continue
  seen.add(i);parent[i]=prev;op,*args=ops[i]
  if op==0x65:
   path=[i];cur=i
   while parent.get(cur) is not None:cur=parent[cur];path.append(cur)
   result.append({'chapter':ch,'script':i,'role':args[0],'mgo':args[1],'root':path[-1],'path':list(reversed(path)),'basis':'conservative possible reachability; not proof of branch activation'})
  if op==0:continue
  targets=[i+1]
  if op in [2,3,4,0xa]:targets.append(args[0])
  if op==6:targets.append(args[1])
  if op==7:targets.extend(args[1:])
  if op in [0x24,0x25]:targets.append(args[1])
  targets.extend(args[k] for k in branches.get(op,[]))
  stack.extend((j,i) for j in targets if j and j not in seen)
out={'sourceSHA256':hashlib.sha256(b).hexdigest(),'method':'scene/event roots, stop opcode0, preserve next-entry stop1, calls, branch alternatives, future event script assignments; conservative static overapproximation','warning':'possible paths do not prove runtime branch conditions; before drawing later chapter identities verify actual scene','assignments':result}
(E/'dynamic-player-sprite-evidence.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('sprite assignments',len(result),'groups',sorted(set(x['mgo'] for x in result)))
