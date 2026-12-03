"""配准检查：高清地图分块是否与原版几何对齐（只读，不改任何正式文件）。

做法：把每个启用分块和原版合成图换算到同一逻辑坐标（x2），转为边缘图；按 64 逻辑像素分块，
用相位相关估计“高清相对原版”的位移，并在该位移下算边缘相关度作为置信度。纹理单调（边缘少）的块不参与判定。
为避免栅栏、屋瓦等重复纹理“错锁到相邻一根/一行”，边缘图先做较强模糊，且只有“挪过去后吻合度提升 >= 0.08”才承认位移，否则按对齐处理。
只判定“在最终画面里露在最上层”的块（manifest 中排在后面的分块会盖住前面的，被盖住过半的块不判）。
判定：位移 > 3 逻辑像素且置信度 >= 0.25 的块为“错位块”；错位块 >= 2 块且占比 > 10%，或有 >= 2 块位移 > 6 → fail；
只有 1 块位移 > 6 → warn（多为单块误报，看联系表确认）；否则 pass。

输出：
  pal-25d/data/check/map{N}-regions.json      每个分块：总体评分、错位块列表、结论
  pal-25d/data/check/map{N}-{id}.jpg          联系表：原版 | 高清 | 边缘叠加（红=原版 绿=高清）+ 错位块红框/箭头
用法：py -3.11 pal-25d/tools/check_region.py --map 1 [--id 区域id] [--all-maps]
"""
from pathlib import Path
import json, argparse
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
HD = ROOT / 'resources/pal98-hd'
REF = ROOT / 'resources/pal98-reference'
OUT = ROOT / 'pal-25d/data/check'
K = 2            # 比较分辨率：每逻辑像素 2 像素
TILE = 64        # 逻辑像素
MAXS = 12        # 搜索的最大位移（逻辑像素）
BAD_SHIFT, BAD_RATIO, BAD_MAX, CONF, GAIN = 3.0, 0.10, 6.0, 0.25, 0.08


def edges(gray):
    g = gray.astype(np.float64)
    for _ in range(6):  # 较强模糊：只留大结构，抑制栅栏/瓦片等重复纹理
        g = (np.roll(g, 1, 0) + np.roll(g, -1, 0) + np.roll(g, 1, 1) + np.roll(g, -1, 1) + g * 4) / 8
    gy, gx = np.gradient(g)
    e = np.hypot(gx, gy)
    return e / (np.percentile(e, 99) + 1e-6)


def phase_shift(a, b):
    """返回 b 相对 a 的位移 (dy, dx)（像素）与峰值。"""
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    A = np.fft.fft2((a - a.mean()) * win); B = np.fft.fft2((b - b.mean()) * win)
    R = A.conj() * B; R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real
    lim = MAXS * K
    r[lim + 1:-lim, :] = -1; r[:, lim + 1:-lim] = -1   # 只在 ±MAXS 内找峰
    dy, dx = np.unravel_index(np.argmax(r), r.shape)
    if dy > r.shape[0] // 2: dy -= r.shape[0]
    if dx > r.shape[1] // 2: dx -= r.shape[1]
    return dy, dx, float(r.max())


def ncc(a, b):
    a = a - a.mean(); b = b - b.mean(); d = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / d) if d > 0 else 0.0


