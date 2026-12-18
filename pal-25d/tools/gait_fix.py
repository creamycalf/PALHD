"""人物走路帧步态修复（2026-12-08，Claude）。设计 pal-25d/docs/DESIGN_步态修复工具_2026-12-08.md。

问题：AI 生图画行走图时，同一朝向的两个迈步帧（帧 1/2、4/5、7/8、10/11）经常是同一只脚在前，靠重画改不过来。
做法：保留 AI 稿外形。对每个朝向，如果帧 2 的腿和帧 1 是同一步，就把帧 1 腰线以下的腿脚左右镜像（以身体中线为轴），
接到帧 2 的上半身下面，作为“另一只脚在前”的那一步。杖、剑这类细长道具不跟着镜像，按帧 2 原样保留。
站姿帧（0/3/6/9）和本来就换了脚的朝向不动。

用法：
  py -3 pal-25d/tools/gait_fix.py <12 张单帧目录 frame00..11.png 或整张图 --grid 6x4 --cols 0-2> --mgo 443 [--name 443-v1] [--leg 0.30] [--force 0,2] [--keep 1]
    --leg   腰线位置（从脚底往上占身高的比例），长袍可适当调大到衣摆以上
    --force 强制修的朝向（0 左下 1 左上 2 右上 3 右下），不看自动判断
    --keep  不修的朝向
输出：pal-25d/data/gait-fix/<名字>/frame00..11.png（画布尺寸和输入一样，锚点、sourceRect 不用改）、
      report.json、compare.jpg（每朝向：帧1｜原帧2｜修后帧2）、walk-before.gif、walk-after.gif
修后帧只是候选：不改登记、不接入游戏；要跑 check_candidate，并把 GIF 给用户看。
"""
import json, sys, argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
import check_candidate as CC

ROOT = CC.ROOT
OUT = ROOT / 'pal-25d/data/gait-fix'
DIRS = CC.DIRS
CYCLE = [1, 0, 2, 0]
SAME_MARGIN = 0.03     # 帧2 腿部像帧1 比像“帧1 镜像腿”多这么多，就判为同一步


def body_frame(mask):
    """顶、底、身高、身体中线（躯干 30–60% 高度的中位 x，避开杖和飘带）、躯干宽"""
    ys, xs = np.nonzero(mask); t, b = ys.min(), ys.max() + 1; H = b - t
    bx = np.nonzero(mask[t + int(H * 0.3):t + int(H * 0.6)])[1]
    cx = float(np.median(bx)) if len(bx) else (xs.min() + xs.max()) / 2
    w = float(np.percentile(bx, 90) - np.percentile(bx, 10)) if len(bx) else float(xs.max() - xs.min())
    return dict(t=int(t), b=int(b), H=int(H), cx=cx, w=max(w, 1.0))


def thin_props(arr, bf):
    """细长道具（杖、剑、长棍）：横向连续宽度很窄、竖向又很长的连通块"""
    m = arr[..., 3] > 96; H, W = m.shape
    maxw = max(3, round(bf['H'] * 0.045))
    run = np.zeros(m.shape, np.int32)                 # 每个像素所在横向连续段的长度
    for y in range(H):
        xs = np.flatnonzero(np.diff(np.concatenate([[0], m[y].astype(np.int8), [0]])))
        for x0, x1 in zip(xs[::2], xs[1::2]): run[y, x0:x1] = x1 - x0
    thin = m & (run <= maxw)
    lab, n = CC.ndi.label(thin); keep = np.zeros_like(m)
    for i in range(1, n + 1):
        ys = np.nonzero(lab == i)[0]
        if ys.max() - ys.min() >= bf['H'] * 0.22: keep |= lab == i
    return CC.ndi.binary_dilation(keep, 2) & m


def to_body(arr, bf, ref):
    """把一帧按身高缩放、中线和脚底对齐到参考身体坐标 ref 上，画布和 ref 的帧一样大"""
    k = ref['H'] / bf['H']
    im = Image.fromarray(arr).resize((max(1, round(arr.shape[1] * k)), max(1, round(arr.shape[0] * k))), Image.LANCZOS)
    Hh, Ww = ref['size']
    ox, oy = round(ref['cx'] - bf['cx'] * k), round(ref['b'] - bf['b'] * k)
    big = Image.new('RGBA', (Ww + 2 * im.width, Hh + 2 * im.height), (0, 0, 0, 0))
    big.alpha_composite(im, (ox + im.width, oy + im.height))
    return np.array(big.crop((im.width, im.height, im.width + Ww, im.height + Hh)))


