"""Losslessly extract original FBP references; never processes generated art."""
from pathlib import Path
from PIL import Image
import json, sys
ROOT=Path(__file__).resolve().parents[2]
catalog=json.loads((ROOT/'resources/pal98-catalog/fbp/manifest.json').read_text('utf8'))
for chunk in map(int,sys.argv[1:]):
    asset=next(a for a in catalog['assets'] if a['chunk']==chunk)
    x,y,w,h=asset['frames'][0]['rect']
    Image.open(ROOT/'resources/pal98-catalog'/asset['atlas']).crop((x,y,x+w,y+h)).save(ROOT/f'resources/pal98-reference/fbp-{chunk}-reference.png')
    print(chunk)
