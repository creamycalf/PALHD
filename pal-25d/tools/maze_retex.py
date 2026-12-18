"""迷宫“路锁原版 + 材质重贴”样张（只读原版与高清稿，只写 pal-25d/data/maze 与 qa）。

思路：路和墙的形状一像素不改，直接取原版；只把每种材质（路面、石壁、墙脚）的表面换成高清纹理。
  1. 按原版图块把每个逻辑像素归到一种材质（图块级分类：平滑 = 路面，纹理粗 = 石壁，暗 = 墙脚）。
  2. 高清纹理块从已出的高清稿里取：只取原版和掰正后都确定是这种材质的区域里的小块。
  3. 在原版每种材质的区域里，用随机小块拼贴（带羽化）铺满，再乘原版的低频明暗，保留原版光影。
  4. 黑区：贴已画的空地装饰（离路 3 逻辑像素以外），其余纯黑。
用法：py -3.11 pal-25d/tools/maze_retex.py --map 40 [--crop x0,y0,x1,y1]
"""
from pathlib import Path
import sys, json, argparse
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/hd-reference'))
import extract as X  # noqa: E402

K = 2
DATA = ROOT / 'pal-25d/data/maze'
QA = ROOT / 'pal-25d/qa/maze-align-2026-12-05'


def blur(a, r):
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)) if a.dtype != np.uint8 else Image.fromarray(a)
    return np.asarray(im.filter(ImageFilter.BoxBlur(r))).astype(np.float32)


def fblur(a, r):
    """浮点盒式模糊（可分离，积分图）。"""
    out = a.astype(np.float64)
    for ax in (0, 1):
        c = np.cumsum(np.pad(out, [(r + 1, r) if i == ax else (0, 0) for i in range(out.ndim)], mode='edge'), axis=ax)
        n = out.shape[ax]
        out = (np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax) - np.take(c, np.arange(0, n), axis=ax)) / (2 * r + 1)
    return out.astype(np.float32)


def tile_map(n):
    """每个逻辑像素最上层的图块 (layer, tid)；编码为 layer*1000+tid，0 表示空。"""
    mb = (X.SRC / 'map.mkf').read_bytes(); gb = (X.SRC / 'gop.mkf').read_bytes()
    tiles = X.yj2(X.chunk(mb, n)); sprite = X.chunk(gb, n)
    gray = [(i, i, i) for i in range(256)]
    alpha = {}
    for i in range(X.u16(sprite) - 1):
        t = X.tile(sprite, i, gray)
        if t is not None: alpha[i] = np.array(t)[:, :, 3] > 0
    out = np.zeros((2048, 2048), np.int32)
    for layer in (0, 1):
        for y in range(128):
            for h in (0, 1):
                for x in range(64):
                    d = X.u32(tiles, ((y * 64 + x) * 2 + h) * 4) >> (16 * layer)
                    tid = ((d & 255) | ((d >> 4) & 256)) - layer
                    a = alpha.get(tid)
                    if a is None: continue
                    ox, oy = x * 32 + h * 16 - 16, y * 16 + h * 8 - 8
                    hh, ww = a.shape
                    y0, x0 = max(oy, 0), max(ox, 0); y1, x1 = min(oy + hh, 2048), min(ox + ww, 2048)
                    if y1 <= y0 or x1 <= x0: continue
                    sub = a[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
                    reg = out[y0:y1, x0:x1]; reg[sub] = layer * 1000 + tid + 1
    return out


FLOOR_COLORS = [(72, 64, 44), (64, 52, 36), (84, 76, 56)]   # map40 路面主色（原版调色板）；别的迷宫族另配


def classify(tm, orig):
    """图块级材质：0 黑区，1 路面，2 石壁，3 墙脚/暗面。路面按“路面主色占比”判，半边路半边墙的图块逐像素判。"""
    o = orig.astype(np.int32); lum = orig.mean(2)
    isf = np.zeros(tm.shape, bool)
    for c in FLOOR_COLORS: isf |= (o == c).all(2)
    isf_s = fblur(isf.astype(np.float32), 2) > 0.5
    mat = np.zeros(tm.shape, np.uint8); info = {}
    for k in np.unique(tm):
        if k == 0: continue
        m = tm == k
        L, f = float(lum[m].mean()), float(isf[m].mean())
        if L < 10: c = 0
        elif f > 0.6: c = 1
        elif f > 0.25: c = -1
        elif L < 34: c = 3
        else: c = 2
        if c >= 0: mat[m] = c
        else: mat[m & isf_s] = 1; mat[m & ~isf_s] = 2
        info[int(k)] = (round(L, 1), round(f, 2), c)
    return mat, info


def erode(mask, r):
    return np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(2 * r + 1))) > 127


