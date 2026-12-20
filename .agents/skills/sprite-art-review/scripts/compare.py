#!/usr/bin/env python3
"""审图用的并排对比图。只读输入图。用法：
  compare.py ruler 图 输出.png [--key] [--crop 左,上,宽,高]
  compare.py sheet 配置.json 输出.png
  compare.py selftest
配置写法见 ../references/spec.md"""
import argparse, json, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BG, INK, RED, BLUE = (205, 213, 207), (25, 40, 45), (205, 35, 30), (30, 90, 225)
FONTS = ('C:/Windows/Fonts/msyh.ttc', '/System/Library/Fonts/PingFang.ttc', '/System/Library/Fonts/Hiragino Sans GB.ttc',
         '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc')


def font(size):
    for p in FONTS:
        if Path(p).exists(): return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def drop_white(im, tol=18):
    """只去掉与边缘相连的近白色，衣服里的白色保留。"""
    flat = Image.new('RGB', (im.width + 2, im.height + 2), 'white'); flat.paste(im, (1, 1), im)
    mark = (255, 0, 255); ImageDraw.floodfill(flat, (0, 0), mark, thresh=tol * 3)
    a = np.asarray(im).copy(); a[(np.asarray(flat)[1:-1, 1:-1] == mark).all(2), 3] = 0
    return Image.fromarray(a)


def box(im):
    return im.getchannel('A').point(lambda v: 255 if v > 96 else 0).getbbox()


def load(path, crop=None, key=False):
    im = Image.open(path).convert('RGBA')
    if crop: x, y, w, h = crop; im = im.crop((x, y, x + w, y + h))
    return drop_white(im) if key else im


def trim(im, name):
    b = box(im)
    if not b: raise SystemExit(f'{name}：图是空的，检查 crop 或 key')
    return im.crop(b)


def resize(im, w, h, pixel):
    return im.resize((max(1, round(w)), max(1, round(h))), Image.NEAREST if pixel else Image.LANCZOS)


