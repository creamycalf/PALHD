"""Decode original presentation assets without changing game resources.

PNG files are reference extractions, never labelled HD. Atlas cell coordinates
retain the exact source-frame size and anchor, so replacements cannot change
the engine's collision or animation timing. Resumable per-archive manifests.
"""
from extract import ROOT, SRC, chunk, u16, u32, yj2
from pathlib import Path
from PIL import Image
import argparse, hashlib, json, math, struct

OUT = ROOT / 'resources/pal98-catalog'
CATEGORIES = {'mgo':'world-actors', 'abc':'battle-enemies', 'f':'battle-party',
              'fire':'battle-effects', 'rgm':'portraits', 'ball':'items',
              'gop':'map-tiles', 'fbp':'backgrounds', 'data':'interface'}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def rle(data, offset, palette):
    p = offset + (4 if data[offset:offset+4] == b'\x02\0\0\0' else 0)
    w, h = u16(data,p), u16(data,p+2)
    if not (0 < w <= 640 and 0 < h <= 640):
        raise ValueError(f'invalid frame size {w}x{h}')
    p += 4
    pixels = bytearray(w*h*4)
    pos = 0
    while pos < w*h:
        run = data[p]; p += 1
        if run & 128 and run <= 128+w:
            pos += run-128
        else:
            if pos+run > w*h or p+run > len(data):
                raise ValueError('truncated RLE')
            for c in data[p:p+run]:
                pixels[pos*4:pos*4+4] = bytes((*palette[c],255))
                pos += 1
            p += run
        if run == 0:
            raise ValueError('zero RLE run')
    if pos > w*h:
        raise ValueError('RLE skip overflow')
    return Image.frombytes('RGBA',(w,h),bytes(pixels))

def export_archive(name, force=False):
    folder=OUT/name; folder.mkdir(parents=True,exist_ok=True)
    source=(SRC/f'{name}.mkf').read_bytes()
    existing=folder/'manifest.json'
    if existing.exists() and not force:
        old=json.loads(existing.read_text('utf-8'))
        if old['sourceSHA256']==digest(source):
            return old
    colors=chunk((SRC/'pat.mkf').read_bytes(),0)
    palette=[tuple(v<<2 for v in colors[i:i+3]) for i in range(0,768,3)]
    count=u32(source)//4-1
    manifest=dict(archive=name,category=CATEGORIES[name],sourceSHA256=digest(source),
                  palette=0,referenceOnly=True,slots=count,assets=[],errors=[])
    for index in range(count):
        if name=='data' and index not in [9,10,12]: continue
        packed=chunk(source,index)
        if not packed: continue
        try:
            data=bytes(yj2(packed)) if name in ['mgo','abc','f','fire','fbp'] else packed
            frames=[]
            if name=='fbp':
                if len(data)!=64000: raise ValueError(f'FBP size {len(data)}')
                im=Image.frombytes('P',(320,200),data)
                im.putpalette([c for color in palette for c in color])
                frames=[(0,im.convert('RGBA'))]
            elif name in ['ball','rgm']:
                frames=[(0,rle(data,0,palette))]
            else:
                # Last offset is usually a sentinel; the original engine also
                # permits an extra frame for legacy malformed sprite groups.
                for frame in range(u16(data)-1):
                    offset=u16(data,frame*2)*2
                    if offset==0x18444: offset &= 65535
                    if offset>=len(data): continue
                    frames.append((frame,rle(data,offset,palette)))
                # SDLPAL tolerates the extra offset slot for specific broken
                # sprites; in ordinary archives it is the RLE header itself.
                frame=u16(data)-1
                offset=u16(data,frame*2)*2
                if offset==0x18444: offset &= 65535
                if offset>=u16(data)*2 and offset<len(data):
                    try: frames.append((frame,rle(data,offset,palette)))
                    except (ValueError,IndexError,struct.error): pass
            if not frames: raise ValueError('no frames')
            cw=max(im.width for _,im in frames)+8
            ch=max(im.height for _,im in frames)+8
            columns=min(12,len(frames)); rows=math.ceil(len(frames)/columns)
            atlas=Image.new('RGBA',(columns*cw,rows*ch))
            entries=[]
            for slot,(frame,im) in enumerate(frames):
                x=slot%columns*cw+(cw-im.width)//2
                y=slot//columns*ch+ch-4-im.height
                atlas.alpha_composite(im,(x,y))
                entries.append(dict(id=f'{name}:{index}:{frame}',frame=frame,
                                    rect=[x,y,im.width,im.height],
                                    sourceSize=[im.width,im.height],
                                    anchor=[im.width//2,im.height]))
            filename=f'{index:04d}.png'; atlas.save(folder/filename)
            manifest['assets'].append(dict(chunk=index,sourceSHA256=digest(packed),
                decodedSHA256=digest(data),atlas=f'{name}/{filename}',
                atlasSize=list(atlas.size),cellSize=[cw,ch],columns=columns,
                frames=entries))
        except Exception as error:
            manifest['errors'].append(dict(chunk=index,error=str(error)))
        if index%50==0: print(name,index,'/',count,flush=True)
    manifest['frameCount']=sum(len(a['frames']) for a in manifest['assets'])
    existing.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),'utf-8')
    print(name,'complete',len(manifest['assets']),'groups',manifest['frameCount'],
          'frames',len(manifest['errors']),'errors',flush=True)
    return manifest

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--archives',nargs='+',default=list(CATEGORIES))
    parser.add_argument('--force',action='store_true')
    args=parser.parse_args()
    for name in args.archives: export_archive(name,args.force)
    manifests=[json.loads(p.read_text('utf-8')) for p in OUT.glob('*/manifest.json')]
    summary=dict(referenceOnly=True,archives=[{k:m[k] for k in
        ['archive','category','sourceSHA256','slots','frameCount','errors']} for m in manifests],
        totalFrames=sum(m['frameCount'] for m in manifests))
    (OUT/'manifest.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),'utf-8')
