"""人物稿对原版自动检查（2026-12-07，Claude）。设计 pal-25d/docs/DESIGN_人物对原版自动检查_2026-12-07.md。只读素材。

用途：Codex 交人物稿前自查，把“朝向反、缺杖头/发髻、迈错脚、三帧相同、背景不透明、体型细长”这类明显错误先拦下来。
结论只是提示，不能代替用户确认。只用于剧情行走帧（mgo），不查战斗帧。

用法：
  候选整张图：py -3 pal-25d/tools/check_candidate.py sheet <png> --mgo 5 --grid 6x4 --cols 0-2
              （帧号 = 行×选中列数 + 列；原版行序 左下/左上/右上/右下，每行 3 帧）
              不规则排法用 --frames 显式给每格帧号（按从左到右、从上到下的选中格顺序），如 --grid 4x1 --frames 1,4,7,10
  已登记的帧：py -3 pal-25d/tools/check_candidate.py mgo 5
  体型（写实细长/头太大）自动量不准（2026-12-07 校准：6 组已知不搭只抓到 2 组、误报 70+），不做自动判定；
  用 pal-25d/tools/npc_style_overview.py 的并排图人眼看。
输出：pal-25d/data/candidate-check/<名字>.json / .jpg（每帧三格：原版×4 ｜ 新稿对齐后 ｜ 差异：红=缺、蓝=多、黄=颜色不符、粉=细长物件对不上）
"""
import json, sys, argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from collections import deque


class ndi:
    """本机 Python 没有 scipy：用 numpy 实现用到的几个形态学函数（4 邻域）"""
    @staticmethod
    def binary_dilation(m, iterations=1):
        m = m.copy()
        for _ in range(iterations):
            o = m.copy(); o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]; m = o
        return m

    @staticmethod
    def binary_erosion(m, iterations=1):
        return ~ndi.binary_dilation(~m, iterations)

    @staticmethod
    def label(m):
        lab = np.zeros(m.shape, np.int32); n = 0; H, W = m.shape
        for y0, x0 in zip(*np.nonzero(m)):
            if lab[y0, x0]: continue
            n += 1; lab[y0, x0] = n; q = deque([(y0, x0)])
            while q:
                y, x = q.popleft()
                for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                    if 0 <= yy < H and 0 <= xx < W and m[yy, xx] and not lab[yy, xx]:
                        lab[yy, xx] = n; q.append((yy, xx))
        return lab, n

    @staticmethod
    def sum(m, lab, idx):
        cnt = np.bincount(lab[m].ravel(), minlength=max(idx) + 1 if len(idx) else 1)
        return np.array([cnt[i] for i in idx])

sys.path.insert(0, str(Path(__file__).parent))
import check_sprites as CS

ROOT = CS.ROOT
OUT = ROOT / 'pal-25d/data/candidate-check'
S = 4                      # 对照表放大倍数（逻辑像素 → 图像素）
DIRS = ['左下', '左上', '右上', '右下']
# 阈值（用已知对/错样本校准，见交接文档）
T_FACING = 0.12            # 翻转原版比原版更像，差值超过即报
T_GAIT = 0.12
MISS_MIN, EXTRA_MIN = 0.035, 0.08   # 缺/多的成块面积占原版不透明面积的比例
MISS_LEG = 0.055                    # 腿脚区缺块门槛（迈步错由“迈步”项单独查）
THIN_BAD, THIN_MIN = 0.6, 8         # 细长物件里对不上的比例、细长部分至少多少逻辑像素才查
COLOR_T, COLOR_MIN = 30.0, 0.04     # Lab 色差、成块面积比例
try: FONT = ImageFont.truetype('msyh.ttc', 13)
except Exception: FONT = ImageFont.load_default()


# ---------- 基础 ----------
def lab(rgb):
    """sRGB 0-255 → CIE Lab（D65）"""
    c = rgb.astype(np.float64) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
    xyz /= np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def key_background(im):
    """没有透明通道（或四边不透明）时按四边颜色抠背景。返回 (RGBA, 是否不透明背景)"""
    a = np.array(im.convert('RGBA'))
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    if (border[:, 3] > 200).mean() < 0.5:
        return a, False
    bg = np.median(border[:, :3], axis=0)
    d = np.sqrt(((a[..., :3].astype(float) - bg) ** 2).sum(-1))
    a = a.copy(); a[..., 3] = np.clip((d - 18) * 8, 0, 255).astype(np.uint8)
    return a, True


