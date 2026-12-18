"""Validate static layers against the finished artwork and original walking/event geometry."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'pal-25d/tools'))
import deco_mask

COLORS = [0,0x00ff00,0x80ff00,0x0000ff,0x00ffff,0xffffff,0xff8000,0xff00ff,0x8000ff]


def original_mask(n, box, size):
    x,y,w,h=box
    if w<=0 or h<=0 or w*size[1]!=h*size[0] or not (-w<x<2048 and -h<y<2048):
        raise ValueError('invalid world extent')
    walk,_,_,blocked=deco_mask.walk_mask(n)
    mask=Image.fromarray((walk | ~blocked).astype('uint8')*255)
    draw=ImageDraw.Draw(mask)
    for px,py in deco_mask.event_points(n)[0]:
        draw.polygon([(px-16,py),(px,py-8),(px+16,py),(px,py+8)],fill=255)
    return mask.crop((x,y,x+w,y+h)).resize(size,Image.Resampling.NEAREST)


def inspect(base,fg,final,glow,dyn,protected,tolerance=1):
    if any(im.size!=base.size for im in (fg,final,glow,dyn,protected)):
        raise ValueError('layer size mismatch')
    if fg.mode!='RGBA' or glow.mode!='L' or dyn.mode!='RGB' or protected.mode not in ('L','1'):
        raise ValueError('expected RGBA foreground, L glow, RGB dynamics and monochrome protection')
    if not 0<=tolerance<=2:
        raise ValueError('tolerance must be 0..2')
    mismatches=illegal=overlap=maxerr=0
    for y in range(0,base.height,256):
        rect=(0,y,base.width,min(y+256,base.height))
        merged=Image.alpha_composite(base.crop(rect).convert('RGBA'),fg.crop(rect))
        diff=np.abs(np.asarray(merged,dtype=np.int16)-np.asarray(final.crop(rect).convert('RGBA')))
        mismatches+=int((diff.max(axis=2)>tolerance).sum())
        maxerr=max(maxerr,int(diff.max()))
        rgb=np.asarray(dyn.crop(rect),dtype=np.uint32)
        codes=(rgb[:,:,0]<<16)|(rgb[:,:,1]<<8)|rgb[:,:,2]
        illegal+=int((~np.isin(codes,COLORS)).sum())
        active=(codes!=0)|(np.asarray(glow.crop(rect))>0)
        overlap+=int((active & (np.asarray(protected.crop(rect))>0)).sum())
    return dict(passed=not (mismatches or illegal or overlap),compositeErrors=mismatches,
                maxChannelError=maxerr,unknownColors=illegal,protectedPixelsCovered=overlap)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('base',type=Path)
    p.add_argument('final',type=Path)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--map',type=int)
    g.add_argument('--protected',type=Path,help='combined walk and actor mask, nonzero is protected')
    p.add_argument('--box',nargs=4,type=int,metavar=('X','Y','W','H'))
    p.add_argument('--tolerance',type=int,default=1)
    a=p.parse_args()
    if (a.map is not None)!=(a.box is not None):
        p.error('use --map and --box together')
    base=Image.open(a.base)
    def layer(name):
        return Image.open(a.base.with_name(a.base.stem+'-'+name+'.png'))
    mask=Image.open(a.protected) if a.protected else original_mask(a.map,a.box,base.size)
    result=inspect(base,layer('fg'),Image.open(a.final),layer('glow'),layer('dyn'),mask,a.tolerance)
    print(json.dumps(result))
    return 0 if result['passed'] else 1


if __name__=='__main__':
    raise SystemExit(main())
