"""Read-only TSW/ABCD extraction. Header/RLE layout verified with REA against TSW.dll.
Outputs only selected local assets; proprietary inputs are never uploaded.
"""
import sys, struct, json, pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'vendor/python-libs'))
import lzokay
from PIL import Image
def u16(b,p): return struct.unpack_from('<H',b,p)[0]
def u32(b,p): return struct.unpack_from('<I',b,p)[0]
def entries(b):
    n=u32(b,24)
    if 28+n*44>len(b): raise ValueError('Bad directory')
    for i in range(n):
        p=28+i*44
        name=b[p:p+20].split(b'\0')[0].decode('big5',errors='replace')
        if not name: continue
        if u32(b,p+28)!=i+1: break
        size,off=u32(b,p+20),u32(b,p+24)
        if off+size>len(b): raise ValueError('Entry out of bounds')
        yield dict(index=i,name=name,size=size,offset=off)
def frame(b,idx=0):
    if u16(b,4)!=0xabcd: raise ValueError('Not ABCD')
    n=u16(b,6); depth=u16(b,8)&255
    if idx>=n or depth not in (16,24):raise ValueError('Unsupported frame/depth')
    p=12+idx*36
    off,comp,size=u32(b,p),u32(b,p+4),u32(b,p+8)
    w,h=u16(b,p+32),u16(b,p+34)
    if not 0<w*h<=16000000 or off+comp>len(b):raise ValueError('Bad frame bounds')
    data=lzokay.decompress(b[off:off+comp],size)
    if u16(data,0)!=65535:raise ValueError('Not RLE')
    pixels=bytearray(w*h*4);cursor=8;out=0
    while u16(data,cursor):
        cursor+=2
        while True:
            run=u16(data,cursor);cursor+=2
            if not run:break
            count=run&0x3fff
            if out+count>w*h:raise ValueError('RLE output overflow')
            if run&0xc000:out+=count
            else:
                for _ in range(count):
                    c=u16(data,cursor);cursor+=2
                    pixels[out*4:out*4+4]=bytes(((c>>10&31)*255//31,(c>>5&31)*255//31,(c&31)*255//31,255));out+=1
    if out!=w*h:raise ValueError(f'Incomplete pixels {out}/{w*h}')
    return Image.frombytes('RGBA',(w,h),bytes(pixels))
if __name__=='__main__':
    out=ROOT/'resources/newpal-preview';out.mkdir(exist_ok=True)
    catalog=[]
    for filename in ['all_char.tsw','all_map1.tsw','all_map2.tsw','all_sys.tsw']:
        b=(ROOT/'resources/newpal'/filename).read_bytes()
        listed=list(entries(b));catalog.extend(dict(e,archive=filename) for e in listed)
        selected=[e for e in listed if any(s in e['name'] for s in ['逍','靈','灵','客棧','客栈','余杭'])][:55] or listed[:3]
        for e in selected:
            try:
                img=frame(b[e['offset']:e['offset']+e['size']]);dest=out/f'{filename}-{e["index"]}.png';img.save(dest)
                print(e['name'],img.size,dest.name)
                if filename=='all_char.tsw' and e['index'] in [248,249,251,252,253,254,255]:
                    raw=b[e['offset']:e['offset']+e['size']]
                    for f in range(u16(raw,6)):
                        frame(raw,f).save(out/f'hero-{e["index"]}-{f}.png')
            except Exception as err:print('FAIL',filename,e['index'],e['name'],str(err))
    (out/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2),encoding='utf-8')