def figure(arr):
    """一格里的人物：最大连通块 + 面积不小于它 2% 的其他块（保住分离的杖头、飘带）。返回裁好的 RGBA 或 None"""
    m = arr[..., 3] > 96
    lab_, n = ndi.label(m)
    if not n: return None
    sizes = ndi.sum(m, lab_, range(1, n + 1)); big = sizes.max()
    edge = set(np.unique(np.concatenate([lab_[0], lab_[-1], lab_[:, 0], lab_[:, -1]]))) - {0}
    # 贴着格边的小块多半是相邻格人物伸过来的（如下一行的帽子），丢掉
    keep = np.isin(lab_, [i + 1 for i, s in enumerate(sizes) if s >= big * 0.02 and not (i + 1 in edge and s < big * 0.3)])
    ys, xs = np.nonzero(keep)
    out = arr.copy(); out[..., 3] = np.where(keep, out[..., 3], 0)
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def cells(sheet, grid, cols=None, rows=None):
    C, R = grid; im, opaque_bg = key_background(Image.open(sheet))
    H, W = im.shape[:2]; cw, ch = W / C, H / R
    out = []
    for r in range(R):
        if rows is not None and r not in rows: continue
        for c in range(C):
            if cols is not None and c not in cols: continue
            out.append(figure(im[round(r * ch):round((r + 1) * ch), round(c * cw):round((c + 1) * cw)]))
    return out, opaque_bg


def orig_frames(n):
    orig = CS.load_orig('mgo'); atlas, fr = orig[n]; A = CS.image(CS.CAT / atlas)
    res = {}
    for f in fr:
        x, y, w, h = f['rect']; arr = np.array(A.crop((x, y, x + w, y + h)))
        m = shadowless(arr)
        if m.any(): res[f['frame']] = (arr, m)
    return res


def shadowless(arr):
    """原版脚下阴影是暗色抖点（棋盘格），去掉它，但保留实心的黑鞋黑裤：
    下部 30% 内、近黑、且 4 邻域里不透明邻居 ≤ 2 个的像素算阴影"""
    a = arr[..., 3] > 96
    if not a.any(): return a
    ys = np.nonzero(a)[0]; cut = ys.max() - (ys.max() - ys.min()) * 0.30
    dark = arr[..., :3].max(axis=2) < 64
    nb = np.zeros(a.shape, int); nb[1:] += a[:-1]; nb[:-1] += a[1:]; nb[:, 1:] += a[:, :-1]; nb[:, :-1] += a[:, 1:]
    rows = np.arange(a.shape[0])[:, None] >= cut
    # 腿脚区非黑像素（白裤、肤色）的横向范围外的黑点，也算阴影（阴影往一侧拖出去）
    body = a & ~dark & rows
    if body.any():
        xs = np.nonzero(body)[1]; cols = np.arange(a.shape[1])[None, :]
        outside = (cols < xs.min() - 1) | (cols > xs.max() + 1)
    else: outside = np.zeros_like(a)
    return a & ~(dark & rows & ((nb <= 2) | outside))


def place(fig, omask, shape):
    """把候选人物缩到原版不透明高度、脚底贴齐、按轮廓中心对齐，返回 S 倍画布 RGBA 和逻辑分辨率 RGBA"""
    ys, xs = np.nonzero(omask); oh = ys.max() + 1 - ys.min(); cx = (xs.min() + xs.max() + 1) / 2
    s = oh * S / fig.shape[0]
    im = Image.fromarray(fig).resize((max(1, round(fig.shape[1] * s)), round(oh * S)), Image.LANCZOS)
    big = Image.new('RGBA', (shape[1] * S, shape[0] * S), (0, 0, 0, 0))
    big.alpha_composite(im, (round(cx * S - im.width / 2), round((ys.max() + 1) * S - im.height)))
    small = np.array(big.resize((shape[1], shape[0]), Image.BOX))
    return big, small


