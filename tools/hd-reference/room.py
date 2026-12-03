"""Extract Xiao Yao room, original collision, scene/event references and hero frames."""
from extract import *
BOX=[1088,184,1616,504]
OFFSET=[16-BOX[0],32-BOX[1]]
def map_cell(wx,wy):
    x,y,h=wx//32,wy//16,0;xr,yr=wx%32,wy%16
    if xr+yr*2>=16:
        if xr+yr*2>=48:x+=1;y+=1
        elif 32-xr+yr*2<16:x+=1
        elif 32-xr+yr*2<48:h=1
        else:y+=1
    return x,y,h
if __name__=='__main__':
    OUT.mkdir(exist_ok=True);extract(12);extract(10)
    for layer in ['base','foreground','composite']:
        Image.open(OUT/f'map-12-{layer}-full.png').crop(BOX).save(OUT/f'xiaoyao-room-{layer}.png')
    meta=json.loads((OUT/'map-12.json').read_text());meta.update(cropBox=BOX,cropSize=[528,320],worldToRoomOffset=OFFSET,label='逍遥房间（MAP chunk 12 内右上房间）')
    blocks=json.loads((OUT/'map-12-collision.json').read_text())
    mask=Image.new('L',(528,320));pix=mask.load();walkable=[]
    for py in range(320):
        row=[]
        for px in range(528):
            x,y,h=map_cell(px-OFFSET[0],py-OFFSET[1]);ok=0<=x<64 and 0<=y<128 and not blocks[y*2+h][x]
            pix[px,py]=255 if ok else 0;row.append(1 if ok else 0)
        walkable.append(row)
    mask.save(OUT/'xiaoyao-room-walkable.png')
    (OUT/'xiaoyao-room-walkable.json').write_text(json.dumps(dict(width=528,height=320,rows=walkable,meaning='1=walkable, 0=blocked; original MAP tile flag 0x2000; excludes event-object collision'),separators=(',',':')))
    sss=(SRC/'sss.mkf').read_bytes();scenes=chunk(sss,1);events=chunk(sss,0);scripts=chunk(sss,4)
    fieldnames=['vanishTime','x','y','layer','triggerScript','autoScript','state','triggerMode','spriteNum','spriteFrames','direction','currentFrame','idleFrame','spriteOffset','autoFrames','autoIdle']
    relevant=[]
    for si in range(len(scenes)//8-1):
        mapid,enter,teleport,start=struct.unpack_from('<4H',scenes,si*8);end=u16(scenes,(si+1)*8+6)
        if mapid not in [10,12,20]:continue
        ev=[]
        for i in range(start,end):
            v=list(struct.unpack_from('<16H',events,i*32))
            for k in [0,3,6]:v[k]=v[k]-65536 if v[k]>=32768 else v[k]
            item=dict(zip(fieldnames,v));item['id']=i+1;item['roomPoint']=[v[1]+OFFSET[0],v[2]+OFFSET[1]]
            item['inRoomCrop']=0<=item['roomPoint'][0]<528 and 0<=item['roomPoint'][1]<320
            ev.append(item)
        relevant.append(dict(sceneIndexZeroBased=si,sceneNumber=si+1,mapId=mapid,onEnterScript=enter,onTeleportScript=teleport,eventStartExclusive=start,eventEndInclusive=end,events=ev))
    (OUT/'scene-events.json').write_text(json.dumps(relevant,ensure_ascii=False,indent=2),encoding='utf-8')
    # Retain source instructions around scene entry and bedroom exit as evidence only.
    ids=set([4,3545,59])
    for s in relevant:
        ids.add(s['onEnterScript'])
        for e in s['events']:
            if e['inRoomCrop']:ids.update([e['triggerScript'],e['autoScript']])
    commands={str(i):[list(struct.unpack_from('<4H',scripts,j*8)) for j in range(i,min(i+25,len(scripts)//8))] for i in sorted(ids) if i}
    (OUT/'script-excerpts.json').write_text(json.dumps(commands,indent=2))
    data=chunk((SRC/'data.mkf').read_bytes(),3);spriteid=u16(data,24)
    sprite=yj2(chunk((SRC/'mgo.mkf').read_bytes(),spriteid));palettebytes=chunk((SRC/'pat.mkf').read_bytes(),0)
    palette=[tuple(v<<2 for v in palettebytes[i:i+3]) for i in range(0,768,3)]
    frameMeta=[]
    for i in range(u16(sprite)-1):
        im=tile(sprite,i,palette)
        if im:im.save(OUT/f'hero-{i}.png');frameMeta.append(dict(index=i,width=im.width,height=im.height))
    meta['hero']=dict(role=0,source='DATA.MKF chunk3 rgwSpriteNum[0]',mgoChunk=spriteid,frames=frameMeta)
    meta['collision']=dict(source='MAP.MKF chunk12 bit 0x2000',grid='256 rows x 64 columns; row=2*y+h',pixelMask='xiaoyao-room-walkable.png',pixelData='xiaoyao-room-walkable.json',excludes='dynamic event-object collision')
    meta['spawnSuggestionRoom']=[256,144]
    (OUT/'xiaoyao-room.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8');print('room assets ready; hero',spriteid,len(frameMeta))
