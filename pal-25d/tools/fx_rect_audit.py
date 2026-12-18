"""战斗特效高清帧裁剪框排查（Claude 2026-12-07，用户：天师符法乱窜 → 接着查其余图集）。
设计见 pal-25d/docs/DESIGN_全部攻击演出编排_2026-12-06.md 第八轮。

  py -3 pal-25d/tools/fx_rect_audit.py audit            逐帧比对，写 pal-25d/data/fx-rect-audit.json，打印问题帧
  py -3 pal-25d/tools/fx_rect_audit.py fix [--apply]    对“杂点撑大”的帧收紧裁剪框；不加 --apply 只试算
  py -3 pal-25d/tools/fx_rect_audit.py sheet <fire:N>   出旧/新逐帧对比图 pal-25d/qa/fx-rect/<fire-N>.jpg

做法：按游戏 hd-assets.mjs 的 contain 规则（spriteBounds 内等比、水平居中、底对齐）把高清帧摆进原版逻辑画布，
和原版小图（fire.mkf / data.mkf 解出来的原帧）的不透明区比重合度（IoU）。只读原版数据。
"""
from pathlib import Path
import sys, json, argparse
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/hd-reference'))
import extract as X  # noqa: E402

HD = ROOT / 'resources/pal98-hd'
MAN = HD / 'battle/manifest.json'
OUTJ = ROOT / 'pal-25d/data/fx-rect-audit.json'
QA = ROOT / 'pal-25d/qa/fx-rect'
T = 24                                        # 实体阈值：格子里的杂点 alpha < 20

_pal = None
_spr = {}
_img = {}


def palette():
    global _pal
    if _pal is None:
        pb = X.chunk((X.SRC / 'pat.mkf').read_bytes(), 0); _pal = [tuple(v << 2 for v in pb[i:i + 3]) for i in range(0, 768, 3)]
    return _pal


def orig(key):
    """原版帧 alpha（逻辑尺寸）。key 如 fire:32:3。"""
    kind, n, i = key.split(':'); n, i = int(n), int(i)
    if (kind, n) not in _spr:
        b = (X.SRC / f'{kind}.mkf').read_bytes(); raw = X.chunk(b, n)
        try: _spr[(kind, n)] = X.yj2(raw)
        except Exception: _spr[(kind, n)] = raw
    im = X.tile(_spr[(kind, n)], i, palette())
    return None if im is None else np.asarray(im)[..., 3] > 0


def hd_img(rel):
    if rel not in _img: _img[rel] = np.asarray(Image.open(HD / rel).convert('RGBA'))
    return _img[rel]


