"""Lossless native RNG delta decode for cinematic reference/auditing only."""
from pathlib import Path
from PIL import Image,ImageDraw
import hashlib,json,struct
from extract import ROOT,SRC,chunk,u32,yj2
OUT=ROOT/'resources/pal98-catalog/rng';OUT.mkdir(parents=True,exist_ok=True)
def blit(data,pixels,mask):
    ptr=0;dst=0
    def word():
        nonlocal ptr
        value=struct.unpack_from('<H',data,ptr)[0];ptr+=2;return value
    while ptr<len(data):
        op=data[ptr];ptr+=1
        if op in (0,0x13):break
        if op==2:dst+=2;continue
        if op==3:dst+=(data[ptr]+1)*2;ptr+=1;continue
        if op==4:dst+=(word()+1)*2;continue
        if 6<=op<=10:n=(op-5)*2;values=data[ptr:ptr+n];ptr+=n
        elif op==11:n=(data[ptr]+1)*2;ptr+=1;values=data[ptr:ptr+n];ptr+=n
        elif op==12:n=(word()+1)*2;values=data[ptr:ptr+n];ptr+=n
        elif 13<=op<=16:n=(op-11)*2;values=data[ptr:ptr+2]*(n//2);ptr+=2
        elif op==17:n=(data[ptr]+1)*2;ptr+=1;values=data[ptr:ptr+2]*(n//2);ptr+=2
        elif op==18:n=(word()+1)*2;values=data[ptr:ptr+2]*(n//2);ptr+=2
        else:raise ValueError(f'unknown RNG opcode {op}')
        if len(values)!=n or dst+n>64000:raise ValueError('RNG bounds')
        pixels[dst:dst+n]=values;mask[dst:dst+n]=b'\xff'*n;dst+=n
    return pixels,mask
b=(SRC/'rng.mkf').read_bytes();palette_file=(SRC/'pat.mkf').read_bytes();assets=[];errors=[]
for number in range(u32(b)//4-1):
    group=chunk(b,number)
    if not group:continue
    palette_id={3:2,6:3,10:8}.get(number,0)
    palette=[v<<2 for v in chunk(palette_file,palette_id)[:768]]
    folder=OUT/f'{number:02d}';folder.mkdir(exist_ok=True);pixels=bytearray(64000);mask=bytearray(64000);frames=[];unique={}
    try:
        count=u32(group)//4-1
        for frame in range(count):
            raw=chunk(group,frame)
            if not raw:frames.append({'frame':frame,'empty':True});continue
            blit(yj2(raw),pixels,mask);im=Image.frombytes('P',(320,200),bytes(pixels));im.putpalette(palette);rgba=im.convert('RGBA');rgba.putalpha(Image.frombytes('L',(320,200),bytes(mask)));path=folder/f'{frame:04d}.png';rgba.save(path)
            digest=hashlib.sha256(bytes(pixels)+bytes(mask)).hexdigest();unique.setdefault(digest,frame)
            frames.append({'frame':frame,'file':str(path.relative_to(OUT)).replace('\\','/'),'pixelMaskSHA256':digest,'duplicateOf':unique[digest],'writtenPixels':sum(bool(v) for v in mask)})
        valid=[f for f in frames if not f.get('empty')];selected=[valid[round(i*(len(valid)-1)/11)] for i in range(12)] if valid else []
        sheet=Image.new('RGB',(1280,648),'#182c28');draw=ImageDraw.Draw(sheet)
        for i,entry in enumerate(selected):
            im=Image.open(OUT/entry['file']);x=i%4*320;y=i//4*216;sheet.paste(im,(x,y),im);draw.text((x+4,y+201),str(entry['frame']),fill='white')
        sheet.save(OUT/f'{number:02d}-overview.png');assets.append({'chunk':number,'palette':palette_id,'frames':frames,'uniqueFrames':len(unique),'sourceSHA256':hashlib.sha256(group).hexdigest()});print(number,len(valid),len(unique),flush=True)
    except Exception as error:errors.append({'chunk':number,'error':str(error)});print('FAILED',number,error,flush=True)
(OUT/'manifest.json').write_text(json.dumps({'referenceOnly':True,'archive':'rng','category':'cinematics','sourceSHA256':hashlib.sha256(b).hexdigest(),'slots':u32(b)//4-1,'frameCount':sum(sum(not f.get('empty') for f in g['frames']) for g in assets),'paletteNote':'RNG3=PAT2 from script22110; RNG6=PAT3 from main.c; RNG10=PAT8 from ending.c; other references use PAT0. Runtime palette remains authoritative.','assets':assets,'errors':errors},indent=2),'utf8')
if errors:raise SystemExit(1)