def synth(mask, pool, rng, P=40, S=28):
    """在 mask（K 倍分辨率）里用随机高清小块拼贴，重叠部分羽化。"""
    H, W = mask.shape
    acc = np.zeros((H, W, 3), np.float32); wsum = np.zeros((H, W), np.float32)
    ramp = np.minimum(1, np.minimum(np.arange(P) + 1, P - np.arange(P)) / (P - S + 1))
    wk = np.outer(ramp, ramp).astype(np.float32)
    ys, xs = np.nonzero(mask)
    if not len(ys): return acc
    for ty in range((ys.min() // S) * S - S, ys.max() + 1, S):
        for tx in range((xs.min() // S) * S - S, xs.max() + 1, S):
            y0, x0 = max(ty, 0), max(tx, 0); y1, x1 = min(ty + P, H), min(tx + P, W)
            if y1 <= y0 or x1 <= x0 or not mask[y0:y1, x0:x1].any(): continue
            p = pool[rng.integers(len(pool))]
            acc[y0:y1, x0:x1] += p[y0 - ty:y1 - ty, x0 - tx:x1 - tx] * wk[y0 - ty:y1 - ty, x0 - tx:x1 - tx, None]
            wsum[y0:y1, x0:x1] += wk[y0 - ty:y1 - ty, x0 - tx:x1 - tx]
    return acc / np.maximum(wsum, 1e-6)[..., None]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--map', type=int, required=True); ap.add_argument('--crop', default='')
    ap.add_argument('--src', default='aligned', help='取高清纹理的版本：drafts 或 aligned')
    a = ap.parse_args(); n = a.map
    comp = Image.open(ROOT / f'resources/pal98-reference/map-{n}-composite-full.png').convert('RGB').crop((16, 32, 2064, 2080))
    orig = np.asarray(comp).astype(np.float32); lum = orig.mean(2)
    tm = tile_map(n)
    mat, info = classify(tm, orig)
    hd = np.asarray(Image.open(DATA / f'map{n}-{a.src}.jpg').convert('RGB')).astype(np.float32)
    up = lambda m: np.asarray(Image.fromarray(m.astype(np.uint8)).resize((2048 * K, 2048 * K), Image.NEAREST))
    matK = up(mat)
    # 高清材质判定（只用来挑“两边都确定”的取样区）：亮度和细节
    hl = hd.mean(2); hdet = np.abs(hl - fblur(hl, 3))
    rng = np.random.default_rng(20261205)
    out = np.zeros_like(hd)
    stats = {}
    P = 40
    for c in (1, 2, 3):
        m = matK == c
        if not m.any(): continue
        safe = erode(m, 3) & (hl > 12)
        ys, xs = np.nonzero(safe[::8, ::8]); pool = []
        idx = rng.permutation(len(ys))[:4000]
        for i in idx:
            y, x = ys[i] * 8, xs[i] * 8
            if y + P > hd.shape[0] or x + P > hd.shape[1] or safe[y:y + P, x:x + P].mean() < 0.97: continue
            pool.append(hd[y:y + P, x:x + P])
            if len(pool) >= 600: break
        stats[c] = len(pool)
        if not pool: continue
        tex = synth(m, pool, rng, P=P)
        # 明暗：原版低频亮度 / 纹理低频亮度
        ol = np.asarray(Image.fromarray(np.clip(lum, 0, 255).astype(np.uint8)).resize((2048 * K, 2048 * K), Image.BILINEAR)).astype(np.float32)
        mf = m.astype(np.float32)
        def mblur(v, r): return fblur(v * mf, r) / np.maximum(fblur(mf, r), 1e-3)
        gain = (mblur(ol, 10) + 1) / (mblur(tex.mean(2), 10) + 1)
        tex = tex * np.clip(gain, 0.4, 2.5)[..., None]
        out[m] = tex[m]
    # 材质边缘轻微抗锯齿：只在边界 1 像素做 3×3 平均
    edge = np.zeros(matK.shape, bool); edge[1:] |= matK[1:] != matK[:-1]; edge[:, 1:] |= matK[:, 1:] != matK[:, :-1]
    sm = np.stack([fblur(out[..., i], 1) for i in range(3)], -1); out[edge] = sm[edge]
    # 黑区：用已画的装饰（离路 3 逻辑像素外）
    void = mat == 0
    deco = np.asarray(Image.fromarray((void * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(7)).filter(ImageFilter.GaussianBlur(2)).resize((2048 * K, 2048 * K), Image.BILINEAR)).astype(np.float32)[..., None] / 255
    dr = np.asarray(Image.open(DATA / f'map{n}-drafts.jpg').convert('RGB')).astype(np.float32)
    out = out * (1 - deco) + dr * deco
    res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    res.save(DATA / f'map{n}-retex.jpg', quality=90)
    if a.crop:
        x0, y0, x1, y1 = [int(v) for v in a.crop.split(',')]
        tri = [comp.crop((x0, y0, x1, y1)).resize(((x1 - x0) * K, (y1 - y0) * K), Image.NEAREST),
               Image.open(DATA / f'map{n}-locked.jpg').crop((x0 * K, y0 * K, x1 * K, y1 * K)), res.crop((x0 * K, y0 * K, x1 * K, y1 * K))]
        w, h = tri[0].size; sheet = Image.new('RGB', (w * 3 + 20, h), (30, 30, 30))
        for i, t in enumerate(tri): sheet.paste(t, (i * (w + 10), 0))
        sheet.save(QA / f'map{n}-retex-compare.jpg', quality=90)
        mv = Image.fromarray(np.array([[0, 0, 0], [200, 170, 90], [90, 140, 220], [200, 60, 60]], np.uint8)[mat]).crop((x0, y0, x1, y1)).resize((w, h), Image.NEAREST)
        mv.save(QA / f'map{n}-retex-materials.png')
    print(json.dumps({'map': n, 'pool': stats, 'tiles': len(info)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