def place(a, rect):
    """按 contain 规则把 rect 摆进逻辑画布，返回 alpha（0..1，逻辑尺寸）。"""
    w, h = a['logicalSize']; bx, by, bw, bh = a.get('spriteBounds') or [0, 0, w, h]
    sx, sy, sw, sh = rect; im = hd_img(a['image'])
    crop = im[max(sy, 0):sy + sh, max(sx, 0):sx + sw, 3]
    if crop.size == 0: return np.zeros((h, w), np.float32)
    s = min(bw / sw, bh / sh); dw, dh = max(1, round(sw * s)), max(1, round(sh * s))
    dx, dy = round(bx + (bw - dw) / 2), round(by + bh - dh)
    small = np.asarray(Image.fromarray(crop).resize((dw, dh), Image.BOX)).astype(np.float32) / 255
    out = np.zeros((h, w), np.float32)
    x0, y0 = max(dx, 0), max(dy, 0); x1, y1 = min(dx + dw, w), min(dy + dh, h)
    if x1 > x0 and y1 > y0: out[y0:y1, x0:x1] = small[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
    if a.get('flipX'): out = out[:, ::-1]
    return out


def iou(m, o):
    m = m > 0.3
    u = (m | o).sum(); return float((m & o).sum() / u) if u else 1.0


def geo(m, o):
    """位置/大小/覆盖：返回 (中心偏移x, 中心偏移y, 宽比, 高比, 面积比)；任一侧为空返回 None。"""
    m = m > 0.3
    if not m.any() or not o.any(): return None
    def bb(q): ys, xs = np.where(q); return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    a, b = bb(m), bb(o)
    return ((a[0] + a[2] - b[0] - b[2]) / 2, (a[1] + a[3] - b[1] - b[3]) / 2, (a[2] - a[0]) / (b[2] - b[0]), (a[3] - a[1]) / (b[3] - b[1]), m.sum() / o.sum())


def flags(m, o, a):
    g = geo(m, o); w, h = a['logicalSize']
    if g is None: return ['empty'] if o.any() and not (m > 0.3).any() else []
    dx, dy, rw, rh, ar = g; f = []
    if abs(dx) > max(6, 0.08 * w) or abs(dy) > max(6, 0.08 * h): f.append('shift')
    if not (0.7 <= rw <= 1.4) or not (0.7 <= rh <= 1.4): f.append('scale')
    if ar > 4 and (m > 0.3).mean() > 0.3: f.append('haze')
    return f


def solid_rect(a, rect):
    """旧框内 alpha>=T 的实体包围盒，按 spriteBounds 比例补边（中心不变）。"""
    sx, sy, sw, sh = rect; im = hd_img(a['image'])[..., 3]
    sub = im[max(sy, 0):sy + sh, max(sx, 0):sx + sw]
    ys, xs = np.where(sub >= T)
    if not len(xs): return None
    x0, y0, x1, y1 = xs.min() + max(sx, 0), ys.min() + max(sy, 0), xs.max() + 1 + max(sx, 0), ys.max() + 1 + max(sy, 0)
    w, h = a['logicalSize']; _, _, bw, bh = a.get('spriteBounds') or [0, 0, w, h]; asp = bw / bh
    W, H = x1 - x0, y1 - y0
    if W / H < asp: nw, nh = H * asp, H
    else: nw, nh = W, W / asp
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return [int(round(cx - nw / 2)), int(round(cy - nh / 2)), int(round(nw)), int(round(nh))]


def entries(m, only=None):
    for k, a in m['assets'].items():
        if not isinstance(a, dict) or 'original-restored' not in a.get('image', '') or a.get('fit') != 'contain': continue
        if only and k.rsplit(':', 1)[0] != only: continue
        yield k, a


def cmd_audit(args):
    m = json.loads(MAN.read_text(encoding='utf-8')); res = {}
    for k, a in entries(m, args.only):
        try: o = orig(k)
        except Exception as e: res[k] = dict(err=str(e)); continue
        if o is None: continue
        po = place(a, a['sourceRect']); old = iou(po, o)
        nr = solid_rect(a, a['sourceRect']); pn = place(a, nr) if nr else None; new = iou(pn, o) if nr else 0
        res[k] = dict(old=round(old, 3), new=round(new, 3), rect=a['sourceRect'], solid=nr, flags=flags(po, o, a), flagsNew=flags(pn, o, a) if nr else ['none'])
    OUTJ.write_text(json.dumps(res, indent=1), encoding='utf-8')
    by = {}
    for k, r in res.items(): by.setdefault(k.rsplit(':', 1)[0], []).append((k, r))
    for f, l in sorted(by.items(), key=lambda x: (x[0].split(':')[0], int(x[0].split(':')[1]))):
        bad = [(k, r) for k, r in l if r.get('flags')]
        if bad: print(f, f'{len(bad)}/{len(l)} 帧有问题：', ' '.join(f"{k.rsplit(':', 1)[1]}{'/'.join(r['flags'])}{'→ok' if not r['flagsNew'] else ''}" for k, r in bad[:14]))
    print('写入', OUTJ.relative_to(ROOT))


def cmd_fix(args):
    res = json.loads(OUTJ.read_text(encoding='utf-8'))
    fix = {k: r for k, r in res.items() if r.get('flags') and r['solid'] and not r['flagsNew'] and r['new'] >= r['old'] - 0.05}
    left = {k: r for k, r in res.items() if r.get('flags') and k not in fix}
    print(f'可自动收紧 {len(fix)} 帧；仍需人工 {len(left)} 帧')
    for k, r in sorted(left.items()): print('  人工', k, r['flags'], r['old'], '→', r['new'], r['flagsNew'])
    if not args.apply: return
    lock = ROOT / 'plan/locks/manifest.lock'
    if lock.exists(): raise SystemExit('manifest.lock 被占用：' + lock.read_text(encoding='utf-8'))
    lock.write_text('Claude fx_rect_audit fix', encoding='utf-8')
    try:
        raw = MAN.read_text(encoding='utf-8'); m = json.loads(raw)
        for k, r in fix.items():
            a = m['assets'][k]; a['sourceRect'] = r['solid']
            a['sourceRectNote'] = f'2026-12-07 Claude fx_rect_audit: 旧框 {r["rect"]} 含淡色杂点/邻格，按 alpha>={T} 实体盒重算（与原版重合 {r["old"]}→{r["new"]}）'
        MAN.write_text(json.dumps(m, ensure_ascii=False, indent=2) + ('\n' if raw.endswith('\n') else ''), encoding='utf-8')
    finally: lock.unlink()
    print('已写入', len(fix), '帧')


def cmd_sheet(args):
    m = json.loads(MAN.read_text(encoding='utf-8')); res = json.loads(OUTJ.read_text(encoding='utf-8'))
    ks = sorted([k for k, _ in entries(m, args.fam)], key=lambda k: int(k.rsplit(':', 1)[1]))
    w, h = m['assets'][ks[0]]['logicalSize']; S = max(1, 160 // max(w, h) + 1) if max(w, h) < 160 else 1
    rows = []
    for k in ks:
        a = m['assets'][k]; o = orig(k)
        if o is None: continue
        cells = [o.astype(np.float32), place(a, res.get(k, {}).get('rect', a['sourceRect'])), place(a, a['sourceRect'])]
        row = Image.new('RGB', (3 * w * S + 120, h * S), 'black'); d = ImageDraw.Draw(row)
        for j, c in enumerate(cells): row.paste(Image.fromarray((c * 255).astype(np.uint8)).resize((w * S, h * S)).convert('RGB'), (120 + j * w * S, 0))
        r = res.get(k, {}); d.text((2, 2), f"{k}\n{r.get('old')}\n->{r.get('new')}", fill='yellow'); rows.append(row)
    out = Image.new('RGB', (rows[0].width, sum(r.height for r in rows)))
    y = 0
    for r in rows: out.paste(r, (0, y)); y += r.height
    QA.mkdir(parents=True, exist_ok=True); p = QA / f"{args.fam.replace(':', '-')}.jpg"; out.save(p, quality=80)
    print('对比图（原版 | 审计时的框 | 当前框）', p.relative_to(ROOT))


def ncc_search(R, Tm):
    """R、Tm 为 float alpha；返回 (得分, x, y)：归一化互相关最大处（模板左上角）。"""
    th, tw = Tm.shape; H, W = R.shape
    if H < th or W < tw: return (0, 0, 0)
    F = np.fft.rfft2(R, (H + th, W + tw)); G = np.fft.rfft2(Tm[::-1, ::-1], (H + th, W + tw))
    c = np.fft.irfft2(F * G, (H + th, W + tw))[th - 1:H, tw - 1:W]
    I = np.pad(np.cumsum(np.cumsum(R * R, 0), 1), ((1, 0), (1, 0)))
    loc = I[th:, tw:] - I[:-th, tw:] - I[th:, :-tw] + I[:-th, :-tw]
    sc = c / np.sqrt(np.maximum(loc, 1e-6) * (Tm * Tm).sum())
    sc[loc < 0.05 * (Tm * Tm).sum()] = 0
    y, x = np.unravel_index(np.argmax(sc), sc.shape); return (float(sc[y, x]), int(x), int(y))


def relocate(m, k, scale):
    a = m['assets'][k]; o = orig(k); w, h = a['logicalSize']; bx, by, bw, bh = a.get('spriteBounds') or [0, 0, w, h]
    tw, th = max(2, round(bw * scale)), max(2, round(bh * scale))
    Tm = np.asarray(Image.fromarray((o[by:by + bh, bx:bx + bw] * 255).astype(np.uint8)).resize((tw, th), Image.BILINEAR)).astype(np.float32) / 255
    A = hd_img(a['image'])[..., 3].astype(np.float32) / 255; H, W = A.shape
    sx, sy, sw, sh = a['sourceRect']; cx, cy = sx + sw / 2, sy + sh / 2
    x0, y0 = int(max(0, cx - 2 * tw)), int(max(0, cy - 2 * th)); x1, y1 = int(min(W, cx + 2 * tw)), int(min(H, cy + 2 * th))
    sc, x, y = ncc_search(A[y0:y1, x0:x1], Tm)
    return sc, [x0 + x, y0 + y, tw, th]


def cmd_relocate(args):
    m = json.loads(MAN.read_text(encoding='utf-8')); res = json.loads(OUTJ.read_text(encoding='utf-8'))
    fams = sorted({k.rsplit(':', 1)[0] for k, r in res.items() if r.get('flags') and 'haze' not in r['flags']} - set(args.skip.split(',')))
    plan = {}
    for f in fams:
        ks = [k for k, _ in entries(m, f)]
        rat = [min(m['assets'][k]['sourceRect'][2] / (m['assets'][k].get('spriteBounds') or [0, 0, *m['assets'][k]['logicalSize']])[2],
                   m['assets'][k]['sourceRect'][3] / (m['assets'][k].get('spriteBounds') or [0, 0, *m['assets'][k]['logicalSize']])[3]) for k in ks if not res.get(k, {}).get('flags')]
        if not rat: rat = [min(m['assets'][k]['sourceRect'][2] / (m['assets'][k].get('spriteBounds') or [0, 0, *m['assets'][k]['logicalSize']])[2],
                              m['assets'][k]['sourceRect'][3] / (m['assets'][k].get('spriteBounds') or [0, 0, *m['assets'][k]['logicalSize']])[3]) for k in ks]
        scale = float(np.median(rat))
        for k in ks:
            r = res.get(k)
            if not r or not r.get('flags'): continue
            a = m['assets'][k]; o = orig(k); po = place(a, a['sourceRect'])
            sc, nr = relocate(m, k, scale); pn = place(a, nr); ni = iou(pn, o); nf = flags(pn, o, a)
            if sc > 0.45 and ni >= max(0.3, r['old'] + 0.08) and not ({'shift', 'empty'} & set(nf)): plan[k] = ('move', nr, r['old'], ni, sc)
            elif r['solid'] and not r['flagsNew'] and r['new'] >= max(0.3, r['old'] - 0.05): plan[k] = ('move', r['solid'], r['old'], r['new'], 0)
            elif (po > 0.3).sum() < 0.35 * o.sum() or 'empty' in r['flags'] or ({'shift'} & set(r['flags']) and r['old'] < 0.2): plan[k] = ('disable', None, r['old'], ni, sc)
            else: plan[k] = ('keep', None, r['old'], ni, sc)
    for f in fams:                                                                 # 一套动画里要回退的帧 >= 50%：整套回退原版，免得高清/原版来回切
        ks = [k for k, _ in entries(m, f)]
        if sum(plan.get(k, ('',))[0] == 'disable' for k in ks) >= 0.5 * len(ks):
            for k in ks: r = res.get(k, {}); plan[k] = ('disable', None, r.get('old', 0), 0, 0)
    cnt = {}
    for k, v in plan.items(): cnt[v[0]] = cnt.get(v[0], 0) + 1
    print(cnt)
    for f in fams:
        l = [(k, v) for k, v in plan.items() if k.rsplit(':', 1)[0] == f]
        print(f, ' '.join(f"{k.rsplit(':', 1)[1]}:{v[0][0]}{v[2]:.2f}>{v[3]:.2f}" for k, v in sorted(l, key=lambda x: int(x[0].rsplit(':', 1)[1]))))
    (ROOT / 'pal-25d/data/fx-rect-plan.json').write_text(json.dumps(plan, indent=1), encoding='utf-8')
    if not args.apply: return
    lock = ROOT / 'plan/locks/manifest.lock'
    if lock.exists(): raise SystemExit('manifest.lock 被占用：' + lock.read_text(encoding='utf-8'))
    lock.write_text('Claude fx_rect_audit relocate', encoding='utf-8')
    try:
        raw = MAN.read_text(encoding='utf-8'); m = json.loads(raw)
        for k, (act, nr, old, new, sc) in plan.items():
            a = m['assets'][k]
            if act == 'move':
                a['sourceRectBefore'] = a['sourceRect']; a['sourceRect'] = nr
                a['sourceRectNote'] = f'2026-12-07 Claude fx_rect_audit: 按原版轮廓在图集里重新定位（与原版重合 {old:.2f}→{new:.2f}）'
            elif act == 'disable':
                a['disabled'] = True
                a['disabledReason'] = f'2026-12-07 Claude fx_rect_audit: 高清图集里这一帧（或本套一半以上的帧）缺失/错位（本帧与原版重合 {old:.2f}），回退原版像素帧，待重做'
        MAN.write_text(json.dumps(m, ensure_ascii=False, indent=2) + ('\n' if raw.endswith('\n') else ''), encoding='utf-8')
    finally: lock.unlink()
    print('已写入')


def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('audit'); p.add_argument('--only')
    p = sp.add_parser('fix'); p.add_argument('--apply', action='store_true')
    p = sp.add_parser('sheet'); p.add_argument('fam')
    p = sp.add_parser('relocate'); p.add_argument('--apply', action='store_true'); p.add_argument('--skip', default='data:10')
    a = ap.parse_args(); dict(audit=cmd_audit, fix=cmd_fix, sheet=cmd_sheet, relocate=cmd_relocate)[a.cmd](a)


if __name__ == '__main__':
    main()