def ruler(src, out, key=False, crop=None, height=800):
    im = trim(load(src, crop, key), src); im = resize(im, im.width * height / im.height, height, im.height < 200)
    o = Image.new('RGB', (im.width + 70, height + 20), BG); o.paste(im, (60, 10), im); d = ImageDraw.Draw(o); f = font(17)
    for p in range(0, 101, 2):
        y = 10 + min(height - 1, height * p // 100); ten = p % 10 == 0
        d.line((34 if ten else 50, y, o.width if ten else 58, y), fill=RED if ten else BLUE)
        if ten: d.text((2, max(0, y - 11)), str(p), font=f, fill=INK)
    o.save(out)


def marks(it):
    if not all(k in it for k in ('top', 'chin', 'foot')): return None
    t, c, b = it['top'], it['chin'], it['foot']
    if not t < c < b: raise SystemExit(f'{it.get("name", it["image"])}：要满足 top < chin < foot')
    return t / 100, c / 100, b / 100


def body_row(row, base, H, ref, f):
    cells, up, down = [], 0, 0
    for it in row['items']:
        im = trim(load(base / it['image'], it.get('crop'), it.get('key')), it['image']); m = marks(it); t, b = (m[0], m[2]) if m else (0, 1)
        k = H / (im.height * (b - t)); im = resize(im, im.width * k, im.height * k, it.get('pixel')); above = round(im.height * t)
        ratio = (m[1] - m[0]) / (m[2] - m[0]) if m else None
        text = it.get('name', '') + (f'  头占{ratio * 100:.0f}%' if ratio else ''); cells.append((im, above, ratio, text, it.get('note', '')))
        up, down = max(up, above), max(down, im.height - above)
        if ratio: print(f'{row.get("label", "")} {text}')
    W = [max(c[0].width, int(max(f.getlength(c[3]), f.getlength(c[4])))) for c in cells]
    o = Image.new('RGB', (sum(W) + 26 * len(W) + 20, up + down + 92), BG); d = ImageDraw.Draw(o); y0 = 34 + up; x = 14
    d.text((8, 4), row.get('label', ''), font=f, fill=INK)
    if ref: d.line((0, y0 + H * ref, o.width, y0 + H * ref), fill=RED, width=2)
    for w, (im, above, ratio, text, note) in zip(W, cells):
        left = x + (w - im.width) // 2; o.paste(im, (left, y0 - above), im)
        if ratio: d.line((left, y0 + H * ratio, left + im.width, y0 + H * ratio), fill=BLUE, width=2)
        d.text((x, y0 + down + 4), text, font=f, fill=INK); d.text((x, y0 + down + 28), note, font=f, fill=RED); x += w + 26
    return o


def canvas_row(row, base, scale, f):
    cells = []
    for it in row['items']:
        im = load(base / it['image'], it.get('crop'), it.get('key')); w, h = it.get('size', im.size)
        b = box(im); cells.append((resize(im, w * scale, h * scale, it.get('pixel')), it, (b[1] * h / im.height, b[3] * h / im.height, h) if b else None))
    top = max(c[0].height for c in cells); W = [max(c[0].width, int(f.getlength(c[1].get('name', '')))) for c in cells]
    o = Image.new('RGB', (sum(W) + 14 * len(W) + 14, top + 90), BG); d = ImageDraw.Draw(o); d.text((8, 4), row.get('label', ''), font=f, fill=INK); x = 14
    for w, (im, it, _) in zip(W, cells):
        o.paste(im, (x, 34 + top - im.height), im); d.text((x, top + 38), it.get('name', ''), font=f, fill=INK); d.text((x, top + 62), it.get('note', ''), font=f, fill=RED); x += w + 14
    got = [(c[1].get('name', c[1]['image']), c[2]) for c in cells if c[2]]
    for n, (t, b, h) in got: print(f'{row.get("label", "")} {n}：高 {b - t:.1f}，最低点离画布底 {h - b:.1f}')
    if len(got) > 1:
        low = [h - b for _, (t, b, h) in got]; jump = max(low) - min(low)
        if jump > max(g[1][2] for g in got) * .04: print(f'  提醒：{row.get("label", "")} 最低点上下差 {jump:.1f}，看图确认是脚还是武器、影子')
    return o


def sheet(spec, out):
    spec = Path(spec); s = json.loads(spec.read_text(encoding='utf-8-sig')); f = font(18); mode = s.get('mode', 'body')
    if mode not in ('body', 'canvas'): raise SystemExit('mode 只能是 body 或 canvas')
    ref = None
    if mode == 'body' and s.get('reference'):
        r, i = s['reference']; m = marks(s['rows'][r]['items'][i])
        if not m: raise SystemExit('reference 指的那张要写 top、chin、foot')
        ref = (m[1] - m[0]) / (m[2] - m[0])
    R = [body_row(r, spec.parent, s.get('height', 360), ref, f) if mode == 'body' else canvas_row(r, spec.parent, s.get('scale', 4), f) for r in s['rows']]
    head = 40 if s.get('title') else 0; o = Image.new('RGB', (max(r.width for r in R), head + sum(r.height + 6 for r in R)), 'white')
    if head: ImageDraw.Draw(o).text((10, 6), s['title'], font=font(22), fill=INK)
    y = head
    for r in R: o.paste(r, (0, y)); y += r.height + 6
    if str(out).lower().endswith(('.jpg', '.jpeg')): o.save(out, quality=92)
    else: o.save(out)
    print(out, o.size)


def selftest():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); im = Image.new('RGB', (100, 200), 'white'); d = ImageDraw.Draw(im)
        d.rectangle((30, 10, 69, 59), fill=(90, 60, 50)); d.rectangle((20, 60, 79, 189), fill=(50, 80, 120)); d.rectangle((40, 100, 59, 119), fill='white'); im.save(t / 'a.png')
        k = load(t / 'a.png', key=True); assert box(k) == (20, 10, 80, 190) and k.getpixel((50, 110))[3] == 255 and k.getpixel((0, 0))[3] == 0
        k.save(t / 'b.png'); up = Image.new('RGBA', (100, 200)); up.paste(k, (0, -10), k); up.save(t / 'c.png')
        ruler(t / 'a.png', t / 'r.png', True)
        M = dict(top=0, chin=27.8, foot=100); S = lambda n, v: (t / n).write_text(json.dumps(v), encoding='utf-8')
        S('s.json', dict(title='t', reference=[0, 0], rows=[dict(label='body', items=[dict(image='a.png', key=True, name='a', **M), dict(image='b.png', name='b')])])); sheet(t / 's.json', t / 's.png')
        S('c.json', dict(mode='canvas', scale=2, rows=[dict(label='canvas', items=[dict(image='b.png', name='b'), dict(image='c.png', name='c', size=[100, 200])])])); sheet(t / 'c.json', t / 'c.jpg')
        assert all((t / n).stat().st_size > 500 for n in ('r.png', 's.png', 'c.jpg'))
    print('自检通过')


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = p.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('ruler'); r.add_argument('image'); r.add_argument('out'); r.add_argument('--key', action='store_true'); r.add_argument('--crop', type=lambda v: [int(x) for x in v.split(',')])
    q = sub.add_parser('sheet'); q.add_argument('spec'); q.add_argument('out'); sub.add_parser('selftest'); a = p.parse_args()
    if a.cmd == 'ruler': ruler(a.image, a.out, a.key, a.crop)
    elif a.cmd == 'sheet': sheet(a.spec, a.out)
    else: selftest()
