"""路人画风总览（2026-12-07，用户：路人里“有些真人的比例有些Q版比例，很乱”，要 Claude 自己判定）。
只读素材。每格：李逍遥 mgo2（左）+ 该组当前高清第 0 帧（右），游戏同一比例；下方标组号和原版小图。
用法：py -3 pal-25d/tools/npc_style_overview.py → pal-25d/qa/npc-style/sheet-NN.jpg"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).parent))
import check_sprites as CS
ROOT = CS.ROOT
OUT = ROOT / 'pal-25d/qa/npc-style'
K = 3; COLS = 10; PER = 40


def crop_alpha(arr):
    m = arr[..., 3] > 40; ys, xs = np.where(m)
    if not len(xs): return None
    return Image.fromarray(arr).crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))


def main():
    q = json.loads((ROOT / 'plan/queue/C2-sprites.json').read_text(encoding='utf-8-sig'))
    ns = sorted(u['target']['mgo'] for u in q if isinstance(u.get('target'), dict) and u.get('category') == 'npc-plain' and u['target'].get('mgo'))
    assets = CS.load_assets(); orig = CS.load_orig('mgo'); OUT.mkdir(parents=True, exist_ok=True)
    s = K / CS.SC
    def hd(n):
        a = assets.get(f'mgo:{n}:0')
        if not a or a.get('disabled'): return None
        im = crop_alpha(np.array(CS.hd_frame(a)))
        return im and im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    def og(n):
        try:
            atlas, fr = orig[n]; o = {x['frame']: x for x in fr}[0]; x, y, w, h = o['rect']
            im = crop_alpha(np.array(CS.image(CS.CAT / atlas).crop((x, y, x + w, y + h))))
            return im.resize((im.width * 2, im.height * 2), Image.NEAREST)
        except Exception: return None
    ref = hd(2)
    try: font = ImageFont.truetype('msyh.ttc', 18)
    except Exception: font = ImageFont.load_default()
    CW, CH = 300, 300
    index = []
    for si in range(0, len(ns), PER):
        chunk = ns[si:si + PER]; rows = (len(chunk) + COLS - 1) // COLS
        sheet = Image.new('RGB', (COLS * CW, rows * CH), (58, 63, 72)); d = ImageDraw.Draw(sheet)
        for i, n in enumerate(chunk):
            cx, cy = (i % COLS) * CW, (i // COLS) * CH
            d.rectangle((cx, cy, cx + CW - 1, cy + CH - 1), outline=(30, 30, 30))
            base = cy + 230
            sheet.paste(ref, (cx + 10, base - ref.height), ref)
            h = hd(n)
            if h: sheet.paste(h, (cx + 20 + ref.width, base - h.height), h)
            else: d.text((cx + 20 + ref.width, base - 40), '无高清', fill=(255, 120, 120), font=font)
            o = og(n)
            if o: sheet.paste(o, (cx + CW - o.width - 6, base - o.height), o)
            d.text((cx + 8, cy + 240), f'mgo{n}', fill=(255, 220, 120), font=font)
            d.text((cx + CW - 60, cy + 240), '原版', fill=(170, 170, 190), font=font)
            index.append(dict(n=n, sheet=si // PER + 1, cell=i + 1, hd=bool(h)))
        sheet.save(OUT / f'sheet-{si // PER + 1:02d}.jpg', quality=88)
    (OUT / 'index.json').write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding='utf-8')
    print(len(ns), '组', (len(ns) + PER - 1) // PER, '张')


if __name__ == '__main__':
    main()