def where(ys, xs, omask):
    oy, ox = np.nonzero(omask); t, b = oy.min(), oy.max() + 1; cx = (ox.min() + ox.max() + 1) / 2
    fy = (ys.mean() - t) / max(1, b - t); fx = xs.mean() - cx
    v = '头部' if fy < 0.3 else ('身上' if fy < 0.68 else '腿脚')
    h = '左侧' if fx < -2 else ('右侧' if fx > 2 else '中间')
    return v + h


def blobs(m, omask, min_frac, leg_frac=None):
    """成块差异。腿脚区（迈步姿势、鞋和阴影本来就有出入）可另给更高门槛"""
    lab_, n = ndi.label(m); area = omask.sum(); out = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab_ == i); at = where(ys, xs, omask)
        f = leg_frac if (leg_frac and at.startswith('腿脚')) else min_frac
        if len(ys) >= max(3, area * f): out.append(dict(px=int(len(ys)), at=at, mask=lab_ == i))
    return out


def bbox_sil(mask, size=(16, 32)):
    ys, xs = np.nonzero(mask)
    return CS.silhouette(mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1], size)


# ---------- 单帧比较 ----------
def compare(fig, oarr, omask, fr=1):
    big, small = place(fig, omask, omask.shape)
    cm = small[..., 3] > 127
    res = dict(flags=[], notes=[])
    if not cm.any():
        res['flags'].append('空'); return res, big, None
    # 朝向：外轮廓和原版 / 翻转原版谁更像
    cs, os_ = bbox_sil(cm), bbox_sil(omask)
    same, flip = CS.corr(cs, os_), CS.corr(cs, os_[:, ::-1])
    res['facing'] = [round(same, 3), round(flip, 3)]
    if flip - same > T_FACING: res['flags'].append('朝向'); res['notes'].append(f'轮廓更像左右翻转的原版（{flip:.2f} 对 {same:.2f}），朝向或拿东西的手可能反了')
    # 迈步：只看腿脚区（下 30%）
    ys, _ = np.nonzero(omask); t, b = ys.min(), ys.max() + 1; cut = round(b - (b - t) * 0.3)
    leg_c, leg_o = cm.copy(), omask.copy(); leg_c[:cut] = False; leg_o[:cut] = False
    if leg_c.any() and leg_o.any() and fr % 3:          # 每个朝向第 0 帧是站姿，不查迈步
        lc, lo = bbox_sil(leg_c, (16, 8)), bbox_sil(leg_o, (16, 8))
        g_same, g_flip = CS.corr(lc, lo), CS.corr(lc, lo[:, ::-1])
        res['gait'] = [round(g_same, 3), round(g_flip, 3)]
        if g_flip - g_same > T_GAIT: res['flags'].append('迈步'); res['notes'].append(f'腿脚更像原版左右对调（{g_flip:.2f} 对 {g_same:.2f}），可能迈错脚')
    # 缺件 / 多件（1 逻辑像素容差）
    miss = omask & ~ndi.binary_dilation(cm, iterations=1)
    extra = cm & ~ndi.binary_dilation(omask, iterations=1)
    mb, eb = blobs(miss, omask, MISS_MIN, MISS_LEG), blobs(extra, omask, EXTRA_MIN)
    for x in mb: res['notes'].append(f'原版有、新稿缺：{x["at"]}（{x["px"]} 像素）')
    for x in eb: res['notes'].append(f'新稿多出：{x["at"]}（{x["px"]} 像素）')
    if mb: res['flags'].append('缺件')
    if eb: res['flags'].append('多件')
    # 颜色/物件不符：两边都不透明的内部区域
    both = ndi.binary_erosion(omask & cm, iterations=1)
    ol = lab(np.array(Image.fromarray(oarr).filter(ImageFilter.BoxBlur(0.6)))[..., :3])
    cl = lab(small[..., :3])
    # 亮度只算 0.3 权重：AI 稿深浅、明暗本来就和像素原版不同，主要抓“换了颜色”（如胸前棕色杖头变成绿衣服）
    d = ol - cl; dE = np.sqrt((0.3 * d[..., 0]) ** 2 + d[..., 1] ** 2 + d[..., 2] ** 2); bad = both & (dE > COLOR_T)
    cb = blobs(bad, omask, COLOR_MIN)
    for x in cb: res['notes'].append(f'颜色/物件不符：{x["at"]}（{x["px"]} 像素）')
    if cb: res['flags'].append('颜色')
    # 细长物件（杖、剑、飘带）：原版里 1–2 像素宽、开运算会去掉的成条部分。
    # 上面的 1 像素容差会把它们吃掉，所以单独比：新稿那里没东西，或颜色明显不同（如杖变成了衣服）
    thin = omask & ~ndi.binary_dilation(ndi.binary_erosion(omask, 1), 1)
    thin[round(b - (b - t) * 0.12):] = False             # 脚下 12% 是阴影边，不算
    tl, tn = ndi.label(thin); tk = np.zeros_like(thin)
    for i in range(1, tn + 1):
        if (tl == i).sum() >= 5: tk |= tl == i
    d0 = lab(oarr[..., :3]) - cl                        # 细物件用不模糊的原版颜色（模糊会把 1 像素的杖抹淡）
    dT = np.sqrt((0.3 * d0[..., 0]) ** 2 + d0[..., 1] ** 2 + d0[..., 2] ** 2)
    tbad = tk & ((small[..., 3] <= 50) | (dT > 25))
    if tk.sum() >= THIN_MIN and tbad.sum() >= tk.sum() * THIN_BAD:
        ys_, xs_ = np.nonzero(tbad)
        res['flags'].append('细物件'); res['notes'].append(f'细长物件（杖/剑/飘带）对不上：{where(ys_, xs_, omask)}（{int(tbad.sum())}/{int(tk.sum())} 像素）')
    diff = dict(thin=tbad, miss=np.any([x['mask'] for x in mb], 0) if mb else np.zeros_like(omask),
                extra=np.any([x['mask'] for x in eb], 0) if eb else np.zeros_like(omask),
                color=np.any([x['mask'] for x in cb], 0) if cb else np.zeros_like(omask))
    res['_cm'] = cm
    return res, big, diff


