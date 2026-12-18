"""主角走路帧核对：按原引擎步态（scene.c:663，帧 = 方向*3 + [1,0,2,0]）把 manifest 里当前登记的高清帧拼成对照表和动图。只读。
用法：py -3.11 pal-25d/tools/hero_gait_sheet.py [--mgo 2,3,7]
"""
from pathlib import Path
import json, argparse
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[2]; R = ROOT / 'resources/pal98-hd'
OUT = ROOT / 'pal-25d/qa/hero-walk-2026-12-06'
S = 3; CW, CH = 40 * S, 64 * S
DIRS = ['左下', '左上', '右上', '右下']

def assets():
    a = {}
    for mf in [R / 'actors/npc/manifest.json', R / 'manifest.json']:
        for k, v in json.loads(mf.read_text(encoding='utf-8'))['assets'].items():
            if k.startswith('mgo:'): a[k] = v   # 后读的总 manifest 优先，和游戏一致
    return a

def cell(v):
    im = Image.open(R / v['image']).convert('RGBA'); x, y, w, h = v['sourceRect']; c = im.crop((x, y, x + w, y + h))
    lw, lh = v['logicalSize']; bx0, by0, bx1, by1 = v.get('spriteBounds', [0, 0, lw, lh])
    c = c.resize((max(1, round((bx1 - bx0) * S)), max(1, round((by1 - by0) * S))), Image.LANCZOS)
    ax, ay = v.get('anchor', [lw / 2, lh]); cv = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
    cv.alpha_composite(c, (round((20 - ax + bx0) * S), round((60 - ay + by0) * S))); return cv

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--mgo', default='2,3,7'); a = ap.parse_args(); A = assets()
    for n in [int(v) for v in a.mgo.split(',')]:
        sheet = Image.new('RGB', (CW * 4 + 80, CH * 4 + 10), (88, 96, 78)); d = ImageDraw.Draw(sheet); gif = []
        for di in range(4):
            seq = [di * 3 + k for k in (1, 0, 2, 0)]
            d.text((4, di * CH + CH // 2), DIRS[di], fill=(255, 255, 0))
            for j, f in enumerate(seq):
                v = A.get(f'mgo:{n}:{f}')
                if v: sheet.paste(cell(v), (80 + j * CW, di * CH), cell(v)); d.text((84 + j * CW, di * CH + 4), f'帧{f} {v["image"].split("/")[-2]}', fill=(255, 255, 255))
        for k in (1, 0, 2, 0):
            fr = Image.new('RGBA', (CW * 4, CH), (88, 96, 78, 255))
            for di in range(4):
                v = A.get(f'mgo:{n}:{di * 3 + k}')
                if v: fr.alpha_composite(cell(v), (di * CW, 0))
            gif.append(fr.convert('RGB'))
        sheet.save(OUT / f'mgo{n}-gait.png'); gif[0].save(OUT / f'mgo{n}-walk.gif', save_all=True, append_images=gif[1:], duration=150, loop=0)
        print(OUT / f'mgo{n}-gait.png')

if __name__ == '__main__': main()