def check(region, comp, visible):
    x, y, w, h = region['x'], region['y'], region['width'], region['height']
    ref = comp.crop((x + 16, y + 32, x + 16 + w, y + 32 + h)).resize((w * K, h * K), Image.NEAREST).convert('L')
    hd_img = Image.open(HD / region['image']).convert('RGB')
    hd = hd_img.resize((w * K, h * K), Image.LANCZOS)
    er, eh = edges(np.array(ref)), edges(np.array(hd.convert('L')))
    tiles, T = [], TILE * K
    for ty in range(0, h * K - T + 1, T):
        for tx in range(0, w * K - T + 1, T):
            a, b = er[ty:ty + T, tx:tx + T], eh[ty:ty + T, tx:tx + T]
            if a.std() < 0.06 or (np.array(ref)[ty:ty + T, tx:tx + T] < 8).mean() > 0.5:
                continue  # 纹理单调或大半是纯黑：不判定
            vis = visible[y + ty // K: y + (ty + T) // K, x + tx // K: x + (tx + T) // K]
            if vis.size == 0 or vis.mean() < 0.5:
                continue  # 被后面的分块盖住过半：玩家看不到，不判定
            dy, dx, peak = phase_shift(a, b)
            sb = np.roll(np.roll(b, -dy, 0), -dx, 1)
            m = T // 8
            conf = ncc(a[m:-m, m:-m], sb[m:-m, m:-m]); zero = ncc(a[m:-m, m:-m], b[m:-m, m:-m])
            if conf - zero < GAIN:   # 挪过去并没有明显更吻合：按对齐处理
                dy = dx = 0; conf = zero
            tiles.append(dict(x=x + tx // K, y=y + ty // K, dx=dx / K, dy=dy / K, shift=float(np.hypot(dx, dy) / K),
                              conf=round(conf, 3), zeroConf=round(zero, 3)))
    judged = [t for t in tiles if t['conf'] >= CONF]
    bad = [t for t in judged if t['shift'] > BAD_SHIFT]
    ratio = len(bad) / len(judged) if judged else 0.0
    mx = max([t['shift'] for t in judged], default=0.0)
    big = sum(1 for t in judged if t['shift'] > BAD_MAX)
    verdict = 'fail' if ((ratio > BAD_RATIO and len(bad) >= 2) or big >= 2) else ('warn' if big == 1 else ('pass' if judged else 'unknown'))
    res = dict(id=region['id'], image=region['image'], rect=[x, y, w, h], tiles=len(tiles), judged=len(judged), visibleRatio=round(float(visible[max(y,0):y + h, max(x,0):x + w].mean()), 3),
               badTiles=len(bad), badRatio=round(ratio, 3), maxShift=round(mx, 2),
               medianShift=round(float(np.median([t['shift'] for t in judged])) if judged else 0.0, 2),
               meanZeroShiftEdgeCorr=round(float(np.mean([t['zeroConf'] for t in tiles])) if tiles else 0.0, 3),
               verdict=verdict, bad=bad)
    # 联系表
    S = min(1.0, 700 / (w * K))
    sz = (int(w * K * S), int(h * K * S))
    ov = np.zeros((h * K, w * K, 3), np.uint8)
    ov[..., 0] = (np.clip(er, 0, 1) * 255).astype(np.uint8); ov[..., 1] = (np.clip(eh, 0, 1) * 255).astype(np.uint8)
    ovi = Image.fromarray(ov)
    d = ImageDraw.Draw(ovi)
    for t in judged:
        bx, by = (t['x'] - x) * K, (t['y'] - y) * K
        col = (255, 60, 60) if t['shift'] > BAD_SHIFT else (80, 160, 255)
        d.rectangle([bx, by, bx + T - 1, by + T - 1], outline=col, width=2 if t['shift'] > BAD_SHIFT else 1)
        if t['shift'] > BAD_SHIFT:
            cx, cy = bx + T // 2, by + T // 2
            d.line([cx, cy, cx + t['dx'] * K * 4, cy + t['dy'] * K * 4], fill=(255, 255, 0), width=3)
    sheet = Image.new('RGB', (sz[0] * 3 + 20, sz[1] + 28), (20, 24, 22))
    for i, im in enumerate([ref.convert('RGB'), hd, ovi]):
        sheet.paste(im.resize(sz), (i * (sz[0] + 10), 28))
    ImageDraw.Draw(sheet).text((6, 6), f"{region['id']}  {verdict.upper()}  bad {len(bad)}/{len(judged)}  max {mx:.1f}px  (orig | HD | edges red=orig green=HD)", fill=(255, 255, 255))
    return res, sheet


def run(index, only=None):
    man = json.loads((HD / 'scenes/manifest.json').read_text(encoding='utf-8'))
    regions = [r for r in man['segments'] if r.get('map') == index and r.get('active') is not False and (not only or r['id'] == only)]
    if not regions:
        return None
    comp = Image.open(REF / f'map-{index}-composite-full.png').convert('RGB')
    OUT.mkdir(parents=True, exist_ok=True)
    # 可见性：按 manifest 顺序，后面的分块盖住前面的
    allr = [r for r in man['segments'] if r.get('map') == index and r.get('active') is not False]
    results = []
    for r in regions:
        vis = np.zeros((2048, 2048), bool)
        x0, y0 = max(r['x'], 0), max(r['y'], 0); vis[y0:r['y'] + r['height'], x0:r['x'] + r['width']] = True
        for later in allr[allr.index(r) + 1:]:
            lx, ly = max(later['x'], 0), max(later['y'], 0); f = (later.get('feather') or 0)
            vis[ly + f:later['y'] + later['height'] - f, lx + f:later['x'] + later['width'] - f] = False
        res, sheet = check(r, comp, vis)
        sheet.save(OUT / f"map{index}-{r['id']}.jpg", quality=85)
        res['sheet'] = f"pal-25d/data/check/map{index}-{r['id']}.jpg"
        results.append(res)
        print(f"map{index} {r['id']:<34} {res['verdict']:<7} vis {res['visibleRatio']:.2f}  bad {res['badTiles']}/{res['judged']}  max {res['maxShift']}  median {res['medianShift']}")
    out = dict(map=index, rule=f'只判最上层可见块；shift>{BAD_SHIFT} & conf>={CONF} 为错位块；占比>{BAD_RATIO} 或 >=2 块位移>{BAD_MAX} 为 fail，仅 1 块为 warn', regions=results)
    (OUT / f'map{index}-regions.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--map', type=int); ap.add_argument('--id'); ap.add_argument('--all-maps', action='store_true')
    a = ap.parse_args()
    if a.all_maps:
        man = json.loads((HD / 'scenes/manifest.json').read_text(encoding='utf-8'))
        for m in sorted({r['map'] for r in man['segments'] if r.get('active') is not False}):
            run(m)
    else:
        run(a.map, a.id)
