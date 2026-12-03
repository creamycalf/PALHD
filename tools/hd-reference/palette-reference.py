"""Decode original sprite references using their actual scene palette.

This only decodes original binary data. Generated images are never processed.
"""
from extract import ROOT, SRC, chunk, u16, yj2
from catalog import rle
from PIL import Image
import argparse, json, hashlib

def export(archive, index, palette_index, columns):
    packed=chunk((SRC/f'{archive}.mkf').read_bytes(),index)
    data=bytes(yj2(packed)) if archive in ('mgo','abc','f','fire','fbp') else packed
    colors=chunk((SRC/'pat.mkf').read_bytes(),palette_index)
    palette=[tuple(v<<2 for v in colors[i:i+3]) for i in range(0,768,3)]
    catalog=json.loads((ROOT/f'resources/pal98-catalog/{archive}/manifest.json').read_text('utf8'))
    group=next(g for g in catalog['assets'] if g['chunk']==index)
    if archive=='fbp':
        assert len(data)==64000
        im=Image.frombytes('P',(320,200),data)
        im.putpalette([c for color in palette for c in color])
        out=ROOT/f'resources/pal98-reference/fbp-{index}-palette-{palette_index}.png'
        im.convert('RGBA').save(out)
        out.with_suffix('.json').write_text(json.dumps({'referenceOnly':True,'palette':palette_index,'sourceChunkSHA256':hashlib.sha256(packed).hexdigest(),'sourceSize':[320,200]},indent=2),'utf8')
        print(out)
        return
    frames=[rle(data,u16(data,f['frame']*2)*2,palette) for f in group['frames']]
    cw=max(im.width for im in frames)+16;ch=max(im.height for im in frames)+16
    atlas=Image.new('RGBA',(cw*columns,ch*((len(frames)+columns-1)//columns)))
    entries=[]
    for i,(frame,im) in enumerate(zip(group['frames'],frames)):
        x=i%columns*cw+(cw-im.width)//2;y=i//columns*ch+ch-8-im.height
        atlas.paste(im,(x,y));entries.append({'id':frame['id'],'rect':[x,y,im.width,im.height]})
    out=ROOT/f'resources/pal98-reference/{archive}-{index}-palette-{palette_index}.png'
    atlas.save(out)
    out.with_suffix('.json').write_text(json.dumps({'referenceOnly':True,'palette':palette_index,
        'columns':columns,'cellSize':[cw,ch],'sourceChunkSHA256':hashlib.sha256(packed).hexdigest(),
        'frames':entries},indent=2),'utf8')
    print(out)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('chunk',type=int)
    p.add_argument('--palette',type=int,required=True);p.add_argument('--columns',type=int,default=3)
    a=p.parse_args();export(a.archive,a.chunk,a.palette,a.columns)
