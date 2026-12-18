"""迷宫路面对齐（样张）：把已生成的高清分块拼成整图，按原版局部掰正，让路和墙回到原位。

只读正式素材，输出到 pal-25d/qa/maze-align-<日期>/，不改 manifest、队列、scenes。
做法：比较尺度 K=2（每逻辑像素 2 像素）；原版黑区在高清图里涂黑后再比；按网格测局部位移（边缘相位相关），
去离群、平滑后得到位移场，再用双线性采样把高清图拉回原版位置。黑区内容（装饰）跟着一起变形，保留。
用法：py -3.11 pal-25d/tools/maze_align.py --map 40 [--grid 24] [--win 64]
"""
from pathlib import Path
import sys, json, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
sys.argv_backup = sys.argv; sys.argv = ['x']
import unit_run as U  # noqa: E402
sys.argv = sys.argv_backup
from check_region import edges  # noqa: E402

K = 2
MAXS = 18          # 局部位移搜索上限（逻辑像素）
OUT = ROOT / 'pal-25d/qa/maze-align-2026-12-05'


def assemble(n):
    """按队列每个分块的最新一稿，拼出整张高清图（K 倍逻辑尺寸）。返回图、覆盖遮罩、用到的版本。"""
    man = U.rd(U.MANIFEST); q = U.load_queue()
    canvas = np.zeros((2048 * K, 2048 * K, 3), np.float32); cover = np.zeros((2048 * K, 2048 * K), bool); used = []
    for u in sorted(q, key=lambda u: (u.get('order', 0), u.get('suborder', 0))):
        if u['type'] != 'map-region' or u['target'].get('map') != n: continue
        outs = [o for o in u.get('outputs', []) if o.endswith('.png')]
        if not outs: continue
        vid = Path(outs[-1]).stem
        s = next((s for s in man['segments'] if s['id'] == vid), None)
        if s is None: continue
        x, y, w, h = s['x'], s['y'], s['width'], s['height']
        im = np.asarray(Image.open(U.HD / s['image']).convert('RGB').resize((w * K, h * K), Image.LANCZOS)).astype(np.float32)
        x0, y0 = max(x, 0), max(y, 0)
        sub = im[(y0 - y) * K:, (x0 - x) * K:]
        hh, ww = min(sub.shape[0], 2048 * K - y0 * K), min(sub.shape[1], 2048 * K - x0 * K)
        canvas[y0 * K:y0 * K + hh, x0 * K:x0 * K + ww] = sub[:hh, :ww]
        cover[y0 * K:y0 * K + hh, x0 * K:x0 * K + ww] = True
        used.append(dict(unit=u['id'], version=vid, status=u['status']))
    return canvas, cover, used


def phase(a, b, lim):
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    A = np.fft.fft2((a - a.mean()) * win); B = np.fft.fft2((b - b.mean()) * win)
    R = A.conj() * B; R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real
    r[lim + 1:-lim, :] = -1; r[:, lim + 1:-lim] = -1
    dy, dx = np.unravel_index(np.argmax(r), r.shape)
    if dy > r.shape[0] // 2: dy -= r.shape[0]
    if dx > r.shape[1] // 2: dx -= r.shape[1]
    return dy, dx


def ncc(a, b):
    a = a - a.mean(); b = b - b.mean(); d = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / d) if d > 0 else 0.0


