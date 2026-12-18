"""量原版和高清人物精灵的头身比（2026-12-07，用户：人物比例不统一、能否参照原版比例重新计算）。
做法：取每组第 0 帧（正面站立），按不透明轮廓逐行宽度找“脖子”（头部最宽处之下、上半身里最窄的一行），
头高 = 脖子 − 头顶，头身比 = 全身高 ÷ 头高。原版和高清用同一算法，结果写 pal-25d/data/head-ratio.json 和联系表。
用法：py -3.11 pal-25d/tools/head_ratio.py"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
import check_sprites as CS
ROOT = CS.ROOT; OUT = ROOT / 'pal-25d/data'

def ratio(mask):
    ys = np.where(mask.any(1))[0]
    if len(ys) < 8: return None
    top, bot = ys[0], ys[-1]; H = bot - top + 1
    w = mask.sum(1).astype(float); w = np.convolve(w, np.ones(3) / 3, 'same')
    a, b = top + int(0.08 * H), top + int(0.38 * H)
    hm = a + int(np.argmax(w[a:b])) if b > a else top
    c, d = hm + 1, top + int(0.55 * H)
    if d <= c: return None
    neck = c + int(np.argmin(w[c:d]))
    head = neck - top
    return dict(H=int(H), head=int(head), ratio=round(H / max(head, 1), 2), top=int(top), neck=int(neck))

def main():
    assets = CS.load_assets(); orig = CS.load_orig('mgo')
    q = json.loads((ROOT / 'plan/queue/C2-sprites.json').read_text(encoding='utf-8-sig')); units = q['units'] if isinstance(q, dict) else q
    names = {u['target'].get('mgo'): u['target'].get('name', '') for u in units if isinstance(u.get('target'), dict)}
    stat = {u['target'].get('mgo'): u.get('status') for u in units if isinstance(u.get('target'), dict)}
    rows = []
    for f in sorted((OUT / 'sprites').glob('mgo-*.json'), key=lambda p: int(p.stem.split('-')[1])):
        d = json.loads(f.read_text(encoding='utf-8'))
        if not d.get('humanoid'): continue
        n = d['chunk']; k = f'mgo:{n}:0'
        if k not in assets or n not in orig: continue
        a = assets[k]
        try: big = np.array(CS.hd_frame(a))
        except Exception: continue
        atlas, ofr = orig[n]; o = {x['frame']: x for x in ofr}.get(0)
        if not o: continue
        ox, oy, ow, oh = o['rect']; oc = np.array(CS.image(CS.CAT / atlas).crop((ox, oy, ox + ow, oy + oh)))
        r_hd = ratio(big[..., 3] > 40); r_o = ratio(oc[..., 3] > 40)
        if not r_hd or not r_o: continue
        rows.append(dict(mgo=n, name=names.get(n, ''), status=stat.get(n), orig=r_o['ratio'], hd=r_hd['ratio'], origH=r_o['H'], hdH=round(r_hd['H'] / CS.SC, 1),
                         image=a['image'], _o=(oc, r_o), _h=(big, r_hd)))
    pub = [{k: v for k, v in r.items() if not k.startswith('_')} for r in rows]
    o = np.array([r['orig'] for r in rows]); h = np.array([r['hd'] for r in rows])
    summary = dict(count=len(rows), origMedian=float(np.median(o)), origP10=float(np.percentile(o, 10)), origP90=float(np.percentile(o, 90)),
                   hdMedian=float(np.median(h)), hdP10=float(np.percentile(h, 10)), hdP90=float(np.percentile(h, 90)))
    (OUT / 'head-ratio.json').write_text(json.dumps(dict(summary=summary, rows=pub), ensure_ascii=False, indent=1), encoding='utf-8')
    # 联系表：每组 原版 | 高清，同高，红线=量出的脖子
    cell = 150; sel = sorted(rows, key=lambda r: abs(r['hd'] - r['orig']), reverse=True)[:48]
    sheet = Image.new('RGB', (cell * 2 * 8, (cell + 18) * 6), (40, 40, 44)); dr = ImageDraw.Draw(sheet)
    for i, r in enumerate(sel):
        X, Y = (i % 8) * cell * 2, (i // 8) * (cell + 18)
        for j, (arr, m) in enumerate([r['_o'], r['_h']]):
            ys = np.where((arr[..., 3] > 40).any(1))[0]; im = Image.fromarray(arr).crop((0, ys[0], arr.shape[1], ys[-1] + 1))
            s = (cell - 10) / im.height; im = im.resize((max(1, round(im.width * s)), cell - 10), Image.NEAREST if j == 0 else Image.LANCZOS)
            x0 = X + j * cell + (cell - im.width) // 2; sheet.paste(im, (x0, Y + 5), im)
            ny = Y + 5 + round((m['neck'] - m['top']) * s); dr.line([(X + j * cell + 10, ny), (X + j * cell + cell - 10, ny)], fill=(255, 60, 60))
        dr.text((X + 4, Y + cell), f"mgo{r['mgo']} 原1:{r['orig']} 高清1:{r['hd']}", fill=(230, 230, 230))
    sheet.save(ROOT / 'pal-25d/qa/head-ratio-sheet.jpg', quality=85)
    print(json.dumps(summary, ensure_ascii=False))

if __name__ == '__main__':
    main()