def render(name, items, title):
    if not items: return
    w = max(o.shape[1] for _, o, *_ in items) * S; h = max(o.shape[0] for _, o, *_ in items) * S
    CW = w * 3 + 16; sheet = Image.new('RGB', (CW * min(6, len(items)) + 8, (h + 120) * ((len(items) + 5) // 6) + 24), (40, 44, 50))
    d = ImageDraw.Draw(sheet); d.text((8, 4), title, fill=(230, 230, 230), font=FONT)
    for i, (fr, oarr, omask, big, diff, res) in enumerate(items):
        x0 = 8 + (i % 6) * CW; y0 = 24 + (i // 6) * (h + 120)
        bg = Image.new('RGBA', (oarr.shape[1] * S, oarr.shape[0] * S), (70, 76, 82, 255))
        o4 = Image.fromarray(oarr).resize(bg.size, Image.NEAREST)
        sheet.paste(Image.alpha_composite(bg, o4).convert('RGB'), (x0, y0))
        sheet.paste(Image.alpha_composite(bg, big).convert('RGB'), (x0 + w + 4, y0))
        ov = np.array(Image.alpha_composite(bg, o4).convert('L').convert('RGB')) // 2
        if diff is not None:
            for key, col in (('miss', (255, 60, 60)), ('extra', (70, 140, 255)), ('color', (255, 220, 40)), ('thin', (255, 60, 220))):
                m = np.kron(diff[key], np.ones((S, S), bool)); ov[m] = col
        sheet.paste(Image.fromarray(ov.astype(np.uint8)), (x0 + 2 * w + 8, y0))
        col = (255, 120, 120) if res['flags'] else (140, 220, 150)
        d.text((x0, y0 + h + 2), f'帧{fr} {DIRS[fr // 3] if fr < 12 else ""} ' + ('、'.join(res['flags']) or '没发现问题'), fill=col, font=FONT)
        for j, n in enumerate(res['notes'][:5]): d.text((x0, y0 + h + 18 + j * 16), n[:34], fill=(210, 210, 210), font=FONT)
    OUT.mkdir(parents=True, exist_ok=True); sheet.save(OUT / f'{name}.jpg', quality=90)


ORIG_SIM = {}


def group_checks(results):
    """组内：同一朝向三帧一模一样；两个朝向的帧一模一样"""
    notes = []; cms = {fr: r['_cm'] for fr, r in results.items() if '_cm' in r}
    def sim(a, b): return CS.corr(bbox_sil(cms[a]), bbox_sil(cms[b]))
    for d in range(4):
        fr = [d * 3 + k for k in range(3) if d * 3 + k in cms]
        if len(fr) == 3 and min(sim(fr[0], fr[1]), sim(fr[0], fr[2])) > 0.995: notes.append(f'{DIRS[d]}三帧几乎一样（没有迈步）')
    first = {d: next((d * 3 + k for k in range(3) if d * 3 + k in cms), None) for d in range(4)}
    for a in range(4):
        for b in range(a + 1, 4):
            fa, fb = first[a], first[b]
            if fa is None or fb is None: continue
            v = sim(fa, fb); res_o = ORIG_SIM.get((fa, fb))
            # 新稿两个朝向几乎一样，而原版这两个朝向明显不同 → 朝向画重复了
            if v > 0.97 and (res_o is None or res_o < v - 0.08):
                notes.append(f'{DIRS[a]}(帧{fa})和{DIRS[b]}(帧{fb})轮廓几乎一样（{v:.2f}，原版 {res_o if res_o is None else round(res_o, 2)}），可能朝向画重复了')
    return notes


def run(name, mgo, figs, opaque_bg=False, title=''):
    of = orig_frames(mgo); results = {}; items = []
    for fr, fig in figs:
        if fr not in of: continue
        oarr, omask = of[fr]
        if fig is None: results[fr] = dict(flags=['空'], notes=['这一格没有抠到人物']); continue
        res, big, diff = compare(fig, oarr, omask, fr); results[fr] = res; items.append((fr, oarr, omask, big, diff, res))
    ORIG_SIM.clear()
    for a_ in of:
        for b_ in of:
            if a_ < b_: ORIG_SIM[(a_, b_)] = CS.corr(bbox_sil(of[a_][1]), bbox_sil(of[b_][1]))
    gnotes = group_checks(results)
    if opaque_bg: gnotes.insert(0, '整张图背景不透明（要求透明通道）')
    render(name, items, f'{title}  组内：' + ('；'.join(gnotes) or '无'))
    for r in results.values(): r.pop('_cm', None)
    flagged = {fr: r for fr, r in results.items() if r['flags']}
    out = dict(name=name, mgo=mgo, frames=len(results), flagged=len(flagged), group=gnotes, results=results,
               sheet=f'pal-25d/data/candidate-check/{name}.jpg', note='自动提示，不代替用户确认')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'{name}.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{name}: {len(results)} 帧，{len(flagged)} 帧有提示；组内 {len(gnotes)} 条 → {out["sheet"]}')
    for fr in sorted(flagged): print(f'  帧{fr} {DIRS[fr // 3] if fr < 12 else ""}: ' + '；'.join(flagged[fr]['notes']))
    for g in gnotes: print('  组内:', g)
    return out


def rng(s):
    out = []
    for p in s.split(','):
        a, _, b = p.partition('-'); out += list(range(int(a), int(b or a) + 1))
    return out


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('sheet'); p.add_argument('png'); p.add_argument('--mgo', type=int, required=True)
    p.add_argument('--grid', default='6x4'); p.add_argument('--cols'); p.add_argument('--rows'); p.add_argument('--frames'); p.add_argument('--name')
    p = sub.add_parser('mgo'); p.add_argument('n', type=int)
    a = ap.parse_args()
    if a.cmd == 'sheet':
        C, R = map(int, a.grid.lower().split('x'))
        cols = rng(a.cols) if a.cols else None; rows = rng(a.rows) if a.rows else None
        figs, opaque = cells(a.png, (C, R), cols, rows)
        k = len(cols) if cols else C
        frames = rng(a.frames) if a.frames else [i // k * 3 + i % k for i in range(len(figs))] if k == 3 else list(range(len(figs)))
        name = a.name or Path(a.png).stem
        run(name, a.mgo, list(zip(frames, figs)), opaque, f'{name}（mgo{a.mgo}）')
    elif a.cmd == 'mgo':
        assets = CS.load_assets(); figs = []
        for fr in range(16):
            x = assets.get(f'mgo:{a.n}:{fr}')
            if x and not x.get('disabled'): figs.append((fr, figure(np.array(CS.hd_frame(x)))))
        run(f'mgo{a.n}-active', a.n, figs, False, f'mgo{a.n} 现在游戏里用的')


if __name__ == '__main__':
    main()
