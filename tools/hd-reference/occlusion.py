"""Export original map collision and cover-tile metadata for room/hall demos."""
from room import *
SCENES=[('xiaoyao-room',12,[1088,184,1616,504]),('map-10',10,[800,1288,1648,1807])]
if __name__=='__main__':
    mb=(SRC/'map.mkf').read_bytes();gb=(SRC/'gop.mkf').read_bytes();palettebytes=chunk((SRC/'pat.mkf').read_bytes(),0)
    palette=[tuple(v<<2 for v in palettebytes[i:i+3]) for i in range(0,768,3)]
    for name,mapid,box in SCENES:
        offset=[16-box[0],32-box[1]];w,h=box[2]-box[0],box[3]-box[1]
        data=yj2(chunk(mb,mapid));sprite=chunk(gb,mapid);rows=[];mask=Image.new('L',(w,h));pix=mask.load()
        for py in range(h):
            row=[]
            for px in range(w):
                x,y,sh=map_cell(px-offset[0],py-offset[1]);ok=0<=x<64 and 0<=y<128 and not(u32(data,((y*64+x)*2+sh)*4)&0x2000)
                row.append(int(ok));pix[px,py]=255 if ok else 0
            rows.append(row)
        mask.save(OUT/f'{name}-walkable.png');(OUT/f'{name}-walkable.json').write_text(json.dumps(dict(width=w,height=h,rows=rows,meaning='1=walkable; original MAP 0x2000; no NPC collision or display crop boundary'),separators=(',',':')))
        images={};tiles=[];tileDir=OUT/f'tiles-{mapid}';tileDir.mkdir(exist_ok=True)
        for y in range(128):
            for sh in range(2):
                for x in range(64):
                    word=u32(data,((y*64+x)*2+sh)*4)
                    for layer in range(2):
                        d=word>>(layer*16);tid=((d&255)|((d>>4)&256))-layer;height=(d>>8)&15
                        if tid not in images:images[tid]=tile(sprite,tid,palette)
                        im=images[tid]
                        if not im:continue
                        px=x*32+sh*16-16+offset[0];py=y*16+sh*8-8+offset[1]
                        if px>=w or py>=h or px+im.width<=0 or py+im.height<=0:continue
                        path=f'tiles-{mapid}/tile-{tid}.png';im.save(OUT/path)
                        coverY=y*16+sh*8+7-im.height+offset[1]
                        tiles.append(dict(x=x,y=y,h=sh,layer=layer,tileId=tid,height=height,image=path,width=im.width,pixelHeight=im.height,baseRect=[px,py,im.width,im.height],coverRect=[px,coverY,im.width,im.height],sortYWorld=y*16+sh*8+7+layer+height*8))
        result=dict(mapId=mapid,width=w,height=h,worldToCropOffset=offset,tiles=tiles,source='SDLPAL scene.c PAL_CalcCoverTiles/PAL_SceneDrawSprites, map.c PAL_MapGetTileHeight')
        (OUT/f'{name}-occlusion.json').write_text(json.dumps(result,separators=(',',':')))
        print(name,'tiles',len(tiles),'coverable',sum(t['height']>0 for t in tiles),flush=True)
    portals=dict(roomExit=dict(eventId=4,script=59,sourcePoint=[80,232],destinationPoint=[784,248],fromWorld=[1152,384],toWorld=[1568,1504],initialState=0),hallToRoom=dict(eventId=51,script=55,sourcePoint=[832,224],destinationPoint=[128,208],fromWorld=[1616,1480],toWorld=[1200,360],initialState=1),note='Trigger enablement normally belongs to original script state; direct enabling in a demo is authored wiring.')
    (OUT/'room-hall-portals.json').write_text(json.dumps(portals,indent=2))
