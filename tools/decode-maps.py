import sys,struct,json,pathlib,importlib.util
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'vendor/python-libs'))
import lzokay,numpy as np
from PIL import Image,ImageDraw
def u16(b,p):return struct.unpack_from('<H',b,p)[0]
def u32(b,p):return struct.unpack_from('<I',b,p)[0]
def map_entries(b):
    p=u32(b,0);out=[]
    while p+16<=len(b) and u32(b,p):
        off,size,number,_=struct.unpack_from('<4I',b,p);out.append((off,size,number));p+=16
    return out
def background(b):
    if b[:4]!=b'MSF3':raise ValueError('MSF3 expected')
    cols,rows,tile,_=struct.unpack_from('<4H',b,0x104);rows*=u32(b,0x10c)
    ids=np.frombuffer(b,dtype='<u4',count=cols*rows,offset=0x118)
    p=u32(b,0x3c);n=u32(b,p);expected=u32(b,p+8)
    parts=[]
    for i in range(n):
        off,size=struct.unpack_from('<2I',b,p+16+i*8)
        # The header stores the total size; each block fills at most block_size.
        block_size=u32(b,p+4)
        remaining=min(block_size,expected-i*block_size)
        parts.append(lzokay.decompress(b[off:off+size],remaining))
    pixels=np.frombuffer(b''.join(parts),dtype='<u2').reshape(-1,tile,tile)
    tiled=pixels[ids].reshape(rows,cols,tile,tile).transpose(0,2,1,3).reshape(rows*tile,cols*tile)
    rgb=np.stack([((tiled>>10)&31)*255//31,((tiled>>5)&31)*255//31,(tiled&31)*255//31],axis=2).astype('uint8')
    return Image.fromarray(rgb)
if __name__=='__main__':
    out=ROOT/'resources/yuhang';out.mkdir(exist_ok=True)
    b=(ROOT/'resources/newpal/huge.lmf').read_bytes();items=map_entries(b);print('maps',len(items))
    thumbs=[];meta=[]
    for idx,(off,size,n) in enumerate(items[:40]):
        try:
            im=background(b[off:off+size]);meta.append(dict(index=idx,number=n,width=im.width,height=im.height))
            im.save(out/f'map-{idx}.webp',quality=92)
            thumb=im.copy();thumb.thumbnail((300,220));cell=Image.new('RGB',(320,250),'#243434');cell.paste(thumb,((320-thumb.width)//2,0));ImageDraw.Draw(cell).text((10,230),f'{idx} / {im.width} x {im.height}',fill='white');thumbs.append(cell)
            print(idx,im.size)
        except Exception as e: print('FAIL',idx,str(e))
    sheet=Image.new('RGB',(320*5,250*((len(thumbs)+4)//5)),'#172323')
    for i,t in enumerate(thumbs):sheet.paste(t,((i%5)*320,(i//5)*250))
    sheet.save(out/'contact.jpg');(out/'maps.json').write_text(json.dumps(meta,indent=2))
