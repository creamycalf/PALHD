"""Build a scene palette from named rectangles and check matched samples with CIE76."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

MATERIALS = ('地面','草','花','墙','屋瓦','木作','布幌','水')


def lab(rgb):
    s = np.asarray(rgb, dtype=float) / 255
    linear = np.where(s <= .04045, s/12.92, ((s+.055)/1.055)**2.4)
    xyz = linear @ np.array([[.4124564,.2126729,.0193339],
                             [.3575761,.7151522,.1191920],
                             [.1804375,.0721750,.9503041]])
    v = xyz / [.95047,1,1.08883]
    f = np.where(v > (6/29)**3, np.cbrt(v), v/(3*(6/29)**2)+4/29)
    x,y,z = f
    return np.array([116*y-16,500*(x-y),200*(y-z)])


def sample(im, regions):
    if not regions or set(regions)-set(MATERIALS):
        raise ValueError('expected one or more named material regions')
    samples = {}
    for material, boxes in regions.items():
        if not boxes:
            raise ValueError('no sample '+material)
        samples[material] = []
        for x,y,w,h in boxes:
            if not (0<=x<x+w<=im.width and 0<=y<y+h<=im.height):
                raise ValueError('outside image '+material)
            rgba = np.asarray(im.crop((x,y,x+w,y+h)).convert('RGBA'))
            pixels = rgba[rgba[:,:,3]==255,:3]
            if not len(pixels):
                raise ValueError('transparent sample '+material)
            rgb = np.median(pixels,axis=0)
            samples[material].append(dict(rgb=rgb.tolist(),lab=lab(rgb).tolist()))
    return samples


def compare(im, card, limit=12):
    if not math.isfinite(limit) or limit<0 or list(im.size)!=card['size']:
        raise ValueError('threshold or size')
    now = sample(im,card['regions'])
    delta = {name:[round(float(np.linalg.norm(np.subtract(a['lab'],b['lab']))),5)
                   for a,b in zip(rows,card['samples'][name],strict=True)]
             for name,rows in now.items()}
    return dict(passed=all(max(v)<=limit for v in delta.values()),deltaE76=delta,threshold=limit)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path)
    p.add_argument('card',type=Path)
    p.add_argument('--build',type=Path,help='JSON material -> [[x,y,width,height], ...] in image pixels')
    p.add_argument('--limit',type=float,default=12)
    a=p.parse_args()
    with Image.open(a.image) as im:
        if a.build:
            regions=json.loads(a.build.read_bytes())
            card=dict(image=str(a.image),sha256=hashlib.sha256(a.image.read_bytes()).hexdigest(),
                      size=list(im.size),regions=regions,samples=sample(im,regions))
            a.card.parent.mkdir(exist_ok=True,parents=True)
            with a.card.open('x',encoding='utf8') as f:
                json.dump(card,f,ensure_ascii=False,indent=2)
        result=compare(im,json.loads(a.card.read_bytes()),a.limit)
    print(json.dumps(result,ensure_ascii=False))
    return 0 if result['passed'] else 1


if __name__=='__main__':
    raise SystemExit(main())