def legs(arr, bf, leg, flip=False, props=None):
    """腰线以下的腿脚层（去掉细长道具），可选以中线为轴左右镜像"""
    a = arr.copy()
    if props is not None: a[props] = 0
    a[:int(bf['b'] - bf['H'] * leg)] = 0
    if flip:
        W = a.shape[1]; sx = np.round(2 * bf['cx'] - np.arange(W)).astype(int)
        ok = (sx >= 0) & (sx < W)
        a = a[:, np.clip(sx, 0, W - 1)] * ok[None, :, None]
    return a.astype(np.uint8)


def sim(a, b):
    """腿脚层相似度：alpha 和颜色一起，降采样后算相关"""
    def v(x):
        f = np.array(Image.fromarray(x).resize((24, 24), Image.BOX)).astype(np.float32)
        al = f[..., 3:4] / 255; return np.concatenate([(f[..., :3] * al).ravel() / 255, al.ravel() * 2])
    x, y = v(a), v(b); x -= x.mean(); y -= y.mean()
    return float((x * y).sum() / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-6))


def over(bottom, top):
    """top 盖在 bottom 上（非预乘 RGBA，float）"""
    ta = top[..., 3:4] / 255; ba = bottom[..., 3:4] / 255
    oa = ta + ba * (1 - ta)
    rgb = np.where(oa > 0, (top[..., :3] * ta + bottom[..., :3] * ba * (1 - ta)) / np.maximum(oa, 1e-6), 0)
    return np.concatenate([rgb, oa * 255], -1)


def fix_dir(f1, f2, leg, force=False):
    """返回 (新帧2, 记录)"""
    b1, b2 = body_frame(f1[..., 3] > 96), body_frame(f2[..., 3] > 96); b2['size'] = f2.shape[:2]
    a1 = to_body(f1, b1, b2)                                   # 帧1 对齐到帧2 的身体坐标
    p1, p2 = thin_props(a1, b2), thin_props(f2, b2)
    L1, L1f, L2 = legs(a1, b2, leg, False, p1), legs(a1, b2, leg, True, p1), legs(f2, b2, leg, False, p2)
    s_same, s_flip = sim(L2, L1), sim(L2, L1f)
    rec = dict(sameAsStep1=round(s_same, 3), likeMirroredStep1=round(s_flip, 3))
    if not force and s_same < s_flip + SAME_MARGIN:
        rec.update(fixed=False, why='帧2 和帧1 已经不是同一步，不动'); return f2, rec
    # 帧2 上半身 + 帧1 镜像腿；腰线处 6% 身高渐变；帧2 自己的道具最后贴回
    H = f2.shape[0]; y0 = b2['b'] - b2['H'] * leg
    ramp = np.clip((np.arange(H) - y0) / max(1.0, b2['H'] * 0.06), 0, 1)[:, None, None]
    up = f2.astype(np.float32).copy(); up[p2] = 0
    upper = up.copy(); upper[..., 3:4] *= (1 - ramp)
    lower = L1f.astype(np.float32); lower[..., 3:4] *= ramp
    out = over(lower, upper)
    props = np.zeros_like(f2, dtype=np.float32); props[p2] = f2[p2]
    out = over(out, props)
    rec.update(fixed=True, why='帧2 和帧1 是同一只脚在前：用帧1 腿部镜像替换' + ('（强制）' if force else ''))
    return np.clip(out, 0, 255).astype(np.uint8), rec