def shift_field(eo, eh, valid, grid, win):
    """在网格上测 hd 相对原版的位移 (dy,dx)（K 尺度像素）。"""
    H, W = eo.shape; g, wn, lim = grid * K, win * K, MAXS * K
    ys = list(range(wn // 2, H - wn // 2, g)); xs = list(range(wn // 2, W - wn // 2, g))
    F = np.full((len(ys), len(xs), 2), np.nan, np.float32); C = np.zeros((len(ys), len(xs)), np.float32)
    for i, cy in enumerate(ys):
        for j, cx in enumerate(xs):
            sl = (slice(cy - wn // 2, cy + wn // 2), slice(cx - wn // 2, cx + wn // 2))
            if valid[sl].mean() < 0.15: continue
            a, b = eo[sl], eh[sl]
            if a.std() < 0.05 or b.std() < 0.05: continue
            dy, dx = phase(a, b, lim)
            m = wn // 8
            sb = np.roll(np.roll(b, -dy, 0), -dx, 1)
            c1, c0 = ncc(a[m:-m, m:-m], sb[m:-m, m:-m]), ncc(a[m:-m, m:-m], b[m:-m, m:-m])
            if c1 < 0.2 or c1 - c0 < 0.03: dy = dx = 0; c1 = c0
            F[i, j] = (dy, dx); C[i, j] = c1
    return F, C, ys, xs


def smooth_field(F):
    """去离群（与 3x3 中值差 > 6 逻辑像素的点作废），填空，再平滑两遍。"""
    G = F.copy()
    pad = np.pad(G, ((1, 1), (1, 1), (0, 0)), constant_values=np.nan)
    med = np.stack([np.nanmedian(np.stack([pad[1 + dy:1 + dy + G.shape[0], 1 + dx:1 + dx + G.shape[1], c] for dy in (-1, 0, 1) for dx in (-1, 0, 1)]), 0) for c in range(2)], -1)
    bad = np.linalg.norm(np.nan_to_num(G - med), axis=-1) > 6 * K
    G[bad] = np.nan
    for _ in range(50):   # 用邻居均值填空
        nanm = np.isnan(G[..., 0])
        if not nanm.any(): break
        pad = np.pad(G, ((1, 1), (1, 1), (0, 0)), constant_values=np.nan)
        nb = np.stack([pad[1 + dy:1 + dy + G.shape[0], 1 + dx:1 + dx + G.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx])
        with np.errstate(all='ignore'): mean = np.nanmean(nb, 0)
        G[nanm] = mean[nanm]
    G = np.nan_to_num(G)
    for _ in range(2):
        pad = np.pad(G, ((1, 1), (1, 1), (0, 0)), mode='edge')
        G = sum(pad[1 + dy:1 + dy + G.shape[0], 1 + dx:1 + dx + G.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9
    return G


def upsample(G, ys, xs, H, W):
    """网格位移双线性插值到每个像素。"""
    yi = np.interp(np.arange(H), ys, np.arange(len(ys))); xi = np.interp(np.arange(W), xs, np.arange(len(xs)))
    y0 = np.floor(yi).astype(int); x0 = np.floor(xi).astype(int)
    y1 = np.minimum(y0 + 1, len(ys) - 1); x1 = np.minimum(x0 + 1, len(xs) - 1)
    fy = (yi - y0)[:, None, None]; fx = (xi - x0)[None, :, None]
    return (G[y0][:, x0] * (1 - fy) * (1 - fx) + G[y0][:, x1] * (1 - fy) * fx + G[y1][:, x0] * fy * (1 - fx) + G[y1][:, x1] * fy * fx)


def sample(img, D):
    """out(p) = img(p + D(p))，双线性。"""
    H, W = img.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    sy = np.clip(yy + D[..., 0], 0, H - 1.001); sx = np.clip(xx + D[..., 1], 0, W - 1.001)
    y0 = sy.astype(int); x0 = sx.astype(int); fy = (sy - y0)[..., None]; fx = (sx - x0)[..., None]
    return img[y0, x0] * (1 - fy) * (1 - fx) + img[y0, x0 + 1] * (1 - fy) * fx + img[y0 + 1, x0] * fy * (1 - fx) + img[y0 + 1, x0 + 1] * fy * fx


def lum_open(mask, k):
    m = Image.fromarray((mask * 255).astype(np.uint8))
    return np.asarray(m.filter(ImageFilter.MinFilter(k)).filter(ImageFilter.MaxFilter(k))) > 127


def mismatch(img, orig, cover):
    """几何不符：原版有东西而高清是暗的（缺路/缺墙），或原版是黑区而高清是亮的（多画了）。去掉 2 逻辑像素以下的碎点。"""
    lo, lh = U._lum(orig), U._lum(img)
    void = lum_open(lo < 10, 9)            # 原版大片黑区（去掉石壁纹理里的小黑点）
    solid = lum_open(~void, 9)             # 原版大片实体（路、墙）
    lhs = np.asarray(Image.fromarray(np.clip(lh, 0, 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(3))).astype(np.float32)   # 看局部平均亮度，不看单个暗缝
    path_lum = float(lh[solid & cover].mean())
    missing = solid & (lhs < 0.35 * path_lum) & cover
    extra = void & (lhs > 0.75 * path_lum) & cover
    return lum_open(missing, 3 * K + 1), lum_open(extra, 3 * K + 1), path_lum


def repair(n, img, orig, cover, oy, ox):
    """第二步：路面保证。按原版图块逐格修：几何不符的格子，从同一张图里同号图块、且画对了的格子搬高清像素过来；
    多画到黑区的东西压回暗色。oy/ox：数组相对世界坐标×K 的偏移。"""
    sys.path.insert(0, str(ROOT / 'tools/hd-reference'))
    import extract as X
    mb = (X.SRC / 'map.mkf').read_bytes(); gb = (X.SRC / 'gop.mkf').read_bytes()
    tiles = X.yj2(X.chunk(mb, n)); sprite = X.chunk(gb, n); gray = [(i, i, i) for i in range(256)]
    alpha = {}
    for i in range(X.u16(sprite) - 1):
        t = X.tile(sprite, i, gray)
        if t is not None:
            a = np.asarray(t)[:, :, 3] > 0
            alpha[i] = np.repeat(np.repeat(a, K, 0), K, 1)
    H, W = img.shape[:2]
    miss, extra, path_lum = mismatch(img, orig, cover)
    bad_px = miss | extra
    cells = []   # (layer, key, y0, x0, alphaK)
    for layer in range(2):
        for y in range(128):
            for h in range(2):
                for x in range(64):
                    d = X.u32(tiles, ((y * 64 + x) * 2 + h) * 4); dd = d >> (16 * layer)
                    tid = ((dd & 255) | ((dd >> 4) & 256)) - layer
                    a = alpha.get(tid)
                    if a is None: continue
                    wx, wy = x * 32 + h * 16 - 16, y * 16 + h * 8 - 8
                    ay, ax = wy * K - oy, wx * K - ox
                    if ay + a.shape[0] <= 0 or ax + a.shape[1] <= 0 or ay >= H or ax >= W: continue
                    t0 = ((d & 255) | ((d >> 4) & 256))
                    t1 = (((d >> 16) & 255) | (((d >> 16) >> 4) & 256)) - 1
                    cells.append((layer, (layer, tid, t0, t1), ay, ax, a))
    def region(ay, ax, a):
        y0, x0 = max(ay, 0), max(ax, 0); y1, x1 = min(ay + a.shape[0], H), min(ax + a.shape[1], W)
        return (slice(y0, y1), slice(x0, x1)), a[y0 - ay:y1 - ay, x0 - ax:x1 - ax]
    score = []
    for c in cells:
        sl, a = region(c[2], c[3], c[4])
        cov = cover[sl][a]
        score.append(float(bad_px[sl][a].mean()) if a.any() and cov.mean() > 0.9 else -1.0)
    donors = {}
    for c, sc in zip(cells, score):
        if 0 <= sc < 0.02: donors.setdefault(c[1], []).append(c)
    out = img.copy(); fixed = nodonor = 0
    for c, sc in zip(cells, score):   # 按引擎顺序：先底层后上层
        if sc < 0.15: continue
        cand = donors.get(c[1])
        if not cand: nodonor += 1; continue
        dn = min(cand, key=lambda d: abs(d[2] - c[2]) + abs(d[3] - c[3]))   # 取最近的好格子，光线更接近
        sl, a = region(c[2], c[3], c[4]); dsl, da = region(dn[2], dn[3], dn[4])
        if a.shape != da.shape: continue
        src = img[dsl]; m = a & da
        tgt = out[sl]; tgt[m] = src[m]; fixed += 1
    # 多画到黑区的：压暗到装饰亮度以下
    _, extra2, _ = mismatch(out, orig, cover)
    fm = np.asarray(Image.fromarray((extra2 * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.BoxBlur(2))).astype(np.float32)[..., None] / 255
    out = out * (1 - fm * 0.85)   # 羽化压暗，不留硬边
    miss3, extra3, _ = mismatch(out, orig, cover)
    st = dict(cells=len(cells), badCells=int(sum(1 for sc in score if sc >= 0.15)), fixedCells=fixed, noDonorCells=nodonor,
              mismatchPxBefore=int((miss | extra).sum()), mismatchPxAfter=int((miss3 | extra3).sum()))
    return out, st, (miss | extra), (miss3 | extra3)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--map', type=int, required=True); ap.add_argument('--grid', type=int, default=24); ap.add_argument('--win', type=int, default=64)
    a = ap.parse_args(); n = a.map
    OUT.mkdir(parents=True, exist_ok=True)
    hd, cover, used = assemble(n)
    comp = U.composite(n)
    orig = np.asarray(comp.crop((16, 32, 16 + 2048, 32 + 2048)).resize((2048 * K, 2048 * K), Image.NEAREST)).astype(np.float32)
    ys_, xs_ = np.nonzero(cover); y0, y1, x0, x1 = ys_.min(), ys_.max() + 1, xs_.min(), xs_.max() + 1
    hd, cover, orig = hd[y0:y1, x0:x1], cover[y0:y1, x0:x1], orig[y0:y1, x0:x1]
    void = U._lum(orig) < 10
    void = np.asarray(Image.fromarray((void * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))) > 127
    hdm = hd.copy(); hdm[void] = 0
    eo = edges(U._lum(orig)); eh = edges(U._lum(hdm))
    valid = (~void) & cover
    F, C, ys, xs = shift_field(eo, eh, valid, a.grid, a.win)
    G = smooth_field(F)
    D = upsample(G, ys, xs, *hd.shape[:2])
    warped = sample(hd, D)
    # 评估：按 64 逻辑像素块，比较掰正前后与原版的边缘相关度（只在非黑区）
    wm = warped.copy(); wm[void] = 0; ew = edges(U._lum(wm))
    T = 64 * K; before, after = [], []
    for ty in range(0, eo.shape[0] - T + 1, T):
        for tx in range(0, eo.shape[1] - T + 1, T):
            sl = (slice(ty, ty + T), slice(tx, tx + T))
            if valid[sl].mean() < 0.2 or eo[sl].std() < 0.05: continue
            before.append(ncc(eo[sl], eh[sl])); after.append(ncc(eo[sl], ew[sl]))
    mag = np.linalg.norm(F[~np.isnan(F[..., 0])], axis=-1) / K
    stats = dict(map=n, blocks=len(used), measuredCells=int((~np.isnan(F[..., 0])).sum()), shiftMedian=round(float(np.median(mag)), 2) if mag.size else 0,
                 shiftP90=round(float(np.percentile(mag, 90)), 2) if mag.size else 0, shiftMax=round(float(mag.max()), 2) if mag.size else 0,
                 edgeCorrBefore=round(float(np.mean(before)), 3), edgeCorrAfter=round(float(np.mean(after)), 3),
                 tilesImproved=int(sum(b2 > b1 + 0.02 for b1, b2 in zip(before, after))), tilesWorse=int(sum(b2 < b1 - 0.02 for b1, b2 in zip(before, after))), tiles=len(before), used=used)
    (OUT / f'map{n}-stats.json').write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding='utf-8')
    # 输出图：原版 | 拼合原图 | 掰正后；以及“掰正后 + 原版路线（绿线）”
    def rgb(x): return Image.fromarray(np.clip(x, 0, 255).astype(np.uint8))
    solid = Image.fromarray((~void * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9))   # 去掉石壁纹理里的小黑点，只留大轮廓
    outline = np.asarray(solid.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))) > 0
    def with_line(x):
        y = np.clip(x, 0, 255).copy(); y[outline] = (60, 255, 90); return rgb(y)
    with_line(warped).save(OUT / f'map{n}-aligned-outline.jpg', quality=90)
    with_line(hd).save(OUT / f'map{n}-before-outline.jpg', quality=90)
    rgb(warped).save(OUT / f'map{n}-aligned.jpg', quality=92)
    tri = [rgb(orig), rgb(hd), rgb(warped)]
    S = 900 / tri[0].width
    tw, th = int(tri[0].width * S), int(tri[0].height * S)
    sheet = Image.new('RGB', (tw * 3 + 40, th + 50), (24, 26, 26)); d = ImageDraw.Draw(sheet)
    for i, t in enumerate(tri): sheet.paste(t.resize((tw, th), Image.LANCZOS), (10 + i * (tw + 10), 40))
    d.text((10, 10), f"map{n}  original | assembled HD (latest drafts) | aligned   edgeCorr {stats['edgeCorrBefore']} -> {stats['edgeCorrAfter']}  shift median {stats['shiftMedian']} p90 {stats['shiftP90']} max {stats['shiftMax']} (logical px)", fill='white')
    sheet.save(OUT / f'map{n}-overview.jpg', quality=88)
    fixed, rst, mb, ma = repair(n, warped, orig, cover, y0, x0)
    stats['repair'] = rst
    (OUT / f'map{n}-stats.json').write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding='utf-8')
    with_line(fixed).save(OUT / f'map{n}-fixed-outline.jpg', quality=90)
    rgb(fixed).save(OUT / f'map{n}-fixed.jpg', quality=92)
    def mark(x, m):
        y = np.clip(x, 0, 255).copy(); y[m] = y[m] * 0.4 + np.array([255, 40, 40]) * 0.6; return rgb(y)
    mark(warped, mb).save(OUT / f'map{n}-mismatch-before.jpg', quality=88); mark(fixed, ma).save(OUT / f'map{n}-mismatch-after.jpg', quality=88)
    # 可走对比页用：三版整图放回 4096² 世界画布（K=2），供 pal-25d/proto/?scene=maze40 切换
    W2 = ROOT / 'pal-25d/data/maze'; W2.mkdir(parents=True, exist_ok=True)
    for tag, x in (('drafts', hd), ('aligned', warped), ('fixed', fixed)):
        full = np.zeros((2048 * K, 2048 * K, 3), np.uint8); full[y0:y1, x0:x1] = np.clip(x, 0, 255).astype(np.uint8)
        Image.fromarray(full).save(W2 / f'map{n}-{tag}.jpg', quality=90)
    print(json.dumps({k: v for k, v in stats.items() if k != 'used'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
