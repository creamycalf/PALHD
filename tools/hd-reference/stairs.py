"""Export verified inn stair instructions directly from SSS.MKF chunk 4."""
from extract import *
from collections import deque
if __name__=='__main__':
    scripts=chunk((SRC/'sss.mkf').read_bytes(),4)
    mask=Image.open(OUT/'map-10-walkable.png');rgb=Image.open(OUT/'map-10-composite.png').convert('RGB');w,h=mask.size
    def reachable(start):
        seen={tuple(start)};q=deque(seen)
        while q:
            x,y=q.popleft()
            for p in [(x+1,y),(x-1,y),(x,y+1),(x,y-1)]:
                a,b=p
                if 0<=a<w and 0<=b<h and p not in seen and mask.getpixel(p)>0 and rgb.getpixel(p)!=(0,0,0):seen.add(p);q.append(p)
        return seen
    lower=reachable([480,280]);upper=reachable([784,248]);out=[]
    for name,eid,entry,end,event,world,fromComponent,toComponent in [('up',47,35655,35681,[464,200],[1248,1456],lower,upper),('down',48,35682,35708,[384,112],[1168,1368],upper,lower)]:
        commands=[];steps=[];direction=None
        for ip in range(entry,end+1):
            op,a,b,c=struct.unpack_from('<4H',scripts,ip*8);commands.append(dict(ip=ip,opcode=op,operands=[a,b,c]))
            if op==0x15:direction=a
            if op==0x6e:steps.append(dict(dx=a-65536 if a>=32768 else a,dy=b-65536 if b>=32768 else b,layer=c*8,waitFrames=1))
        delta=[sum(s['dx'] for s in steps),sum(s['dy'] for s in steps)];dest=[event[i]+delta[i] for i in range(2)]
        assert len(steps)==12 and tuple(event) in fromComponent and tuple(dest) in toComponent
        out.append(dict(id=name,eventId=eid,sceneNumber=4,mapId=10,state=1,triggerMode=4,eventPoint=event,eventWorld=world,scriptEntry=entry,scriptEndInclusive=end,direction=direction,steps=steps,totalDelta=delta,layer=0,destinationFromEventCenter=dest,verifiedSourcePoint=event,verifiedDestinationPoint=dest,sourceReachableFromFloorSpawn=True,destinationReachableFromOtherFloorSpawn=True,commands=commands))
    result=dict(source='SSS.MKF chunk0 event47/48; chunk4 scripts35655..35681 and35682..35708; SDLPAL script.c op0x15/0x6E/0x09; play.c touch trigger',worldToCropOffset=[-784,-1256],triggerRule='state>0 && abs(playerX-eventX)+2*abs(playerY-eventY)<16',movementRule='Each step adds signed dx/dy to current party world position and sets wLayer=operand2*8; no MAP collision check. Do not snap unless demo deliberately selects event center.',waitRule='0x09 with first operand0 waits one FRAME_TIME; no continuous touch triggers while sequence is locked.',stairs=out,connectivityCheck=dict(method='four-neighbor pixel BFS over original MAP collision mask intersect non-black rendered background',lowerSpawn=[480,280],upperSpawn=[784,248],lowerComponentPixels=len(lower),upperComponentPixels=len(upper),componentsDisjoint=not bool(lower&upper)))
    (OUT/'inn-stairs.json').write_text(json.dumps(result,indent=2));print('verified stairs exported')
