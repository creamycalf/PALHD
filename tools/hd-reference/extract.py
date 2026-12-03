"""PAL98 map reference extraction; native pixels, no generated/upscaled art.
YJ2 and map/RLE geometry ported from SDLPAL yj1.c/map.c/palcommon.c (GPL-3.0).
"""
from pathlib import Path
import struct,json,re,hashlib,argparse
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'resources/pal98-runtime'
OUT=ROOT/'resources/pal98-reference'
def u16(b,p=0):return struct.unpack_from('<H',b,p)[0]
def u32(b,p=0):return struct.unpack_from('<I',b,p)[0]
def chunk(b,n):return b[u32(b,n*4):u32(b,n*4+4)]
def yj2(src):
    length=u32(src);src=src[4:];ptr=0;out=bytearray()
    text=(ROOT/'vendor/sdlpal-master/yj1.c').read_text()
    tables=[]
    for name in ['yj2_data1','yj2_data2']:
        raw=text.split(name,1)[1].split('{',1)[1].split('}',1)[0]
        tables.append([int(v,16) for v in re.findall(r'0x[0-9a-fA-F]+',raw)])
    data1,data2=tables
    # Node fields: value,weight,parent,left,right; indices emulate C pointers.
    nodes=[[i,1,0,0,0] for i in range(641)];leaves=list(range(321));nodes[640][2]=640
    for p in range(321,641):
        i=(p-321)*2;nodes[p][3:]=[i,i+1];nodes[i][2]=nodes[i+1][2]=p;nodes[p][1]=nodes[i][1]+nodes[i+1][1]
    def adjust(value):
        n=leaves[value]
        while nodes[n][0]!=640:
            t=n+1
            while nodes[n][1]==nodes[t][1]:t+=1
            t-=1
            if t!=n:
                nodes[n][2],nodes[t][2]=nodes[t][2],nodes[n][2]
                for a,b in [(n,t),(t,n)]:
                    if nodes[a][0]>320:
                        nodes[nodes[a][3]][2]=b;nodes[nodes[a][4]][2]=b
                    else:leaves[nodes[a][0]]=b
                nodes[n],nodes[t]=nodes[t],nodes[n];n=t
            nodes[n][1]+=1;n=nodes[n][2]
        nodes[n][1]+=1
    def bit():
        nonlocal ptr
        v=(src[ptr>>3]>>(ptr&7))&1;ptr+=1;return v
    while True:
        n=640
        while nodes[n][0]>320:n=nodes[n][4 if bit() else 3]
        val=nodes[n][0]
        if nodes[640][1]==0x8000:
            for i in range(321):
                if nodes[leaves[i]][1]&1:adjust(i)
            for n in nodes:n[1]>>=1
        adjust(val)
        if val>255:
            temp=sum(bit()<<i for i in range(8));tmp=temp&255
            for i in range(8,data2[tmp&15]+6):temp|=bit()<<i
            temp>>=data2[tmp&15];pos=(temp&63)|(data1[tmp]<<6)
            if pos==4095:break
            for _ in range(val-253):out.append(out[-pos-1])
        else:out.append(val)
        if len(out)>length:raise ValueError('YJ2 overflow')
    assert len(out)==length,(len(out),length)
    return out
def tile(sprite,index,palette):
    if index<0 or index>=u16(sprite)-1:return None
    p=u16(sprite,index*2)*2
    if sprite[p:p+4]==b'\x02\0\0\0':p+=4
    w,h=u16(sprite,p),u16(sprite,p+2);p+=4
    if not w*h:return None
    assert w*h<100000
    pixels=bytearray(w*h*4);pos=0
    while pos<w*h:
        run=sprite[p];p+=1
        if run&128 and run<=128+w:pos+=run-128
        else:
            for c in sprite[p:p+run]:pixels[pos*4:pos*4+4]=bytes((*palette[c],255));pos+=1
            p+=run
    return Image.frombytes('RGBA',(w,h),bytes(pixels))
def extract(index,pal=0):
    mb=(SRC/'map.mkf').read_bytes();gb=(SRC/'gop.mkf').read_bytes();pb=(SRC/'pat.mkf').read_bytes()
    raw=chunk(mb,index)
    if not raw:return None
    tiles=yj2(raw);sprite=chunk(gb,index);colors=chunk(pb,pal)
    palette=[tuple(v<<2 for v in colors[i:i+3]) for i in range(0,768,3)]
    images={i:tile(sprite,i,palette) for i in range(u16(sprite)-1)}
    layers=[Image.new('RGBA',(2080,2112)) for _ in range(2)]
    for layer,im in enumerate(layers):
        for y in range(128):
            for h in range(2):
                for x in range(64):
                    d=u32(tiles,((y*64+x)*2+h)*4)>>(16*layer)
                    tid=((d&255)|((d>>4)&256))-layer
                    t=images.get(tid)
                    if t:im.alpha_composite(t,(x*32+h*16,y*16+h*8+24))
    composite=Image.new('RGBA',layers[0].size,(0,0,0,255))
    for im in layers:composite.alpha_composite(im)
    # Crop only uniform black margins; never resize source pixels.
    rgb=composite.convert('RGB');bbox=rgb.getbbox() or (0,0,*rgb.size)
    for name,im in [('base',layers[0]),('foreground',layers[1]),('composite',composite)]:
        im.save(OUT/f'map-{index}-{name}-full.png');im.crop(bbox).save(OUT/f'map-{index}-{name}.png')
    (OUT/f'map-{index}-collision.json').write_text(json.dumps([[int(bool(u32(tiles,((y*64+x)*2+h)*4)&0x2000)) for x in range(64)] for y in range(128) for h in range(2)]))
    meta=dict(mapId=index,mapChunk=index,gopChunk=index,paletteChunk=pal,paletteMode='day, VGA channel << 2',fullSize=list(composite.size),cropBox=list(bbox),cropSize=[bbox[2]-bbox[0],bbox[3]-bbox[1]],worldOriginInFull=[16,32],sourceMapChunkSHA256=hashlib.sha256(raw).hexdigest(),nativeResolution=True,containsActors=False,containsUI=False)
    (OUT/f'map-{index}.json').write_text(json.dumps(meta,indent=2));print(meta,flush=True)
    return rgb.crop(bbox)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--maps',nargs='+',type=int,default=[1,2,3,4,5,6]);ap.add_argument('--palette',type=int,default=0);args=ap.parse_args();OUT.mkdir(exist_ok=True)
    thumbs=[]
    from PIL import ImageDraw
    for idx in args.maps:
        im=extract(idx,args.palette)
        if im:
            im.thumbnail((450,320));cell=Image.new('RGB',(470,350),'#243434');cell.paste(im,(10,10));ImageDraw.Draw(cell).text((10,332),f'Map {idx}',fill='white');thumbs.append(cell)
    sheet=Image.new('RGB',(470*3,350*((len(thumbs)+2)//3)))
    for i,im in enumerate(thumbs):sheet.paste(im,((i%3)*470,(i//3)*350))
    sheet.save(OUT/'contact.jpg')
