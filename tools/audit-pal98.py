"""Read-only structural/cross-reference audit; never claims a gameplay completion test."""
from pathlib import Path
import sys,struct,json,hashlib,re,collections
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools/hd-reference'))
from extract import yj2,u16,u32
raw=ROOT/'resources/pal98';runtime=ROOT/'resources/pal98-runtime';dest=ROOT/'rea-analysis'
issues=[];checks=[]
def require(condition,kind,detail):
    if not condition:issues.append(dict(kind=kind,detail=detail))
def mkf(path):
    b=path.read_bytes();first=u32(b);require(first%4==0 and 8<=first<=len(b),'mkf-header',str(path));ofs=list(struct.unpack_from('<'+'I'*(first//4),b))
    require(ofs==sorted(ofs) and ofs[-1]==len(b),'mkf-offsets',dict(file=path.name,last=ofs[-1],size=len(b)))
    return b,[b[a:z] for a,z in zip(ofs,ofs[1:])]
files={};chunks={};comparison=[]
for path in sorted(raw.glob('*.mkf')):
    b,c=mkf(path);chunks[path.stem]=c;files[path.name]=dict(bytes=len(b),chunks=len(c),nonempty=sum(bool(x) for x in c),sha256=hashlib.sha256(b).hexdigest())
    p=runtime/path.name
    if not p.exists():comparison.append(dict(file=path.name,status='missing-runtime'));continue
    rb,rc=mkf(p)
    comparison.append(dict(file=path.name,status='identical' if rb==b else 'different',equalChunks=[i for i in range(min(len(c),len(rc))) if c[i]==rc[i]]))
sss=chunks['sss'];scripts=list(struct.iter_unpack('<4H',sss[4]));scenes=list(struct.iter_unpack('<4H',sss[1]));events=list(struct.iter_unpack('<16H',sss[0]));objects=list(struct.iter_unpack('<7H',sss[2]));data=chunks['data']
counts=dict(sceneRecords=len(scenes),eventObjects=len(events),scriptInstructions=len(scripts),objectRecords=len(objects),messageOffsetEntries=len(sss[3])//4,messages=len(sss[3])//4-1,shops=len(data[0])//18,enemies=len(data[1])//70,enemyTeams=len(data[2])//10,magicRecords=len(data[4])//32,battleFields=len(data[5])//12)
for idx,size in [(0,32),(1,8),(2,14),(3,4),(4,8)]:require(len(sss[idx])%size==0,'sss-record-size',idx)
for i,s in enumerate(scenes):
    mid,enter,teleport,start=s
    if mid:require(mid<len(chunks['map']) and bool(chunks['map'][mid]) and bool(chunks['gop'][mid]),'scene-map',dict(scene=i+1,map=mid))
    for v in [enter,teleport]:require(v<len(scripts),'scene-script',dict(scene=i+1,script=v))
    require(start<=len(events),'scene-events',dict(scene=i+1,event=start))
    if i+1<len(scenes):require(start<=scenes[i+1][3],'scene-event-order',i+1)
for i,e in enumerate(events):
    for v in [e[4],e[5]]:require(v<len(scripts),'event-script',dict(event=i+1,script=v))
    require(e[8]<len(chunks['mgo']),'event-sprite',dict(event=i+1,sprite=e[8]))
for i,(op,a,b,c) in enumerate(scripts):
    if op==0xffff:require(a<counts['messages'],'dialogue-message',dict(ip=i,msg=a))
    if op==0x59:require(a<=len(scenes),'scene-switch',dict(ip=i,scene=a))
    if op==7:require(a<counts['enemyTeams'],'battle-team',dict(ip=i,team=a))
teams=list(struct.iter_unpack('<5H',data[2]));enemyObjectIds=set(v for team in teams for v in team if v not in [0,65535])
for oid in enemyObjectIds:
    require(oid<len(objects),'enemy-object',oid)
    if oid>=len(objects):continue
    e=objects[oid];require(e[0]<counts['enemies'] and e[0]<len(chunks['abc']),'enemy-data-sprite',dict(object=oid,enemy=e[0]))
    for ip in e[2:5]:require(ip<len(scripts),'enemy-script',dict(object=oid,ip=ip))
mapResults=[]
for i,c in enumerate(chunks['map']):
    if not c:continue
    try:
        dec=yj2(c);require(len(dec)==128*64*2*4,'map-decoded-size',dict(map=i,size=len(dec)))
        g=chunks['gop'][i];frameCount=u16(g);bad=0
        # PAL_SpriteGetFrame accepts frameIndex < first u16 (legacy offset/count convention).
        for d, in struct.iter_unpack('<I',dec):
            for layer in range(2):
                v=d>>(16*layer);tid=((v&255)|((v>>4)&256))-layer
                if tid>=0 and tid>=frameCount:bad+=1
        require(not bad,'map-tile-ref',dict(map=i,bad=bad));mapResults.append(dict(map=i,bytes=len(dec),tileRefsOutOfRange=bad))
    except Exception as exc:issues.append(dict(kind='map-decode',detail=dict(map=i,error=str(exc))))
    if i%40==0:print('map',i,flush=True)
def numbered(path):
    text=path.read_text(encoding='utf-16');return {int(m.group(1)):m.group(2) for l in text.splitlines() if (m:=re.match(r'^(\d+):(.*)$',l))}
messages=numbered(raw/'msg_chs.txt');words=numbered(raw/'word_chs.txt');usedMessages=set(a for op,a,_,_ in scripts if op==65535)
missing=sorted(usedMessages-messages.keys());empty=sorted(i for i in usedMessages if not messages.get(i,''));require(not missing,'missing-message-text',missing)
rtSss=mkf(runtime/'sss.mkf')[1];rtmsg=(runtime/'m.msg').read_bytes();rtwords=(runtime/'word.dat').read_bytes();msgofs=list(struct.unpack('<'+'I'*(len(rtSss[3])//4),rtSss[3]));require(msgofs==sorted(msgofs) and msgofs[-1]==len(rtmsg),'runtime-message-offsets',len(rtmsg))
changed=[];decodeErrors=[]
for i in range(len(msgofs)-1):
    try:text=rtmsg[msgofs[i]:msgofs[i+1]].decode('gbk')
    except UnicodeDecodeError as exc:
        text=rtmsg[msgofs[i]:msgofs[i+1]].decode('gb18030')
        decodeErrors.append(dict(id=i,error=str(exc),source=messages.get(i,''),gb18030RoundTripExact=text==messages.get(i,'')))
    if text!=messages.get(i,''):changed.append(i)
require(not changed,'text-conversion-mismatch',changed)
lateTerms=['锁妖塔','拜月','水魔兽','女娲','阿奴','巫后','无底深渊','试炼窟','南诏']
late={term:dict(messageHits=sum(term in t for t in messages.values()),wordHits=sum(term in t for t in words.values()),sampleMessageIds=[i for i,t in messages.items() if term in t][:8]) for term in lateTerms}
endingOps={hex(op):[i for i,(code,*_) in enumerate(scripts) if code==op] for op in [0x96,0xa0]}
endingWindows={str(ip):[dict(ip=j,opcode=scripts[j][0],operands=list(scripts[j][1:])) for j in range(max(0,ip-8),min(len(scripts),ip+3))] for ids in endingOps.values() for ip in ids}
result=dict(counts=counts,files=files,runtimeComparison=comparison,issues=issues,mapDecodedCount=len(mapResults),mapResults=mapResults,sceneMapIds=sorted(set(s[0] for s in scenes)),lastScenes=[dict(scene=i+1,map=scenes[i][0],enter=scenes[i][1],eventStart=scenes[i][3]) for i in range(len(scenes)-15,len(scenes))],messageAudit=dict(sourceEntries=len(messages),highestSourceId=max(messages),referencedMessageCount=len(usedMessages),missingReferencedIds=missing,emptyReferencedIds=empty,runtimeConversionMismatches=changed,wordSlots=len(rtwords)//10),lateContentSignals=late,endingOpcodePositions=endingOps,endingInstructionWindows=endingWindows,limitations=['Structural audit only, not a complete playthrough.','Only specified high-confidence opcode references checked, not all dynamic script paths.','No authoritative original-release checksum available; cannot certify unmodified retail data.','Assets not referenced by audited fields and audiovisual playback are not fully decoded here.'])
result['privateUseTextCompatibility']=decodeErrors
inventory=json.loads((ROOT/'resources/pal98-inventory.json').read_text(encoding='utf-8-sig'))
result['apkVideos']=[e for e in inventory if e['path'].lower().endswith('.avi')]
result['endingFallbackAssets']={}
for idx in [68,71,73,75,76,77]:
    image=yj2(chunks['fbp'][idx]);require(len(image)==64000,'ending-fbp-size',idx);result['endingFallbackAssets'][f'FBP:{idx}']=dict(compressedBytes=len(chunks['fbp'][idx]),decodedBytes=len(image))
for idx in [10,11]:result['endingFallbackAssets'][f'RNG:{idx}']=dict(bytes=len(chunks['rng'][idx]),nestedFirstOffset=u32(chunks['rng'][idx]))
(dest/'pal98-completeness-local.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in result.items() if k in ['counts','issues','mapDecodedCount','messageAudit','endingOpcodePositions']},ensure_ascii=True,indent=2),flush=True)