def strip(frames, h=180):
    """四向走路 GIF：每个朝向一格，按引擎顺序 1,0,2,0 播；全组统一缩放、画布底边（锚点）对齐"""
    W = 4 * h; imgs = []; s = h / max(a.shape[0] for a in frames.values())
    for step in CYCLE:
        canvas = Image.new('RGBA', (W, h + 10), (70, 76, 82, 255))
        for d in range(4):
            a = frames.get(d * 3 + step)
            if a is None: continue
            im = Image.fromarray(a).resize((max(1, round(a.shape[1] * s)), max(1, round(a.shape[0] * s))), Image.LANCZOS)
            canvas.alpha_composite(im, (d * h + (h - im.width) // 2, 5 + h - im.height))
        imgs.append(canvas.convert('P', palette=Image.ADAPTIVE))
    return imgs


def compare_sheet(before, after, recs, path, h=260):
    cw = 3 * 150 + 30
    sheet = Image.new('RGB', (cw * 4, h + 60), (40, 44, 50)); d = ImageDraw.Draw(sheet)
    s = h / max(a.shape[0] for a in before.values())
    for di in range(4):
        x0 = di * cw
        for j, a in enumerate((before.get(di * 3 + 1), before.get(di * 3 + 2), after.get(di * 3 + 2))):
            if a is None: continue
            im = Image.fromarray(a).resize((round(a.shape[1] * s), round(a.shape[0] * s)), Image.LANCZOS)
            sheet.paste(im, (x0 + 150 * j + (150 - im.width) // 2, 20 + h - im.height), im)
        r = recs.get(di)
        d.text((x0, 2), f'{DIRS[di]}：帧1 ｜ 原帧2 ｜ 修后帧2', fill=(220, 220, 220), font=CC.FONT)
        if r: d.text((x0, h + 26), ('已修 ' if r['fixed'] else '未动 ') + r['why'][:26], fill=(140, 220, 150) if r['fixed'] else (200, 200, 200), font=CC.FONT)
    sheet.save(path, quality=90)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dir'); ap.add_argument('--mgo', type=int, required=True); ap.add_argument('--name')
    ap.add_argument('--leg', type=float, default=0.30); ap.add_argument('--force', default=''); ap.add_argument('--keep', default='')
    ap.add_argument('--grid', default='6x4', help='输入是整张图时：列x行'); ap.add_argument('--cols', default='0-2', help='输入是整张图时取哪几列（每行 3 帧）')
    a = ap.parse_args()
    src = Path(a.dir); name = a.name or f'mgo{a.mgo}-{src.name}'
    force = {int(x) for x in a.force.split(',') if x}; keep = {int(x) for x in a.keep.split(',') if x}
    out = OUT / name; out.mkdir(parents=True, exist_ok=True)
    before = {}
    if src.is_file():                                   # 整张图：按格切，每格抠出人物（画布=人物外框，脚底=画布底）
        C, R = map(int, a.grid.lower().split('x'))
        figs, _ = CC.cells(src, (C, R), CC.rng(a.cols), None)
        for fr, f in enumerate(figs[:12]):
            if f is not None: before[fr] = f
    for fr in range(12):
        p = src / f'frame{fr:02d}.png'
        if src.is_dir() and p.exists(): before[fr] = np.array(Image.open(p).convert('RGBA'))
    after = dict(before); recs = {}
    for di in range(4):
        f1, f2 = before.get(di * 3 + 1), before.get(di * 3 + 2)
        if f1 is None or f2 is None: continue
        if di in keep: recs[di] = dict(fixed=False, why='按参数不修'); continue
        after[di * 3 + 2], recs[di] = fix_dir(f1, f2, a.leg, di in force)
    for fr, arr in after.items(): Image.fromarray(arr).save(out / f'frame{fr:02d}.png')
    for tag, fs in (('before', before), ('after', after)):
        g = strip(fs); g[0].save(out / f'walk-{tag}.gif', save_all=True, append_images=g[1:], duration=180, loop=0)
    compare_sheet(before, after, recs, out / 'compare.jpg')
    rep = dict(name=name, mgo=a.mgo, source=str(src), leg=a.leg,
               dirs={DIRS[k]: v for k, v in recs.items()},
               note='修后帧只是候选，不改登记、不接入；画布和输入一样，锚点不变。要跑 check_candidate 并给用户看 GIF。')
    (out / 'report.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{name}: 修了 {sum(r["fixed"] for r in recs.values())} 个朝向 → pal-25d/data/gait-fix/{name}/')
    for k, r in recs.items(): print(f'  {DIRS[k]}: {"已修" if r["fixed"] else "未动"} 同一步{r.get("sameAsStep1")} 像镜像{r.get("likeMirroredStep1")} {r["why"]}')


if __name__ == '__main__':
    main()
