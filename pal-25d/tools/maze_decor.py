"""迷宫点缀生图：超分底图打底，Codex 只给“路以外”生图点缀，路一个像素都不变（Claude 2026-12-06）。
设计见 pal-25d/docs/DESIGN_迷宫点缀生图_2026-12-06.md。

  py -3.11 pal-25d/tools/maze_decor.py next [--n 8] [--family A] [--maps 40,41]
  py -3.11 pal-25d/tools/maze_decor.py prep <块号>                 例：M1-map40-sr-0002
      → plan/scratch/maze-decor/<块号>/canvas.png（生图参考图，本块外扩 128 像素、邻块已点缀的用点缀版）、prompt.txt、meta.json
  py -3.11 pal-25d/tools/maze_decor.py finish <块号> <生成图路径> [--note 一句话]
      → 只取本块中间部分；保护区（路、墙、台阶、轮廓、门口）逐像素用超分底图；自由区用生成图，羽化只往自由区里收；
        存新版、拿锁写 manifest（新块启用，超分块 inactive 留档）、写记录、出审图图 review.jpg
  py -3.11 pal-25d/tools/maze_decor.py mark <块号> <rework|skip|done> "原因"    rework 会把 manifest 退回超分块
  py -3.11 pal-25d/tools/maze_decor.py status
  py -3.11 pal-25d/tools/maze_decor.py mask <地图号>                出保护区预览（只给人看，不要喂给生图）
  墙面重画模式（2026-12-06 用户：“隐龙窟的墙……根据游戏场景风格改改”，设计 pal-25d/docs/DESIGN_迷宫墙面重绘_2026-12-06.md）：
  prep / finish / mask 加 --walls：只锁可走路面（原碰撞 + 阻挡事件连通、且是平滑地面图块）、事件点周围、人物会被前景盖住的地方；
  墙面和深渊都交给生图，墙面按 pal-25d/data/maze-wall-style.json 的本图材质重画。finish 另查墙面没被画没（亮度不低于原来六成）。

只读原版数据；不改碰撞、事件、剧情；不删除任何图片。
"""
from pathlib import Path
import sys, json, argparse, hashlib, time, re
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'pal-25d/tools')); sys.path.insert(0, str(ROOT / 'tools/hd-reference'))
import unit_run as U  # noqa: E402  锁、读写
import deco_mask as DM  # noqa: E402  原碰撞连通搜索、事件点

FAM = json.loads((ROOT / 'pal-25d/data/maze-families.json').read_text(encoding='utf-8'))['families']
ORDER = ['A', 'D', 'C', 'B']                     # 设计：A 族最空先做，D 族室外偏糊其次
SR_LOG = ROOT / 'plan/inventory/maze-sr'
INV = ROOT / 'plan/inventory/maze-decor'
OUT = U.HD / 'scenes/maze-decor'
SCR = ROOT / 'plan/scratch/maze-decor'
REF = ROOT / 'resources/pal98-reference'
D = 2.5
PAD = 128                                        # 生图画布外扩（HD 像素）
MIN_FREE = 0.08                                  # 自由区比例低于此不出单元
DONE = ('done', 'skip')

THEME = {
    'A': ('The pure-black areas are the bottomless abyss of a dark cave labyrinth seen from above. Fill ONLY those black areas with deep, dim, low-contrast '
          'abyss scenery far BELOW the walkways: distant broken rock pillars and stalactite tips fading into darkness, faint cold mist, a few dim glowing '
          'crystals or will-o-wisps deep down, rusted hanging chains, scattered old bones and moss on far-away ledges. Everything must be clearly darker than the '
          'walkways and read as far below them, fading to black near the walkway edges.'),
    'B': ('This is a solid-floor maze. On wall tops and unreachable floor areas add subtle detail that matches the original materials: moss patches, cracks, '
          'small rubble, a few old bones, cobwebs in corners, damp stains. Keep every wall outline and the floor colors of the original.'),
    'C': ('This is a coloured abyss / otherworld maze. In the unreachable abyss areas keep the original colour palette and add drifting luminous mist, '
          'tiny floating light motes, faint distant floating rocks and soft energy swirls, all lower contrast than the walkways.'),
    'D': ('This is an outdoor terrain maze. In unreachable ground areas enrich the original look with the same kinds of things the original shows: varied grass '
          'tufts, low shrubs, small wildflowers, scattered stones, exposed tree roots, fallen leaves, crisp painterly texture instead of blur. Keep the original '
          'terrain colours and tree-crown silhouettes; do not add any path-like dirt strips.'),
}


def fam_of(n): return next(k for k, f in FAM.items() if n in f['maps'])
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(p): return Path(p).resolve().relative_to(ROOT).as_posix()
def sr_rec(n): return json.loads((SR_LOG / f'map{n}.json').read_text(encoding='utf-8'))


def load_state(n):
    p = INV / f'map{n}.json'
    if p.exists(): return json.loads(p.read_text(encoding='utf-8'))
    return dict(map=n, family=fam_of(n), tiles={})


def save_state(st):
    INV.mkdir(parents=True, exist_ok=True)
    (INV / f'map{st["map"]}.json').write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding='utf-8')


def world(name, n):
    return Image.open(REF / f'map-{n}-{name}-full.png').convert('RGBA').crop((16, 32, 2064, 2080))


def dilate(m, k):
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(k))) > 127 if k > 1 else m


def erode(m, k):
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(k))) > 127 if k > 1 else m


_PC = {}


def path_cells(n):
    """原碰撞走廊：把地图外圈当墙封死后按连通块分，含事件点、且不超过全图一半的块算路（原版只封走廊两侧，外面也标“可走”）。"""
    if n in _PC: return _PC[n]
    from collections import deque
    coll = np.array(json.loads((REF / f'map-{n}-collision.json').read_text()), np.uint8)
    def cell_of(x, y):
        X, Y, h = x // 32, y // 16, 0; xr, yr = x % 32, y % 16
        if xr + yr * 2 >= 16:
            if xr + yr * 2 >= 48: X += 1; Y += 1
            elif 32 - xr + yr * 2 < 16: X += 1
            elif 32 - xr + yr * 2 < 48: h = 1
            else: Y += 1
        return X, Y, h
    def ok(x, y):
        X, Y, h = cell_of(x, y); return 1 <= X < 63 and 1 <= Y < 127 and coll[Y * 2 + h, X] == 0
    lab, cs = {}, []
    for y in range(0, 2048, 8):
        for x in range(0, 2048, 16):
            if (x // 16 + y // 8) % 2 or (x, y) in lab or not ok(x, y): continue
            k = len(cs); lab[(x, y)] = k; q = deque([(x, y)]); c = []
            while q:
                p = q.popleft(); c.append(p)
                for dx, dy in ((-16, 8), (-16, -8), (16, -8), (16, 8)):
                    r = (p[0] + dx, p[1] + dy)
                    if 0 <= r[0] < 2048 and 0 <= r[1] < 2048 and r not in lab and ok(*r): lab[r] = k; q.append(r)
            cs.append(c)
    tot = sum(map(len, cs)); keep = set()
    for x, y in DM.event_points(n)[0]:
        bx, by = round(x / 16) * 16, round(y / 8) * 8
        for dx, dy in ((0, 0), (0, 8), (0, -8), (16, 0), (-16, 0)):
            r = (bx + dx, by + dy)
            if r in lab and len(cs[lab[r]]) <= tot / 2: keep.add(lab[r]); break
    m = np.zeros((2048, 2048), bool)
    for k in keep:
        for x, y in cs[k]: m[max(y - 8, 0):y + 8, max(x - 16, 0):x + 16] = True     # 每个步进点约占一个菱形格
    _PC[n] = m
    return m


# ---------- 保护区（逻辑像素，世界坐标 2048x2048；True = 必须保持超分底图原样） ----------
def protect_mask(n):
    p = _protect_mask(n)
    return p | behind_wall(n) if fam_of(n) == 'A' else p


def _protect_mask(n):
    cache = INV / f'map{n}-protect.png'
    if cache.exists(): return np.asarray(Image.open(cache)) > 127
    fam = fam_of(n)
    comp = np.asarray(world('composite', n).convert('RGB')).astype(np.float32)
    lum = comp.mean(2)
    if fam == 'A':
        # 原版不是黑的地方（路、墙、台阶、崖壁）外扩 2，再留 2 像素黑缝
        prot = dilate(lum >= 10, 9)
    elif fam in ('B', 'C'):
        # 原版的“底色”（深渊或迷宫外平地）：取地图边缘一圈的中位色，和它相近的大片区域才可点缀
        inside = lum > 6
        band = np.zeros_like(inside); band[:48] = band[-48:] = True; band[:, :48] = band[:, -48:] = True
        blur = np.asarray(Image.fromarray(comp.astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))).astype(np.float32)
        smp = blur[band & inside]; med = np.median(smp, 0); mad = np.median(np.abs(smp - med).sum(1))
        dist = np.abs(blur - med).sum(2)
        bg = (dist < max(24.0, 4 * mad)) & inside
        # 只认从地图边缘连过来、通道宽于约 13 像素的底色（墙围住的迷宫内部地面进不来）
        core = erode(bg, 13)[::4, ::4]
        from collections import deque
        h, w = core.shape; seen = np.zeros_like(core); q = deque()
        for y in range(h):
            for x in (0, w - 1):
                if core[y, x] and not seen[y, x]: seen[y, x] = True; q.append((y, x))
        for x in range(w):
            for y in (0, h - 1):
                if core[y, x] and not seen[y, x]: seen[y, x] = True; q.append((y, x))
        while q:
            y, x = q.popleft()
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < h and 0 <= xx < w and core[yy, xx] and not seen[yy, xx]: seen[yy, xx] = True; q.append((yy, xx))
        reach = np.asarray(Image.fromarray((seen * 255).astype(np.uint8)).resize((2048, 2048), Image.NEAREST)) > 127
        bg = dilate(reach, 17) & bg
        prot = dilate(~bg, 9)                                              # 非底色（路、墙、台阶）外扩 2，再留 2 像素缝
        prot |= dilate(path_cells(n), 25)                                  # 原碰撞走廊外扩 12 兜底
    else:
        prot = dilate(path_cells(n), 25) | (lum < 10)                      # 封边后的走廊外扩 12；地图外的黑边不动
        pts, _ = DM.event_points(n)
        yy, xx = np.mgrid[0:2048, 0:2048]
        for x, y in pts:                                                  # 事件点周围 24
            y0, y1, x0, x1 = max(y - 24, 0), min(y + 25, 2048), max(x - 24, 0), min(x + 25, 2048)
            prot[y0:y1, x0:x1] |= (xx[y0:y1, x0:x1] - x) ** 2 + (yy[y0:y1, x0:x1] - y) ** 2 <= 576
        # 前景层：路格南边 96、左右 32 以内的前景像素（人物会被它盖住）
        fg = np.asarray(world('foreground', n))[..., 3] > 0
        wh = dilate(path_cells(n), 65)
        c = np.vstack([np.zeros((1, 2048), np.int32), np.cumsum(wh[::-1], 0, dtype=np.int32)])[::-1]   # c[y] = wh[y:] 的和
        zone = (c[:2048] - c[np.minimum(np.arange(2048) + 97, 2048)]) > 0
        prot |= fg & zone
    # 去掉零碎自由区（小于约 24x24 的孔）
    free = erode(~prot, 25); free = dilate(free, 25) & ~prot
    prot = ~free
    INV.mkdir(parents=True, exist_ok=True)
    Image.fromarray((prot * 255).astype(np.uint8)).save(cache, optimize=True)
    return prot


WALL_STYLE = ROOT / 'pal-25d/data/maze-wall-style.json'


def blockers_and_seeds(n):
    """原版事件对象：状态 >= 2 是阻挡物（隐形墙），其余作连通搜索的起点。"""
    import struct, extract as X
    b = (X.SRC / 'sss.mkf').read_bytes(); ev = X.chunk(b, 0); sc = X.chunk(b, 1)
    scenes = [struct.unpack_from('<4H', sc, i * 8) for i in range(len(sc) // 8)]
    blk, seeds = [], []
    for i, (mp, _, _, first) in enumerate(scenes):
        if mp != n: continue
        last = scenes[i + 1][3] if i + 1 < len(scenes) else len(ev) // 32
        for j in range(first, last):
            x, y = struct.unpack_from('<HH', ev, j * 32 + 2); stt = struct.unpack_from('<h', ev, j * 32 + 12)[0]
            if 0 < x < 2048 and 0 < y < 2048: (blk if stt >= 2 else seeds).append((x, y))
    return blk, seeds


def walk_surface(n):
    """可走路面（逻辑像素）：原碰撞可走、不被阻挡事件挡住、画面不黑的格子里，地面图块平滑（纹理标准差 < 20）的那些。
    原版碰撞把墙面格子也标成可走，所以要用图块纹理把“顶面（路）”和“侧面（砖墙）”分开。宁大勿小。"""
    import extract as X
    T = X.yj2(X.chunk((X.SRC / 'map.mkf').read_bytes(), n))
    coll = np.array(json.loads((REF / f'map-{n}-collision.json').read_text()), np.uint8)
    L = np.asarray(world('composite', n).convert('L')).astype(np.float32)
    blk, _ = blockers_and_seeds(n); BX = np.array(blk, np.float32).reshape(-1, 2)
    cells, tex = [], {}
    for Y in range(1, 127):
        for h in range(2):
            for Xc in range(1, 63):
                cx, cy = Xc * 32 + h * 16, Y * 16 + h * 8
                if not (8 <= cy < 2040 and 16 <= cx < 2032) or coll[Y * 2 + h, Xc]: continue
                if len(BX) and (np.abs(BX[:, 0] - cx) + np.abs(BX[:, 1] - cy) * 2 < 16).any(): continue
                patch = L[cy - 4:cy + 4, cx - 8:cx + 8]
                if patch.mean() < 10: continue
                d = X.u32(T, ((Y * 64 + Xc) * 2 + h) * 4) & 0xffff; tid = (d & 255) | ((d >> 4) & 256)
                cells.append((cx, cy, tid, float(patch.std()))); tex.setdefault(tid, []).append(float(patch.std()))
    rough = {t for t, v in tex.items() if t and np.mean(v) >= 20}
    m = np.zeros((2048, 2048), bool)
    dy, dx = np.mgrid[-8:9, -16:17]; dia = np.abs(dx) / 16 + np.abs(dy) / 8 <= 1.0   # 按格子的菱形标，不用整块矩形（矩形四角会盖到墙面，2026-12-07 改）
    for cx, cy, tid, sd in cells:
        if tid in rough or (tid == 0 and sd >= 20): continue
        m[cy - 8:cy + 9, cx - 16:cx + 17] |= dia
    return m


def protect_walls(n):
    p = _protect_walls(n)
    return p | behind_wall(n) if fam_of(n) == 'A' else p


def _protect_walls(n):
    """墙面重画模式的保护区：可走路面外扩 5、事件点周围 24、路格南边会盖住人物的前景像素；其余（墙、深渊）可生图。"""
    cache = INV / f'map{n}-protect-walls.png'
    if cache.exists(): return np.asarray(Image.open(cache)) > 127
    L = np.asarray(world('composite', n).convert('RGB')).astype(np.float32).mean(2)
    walk = walk_surface(n)
    prot = dilate(walk, 9) & dilate(L >= 10, 3)
    pts, _ = DM.event_points(n); yy, xx = np.mgrid[0:2048, 0:2048]
    for x, y in pts:
        y0, y1, x0, x1 = max(y - 24, 0), min(y + 25, 2048), max(x - 24, 0), min(x + 25, 2048)
        prot[y0:y1, x0:x1] |= (xx[y0:y1, x0:x1] - x) ** 2 + (yy[y0:y1, x0:x1] - y) ** 2 <= 576
    fg = np.asarray(world('foreground', n))[..., 3] > 0
    wh = dilate(walk, 65)
    c = np.vstack([np.zeros((1, 2048), np.int32), np.cumsum(wh[::-1], 0, dtype=np.int32)])[::-1]
    zone = (c[:2048] - c[np.minimum(np.arange(2048) + 97, 2048)]) > 0
    f = fg & zone & dilate(walk, 33)
    prot |= dilate(erode(f, 7), 7)                                         # 只锁贴着路、成片会盖住人物的前景（去掉墙面上的零碎小点）
    prot = erode(dilate(prot, 9), 9)                                       # 闭运算：边界去锯齿、补小缝，只会多锁不会少锁
    prot = ~dilate(erode(~prot, 17), 17)                                     # 可画区里窄于 17 像素的零碎小块也锁上，免得留接缝
    INV.mkdir(parents=True, exist_ok=True)
    Image.fromarray((prot * 255).astype(np.uint8)).save(cache, optimize=True)
    return prot


def behind_wall(n):
    """墙后的黑（2026-12-07 用户：“墙上面画黑色深渊有点不对”）：一列里从这个黑像素往下看，最先碰到的不黑东西是墙面
    （不是可走路面）→ 这块黑是墙顶后面的远处，保持原样不点缀。往下最先碰到路面的黑（路下面/路之间的深渊）照常点缀。"""
    cache = INV / f'map{n}-behind-wall.png'
    if cache.exists(): return np.asarray(Image.open(cache)) > 127
    lum = np.asarray(world('composite', n).convert('RGB')).astype(np.float32).mean(2)
    nb = erode(dilate(lum >= 10, 9), 9); walk = dilate(walk_surface(n), 25)        # 先补砖缝里的黑点，墙面才连成一整片
    run = np.zeros((2048, 2048), np.int32); up = np.zeros(2048, np.int32); dn = np.zeros(2048, np.int32)
    for y in range(2048): up = np.where(nb[y], up + 1, 0); run[y] = up
    for y in range(2047, -1, -1): dn = np.where(nb[y], dn + 1, 0); run[y] += dn
    tall = nb & (run >= 90) & ~walk                                               # 只认高墙面（竖直连续不黑 >= 90 像素）；路边的崖壁、墙上的碎块不算
    out = np.zeros((2048, 2048), bool); cur = np.zeros(2048, np.int8)          # 0 下面没东西，1 路/矮东西，2 高墙
    for y in range(2047, -1, -1):
        r = nb[y]; cur = np.where(r, np.where(tall[y], 2, 1), cur).astype(np.int8)
        out[y] = ~r & (cur == 2)
    def hd(m, k):                                                                # 横向膨胀 k（奇数）
        c = np.pad(np.cumsum(m, 1, dtype=np.int32), ((0, 0), (k // 2 + 1, k // 2)), mode='edge'); c[:, :k // 2 + 1] = 0
        return (c[:, k:] - c[:, :-k]) > 0
    out = ~hd(~hd(out, 161), 161)                                                 # 横向闭运算：两块墙后黑之间窄于 161 像素的竖条点缀也补黑（逐列扫描会漏）
    soft = np.asarray(Image.fromarray((out * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(18)))   # 柔化：不留方块边，过渡约 40 像素
    soft = (soft * ~(lum >= 10)).astype(np.uint8)
    INV.mkdir(parents=True, exist_ok=True)
    Image.fromarray(soft).save(cache, optimize=True)
    return soft > 127


def behind_soft(n):
    behind_wall(n); return np.asarray(Image.open(INV / f'map{n}-behind-wall.png')).astype(np.float32) / 255


def wall_style(n):
    try: return json.loads(WALL_STYLE.read_text(encoding='utf-8')).get(str(n), {}).get('prompt')
    except FileNotFoundError: return None


def tile_of(n, tid):
    rec = sr_rec(n)
    t = next(t for t in rec['tiles'] if t['id'] == tid)
    x0, y0 = rec['crop'][:2]
    box = (round((t['x'] - x0) * D), round((t['y'] - y0) * D), round((t['x'] - x0 + t['width']) * D), round((t['y'] - y0 + t['height']) * D))
    return rec, t, box


def free_frac(n, t, prot):
    return float((~prot[t['y']:t['y'] + t['height'], t['x']:t['x'] + t['width']]).mean())


def hd_mosaic(n, st):
    """整图 HD：已点缀的块用点缀版，其余用超分块。"""
    rec = sr_rec(n); x0, y0, x1, y1 = rec['crop']
    W, H = round((x1 - x0) * D), round((y1 - y0) * D)
    m = np.zeros((H, W, 3), np.uint8)
    for t in rec['tiles']:
        s = st['tiles'].get(t['id'], {})
        p = U.HD / (s['image'] if s.get('status') == 'done' and s.get('image') else t['image'])
        px, py = round((t['x'] - x0) * D), round((t['y'] - y0) * D)
        a = np.asarray(Image.open(p).convert('RGB')); m[py:py + a.shape[0], px:px + a.shape[1]] = a[:H - py, :W - px]
    return m


def hd_mask(prot, t, size):
    """逻辑保护区 → 本块 HD 尺寸的自由区 alpha（0..1）。保护区严格为 0，羽化只往自由区内收；
    外扩 8 逻辑像素一起算再裁回，块边上不会羽化（否则块与块之间出接缝）。"""
    M = 8; x, y, w, h = t['x'], t['y'], t['width'], t['height']
    fx0, fy0 = max(x - M, 0), max(y - M, 0); fx1, fy1 = min(x + w + M, 2048), min(y + h + M, 2048)
    free = (~prot[fy0:fy1, fx0:fx1]).astype(np.uint8) * 255
    W, H = round((fx1 - fx0) * D), round((fy1 - fy0) * D)
    up = np.asarray(Image.fromarray(free).resize((W, H), Image.BILINEAR))
    strict = up >= 255
    a = np.asarray(Image.fromarray((strict * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255
    a = a * strict
    ox, oy = round((x - fx0) * D), round((y - fy0) * D)
    return a[oy:oy + size[1], ox:ox + size[0]]


# ---------- 命令 ----------
def all_pending(fams=None, maps=None):
    out = []
    for f in ORDER:
        if fams and f not in fams: continue
        for n in FAM[f]['maps']:
            if maps and n not in maps: continue
            if not (SR_LOG / f'map{n}.json').exists(): continue
            st = load_state(n); prot = None; changed = False
            for t in sr_rec(n)['tiles']:
                s = st['tiles'].setdefault(t['id'], {})
                if 'free' not in s:
                    prot = protect_mask(n) if prot is None else prot
                    s['free'] = round(free_frac(n, t, prot), 4); changed = True
                    if s['free'] < MIN_FREE: s['status'] = 'skip'; s['notes'] = f'自由区 {s["free"]:.0%} < {MIN_FREE:.0%}，沿用超分块'
                if s.get('status') not in DONE: out.append((f, n, t['id'], s))
            if changed: save_state(st)
    return out


def cmd_next(a):
    fams = set(a.family.split(',')) if a.family else None
    maps = {int(v) for v in a.maps.split(',')} if a.maps else None
    pend = all_pending(fams, maps)
    pend.sort(key=lambda r: (r[3].get('status') != 'rework', ORDER.index(r[0])))
    print(f'可做 {len(pend)} 块（rework 优先，然后按 A→D→C→B）：')
    for f, n, tid, s in pend[:a.n]:
        print(f'  {tid:<22} {f}族 map{n}  自由区{s["free"]:.0%}  {s.get("status", "todo")}')


def cmd_prep(a):
    n = int(re.search(r'map(\d+)', a.tile).group(1))
    st = load_state(n); rec, t, box = tile_of(n, a.tile)
    s = st['tiles'].get(a.tile, {})
    if s.get('status') == 'skip' and not a.walls: raise SystemExit(f'{a.tile} 已标 skip（{s.get("notes", "")}），不用做')
    prot = protect_walls(n) if a.walls else protect_mask(n); fam = fam_of(n)
    mos = hd_mosaic(n, st)
    H, W = mos.shape[:2]
    cx0, cy0, cx1, cy1 = box[0] - PAD, box[1] - PAD, box[2] + PAD, box[3] + PAD
    canvas = np.zeros((cy1 - cy0, cx1 - cx0, 3), np.uint8)
    sx0, sy0, sx1, sy1 = max(cx0, 0), max(cy0, 0), min(cx1, W), min(cy1, H)
    canvas[sy0 - cy0:sy1 - cy0, sx0 - cx0:sx1 - cx0] = mos[sy0:sy1, sx0:sx1]
    d = SCR / a.tile; d.mkdir(parents=True, exist_ok=True)
    Image.fromarray(canvas).save(d / 'canvas.png')
    cw, ch = canvas.shape[1], canvas.shape[0]
    lines = [
        f'Use case: image edit / inpaint-style embellishment. PAL98 HD remake, maze map {n}, tile {a.tile}.',
        'Input 1 = the current HD map tile (centre) with 128 px of its neighbours around it. Reproduce the SAME image with the SAME framing, scale and camera.',
        f'HARD RULE: every walkway, floor, stair, bridge,{"" if a.walls else " wall, cliff edge"} and door must stay exactly where and how it is; do not move, widen, narrow, '
        'recolour or cover them, and do not add anything that looks walkable (no new platforms, ledges, bridges or steps). The game copies those pixels back from Input 1 anyway.',
        THEME[fam],
        *(['WALLS: in this pass the rock walls, wall faces and cliff sides MAY be repainted (only the walkway tops are copied back). Repaint every wall where it already is, '
           'with the same height, footprint and silhouette direction, but with smooth natural edges (no stair-step jaggies) and this material: '
           + (wall_style(n) or 'weathered natural rock matching this location') + '. Walls must stay solid walls, never become walkable-looking floor, and never fade into the abyss.'] if a.walls else []),
        'Match the existing hand-painted 2.5D painterly style, fixed oblique orthographic camera, soft light from the upper-left; continue the neighbours along '
        'the borders seamlessly. No people, animals, text, grid, UI or hard cast shadows.',
        f'Output {cw}x{ch} pixels (or the closest supported size with the same aspect; finish rescales).',
    ]
    (d / 'prompt.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    ver = max([int(m.group(1)) for p in OUT.glob(f'{a.tile.replace("-sr-", "-dc-")}-v*.png') if (m := re.search(r'-v(\d+)\.png$', p.name))], default=0) + 1
    meta = dict(tile=a.tile, map=n, family=fam, walls=bool(a.walls), box=box, canvas=[cx0, cy0, cx1, cy1], size=[cw, ch], free=round(free_frac(n, t, prot), 4), version=ver)
    (d / 'meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{a.tile}  {fam}族 map{n}  自由区 {meta["free"]:.0%}  将存为 v{ver}')
    print(f'参考图：{rel(d / "canvas.png")}  （{cw}x{ch}）')
    print(f'提示词：{rel(d / "prompt.txt")}（已写好，直接生图，然后立即 finish）')


def color_match(gen, base, keep):
    """用保护区做参照，把生成图整体偏色拉回底图（每通道均值/标准差）。"""
    if keep.sum() < 500: return gen
    g = gen.astype(np.float32); b = base.astype(np.float32)
    for c in range(3):
        gs, bs = g[..., c][keep], b[..., c][keep]
        k = np.clip(bs.std() / max(gs.std(), 1e-3), 0.7, 1.4)
        g[..., c] = (g[..., c] - gs.mean()) * k + bs.mean()
    return np.clip(g, 0, 255)


def register(n, tid, sr_t, new_img=None, new_sha=None, size=None):
    """new_img=None 表示退回超分块。"""
    with U.Lock('manifest.lock'):
        man = U.rd(U.MANIFEST)
        did = tid.replace('-sr-', '-dc-')
        man['segments'] = [s for s in man['segments'] if s['id'] != did]
        for s in man['segments']:
            if s['id'] == tid: s['active'] = new_img is None; s.pop('retiredBy', None) if new_img is None else s.update(retiredBy='maze_decor（迷宫点缀生图）')
        if new_img:
            src = next(s for s in man['segments'] if s['id'] == tid)
            seg = {k: src[k] for k in ('map', 'x', 'y', 'width', 'height', 'pixelsPerLogicalPixel', 'sourceMapChunkSHA256', 'mazeFamily') if k in src}
            seg.update(id=did, image=new_img, active=True, feather=0, generatedSize=size, sha256=new_sha, superRes=True, decor=True, basedOn=tid,
                       tool='maze_decor：超分底图 + Codex 生图点缀，保护区逐像素用底图', review='autochecked')
            man['segments'].append(seg)
        U.wr(U.MANIFEST, man)


def cmd_finish(a):
    n = int(re.search(r'map(\d+)', a.tile).group(1))
    d = SCR / a.tile; meta = json.loads((d / 'meta.json').read_text(encoding='utf-8'))
    st = load_state(n); rec, t, box = tile_of(n, a.tile)
    prot = protect_walls(n) if meta.get('walls') else protect_mask(n)
    base = np.asarray(Image.open(U.HD / t['image']).convert('RGB'))
    h, w = base.shape[:2]
    gen = Image.open(a.gen).convert('RGB').resize(tuple(meta['size']), Image.LANCZOS)
    gen = np.asarray(gen)[PAD:PAD + h, PAD:PAD + w]
    alpha = hd_mask(prot, t, (w, h))
    keep = alpha == 0
    g = color_match(gen, base, keep)
    if meta['family'] == 'A':                                            # 深渊必须比路暗
        L = g.mean(2, keepdims=True); road = base[keep & (base.mean(2) > 24)]; cap = 0.55 * road.mean() if len(road) > 500 else 60
        k = np.minimum(1, cap / np.maximum(L, 1))
        if meta.get('walls'):                                            # 墙面模式：只压暗原本是深渊（原图黑）的地方，墙面不套深渊上限（2026-12-07 修：两条约束冲突）
            ab = np.asarray(Image.fromarray(((base.mean(2) < 24) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32)[..., None] / 255
            k = 1 - ab * (1 - k)
        g = g * k
    out = base.astype(np.float32) * (1 - alpha[..., None]) + g * alpha[..., None]
    out = np.where(keep[..., None], base, np.clip(np.round(out), 0, 255)).astype(np.uint8)
    diff = int(np.abs(out.astype(np.int16) - base)[keep].max()) if keep.any() else 0
    if diff != 0: raise SystemExit(f'保护区有改动（最大差 {diff}），拒收')
    if meta.get('walls'):                                                # 墙面不能被画没：原本是墙（不黑）的自由区，平均亮度不低于原来一半，且至少 55% 仍是亮的
        wz = (alpha > 0.5) & (base.mean(2) >= 24)                        # （2026-12-07 由 0.6 倍放宽：隐龙窟原砖纹偏亮，自然岩壁合格稿也只有 0.62 倍）
        if wz.sum() > 2000:
            m, lit = out[wz].mean(), (out[wz].mean(1) > 24).mean()
            if m < 0.5 * base[wz].mean() or lit < 0.55: raise SystemExit(f'墙面被画暗/画没（亮度 {m:.0f}，原 {base[wz].mean():.0f}；仍亮的墙 {lit:.0%}），拒收，重画')
    changed = float((np.abs(out.astype(np.int16) - base).sum(2) > 12).mean())
    ver = meta['version']; did = a.tile.replace('-sr-', '-dc-')
    if a.dry_run:
        Image.fromarray(out).save(d / 'dry-out.png'); review(d, base, out, alpha)
        print(f'试跑：保护区最大差 0，点缀改动 {changed:.0%}，结果 {rel(d / "dry-out.png")}，审图 {rel(d / "review.jpg")}（未登记）'); return
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f'{did}-v{ver}.png'
    Image.fromarray(out).save(p, optimize=True)
    raw = INV / 'raw'; raw.mkdir(parents=True, exist_ok=True)
    rawp = raw / f'{did}-v{ver}{Path(a.gen).suffix}'; rawp.write_bytes(Path(a.gen).read_bytes())
    register(n, a.tile, t, f'scenes/maze-decor/{p.name}', sha(p), [w, h])
    st = load_state(n); s = st['tiles'].setdefault(a.tile, {})
    s.update(status='done', version=ver, image=f'scenes/maze-decor/{p.name}', sha256=sha(p), raw=rel(rawp), rawSHA256=sha(rawp),
             prompt=(d / 'prompt.txt').read_text(encoding='utf-8'), changed=round(changed, 4), finishedAt=time.strftime('%Y-%m-%d %H:%M'))
    if a.note: s['notes'] = a.note
    save_state(st)
    review(d, base, out, alpha)
    print(f'{a.tile} → {rel(p)}  已启用（超分块留档）  保护区最大差 0  点缀改动 {changed:.0%}')
    print(f'审图图：{rel(d / "review.jpg")}（左超分底图，右点缀版，红线=自由区边界）。看一眼：深渊/空地里画出像能走的东西、路边被糊、接缝明显 → mark rework')


def review(d, base, out, alpha):
    """审图图：左底图、右点缀版，自由区描边。"""
    h, w = base.shape[:2]
    edge = np.asarray(Image.fromarray(((alpha > 0) * 255).astype(np.uint8)).filter(ImageFilter.FIND_EDGES)) > 0
    rv = out.copy(); rv[edge] = (255, 64, 64)
    sheet = Image.new('RGB', (w * 2 + 16, h), (40, 40, 40)); sheet.paste(Image.fromarray(base), (0, 0)); sheet.paste(Image.fromarray(rv), (w + 16, 0))
    sheet.thumbnail((1800, 1000)); sheet.save(d / 'review.jpg', quality=88)


def cmd_mark(a):
    n = int(re.search(r'map(\d+)', a.tile).group(1))
    st = load_state(n); s = st['tiles'].setdefault(a.tile, {})
    if a.status == 'rework': _, t, _ = tile_of(n, a.tile); register(n, a.tile, t)
    s['status'] = a.status; s['notes'] = (s.get('notes', '') + '｜' if s.get('notes') else '') + f'{time.strftime("%m-%d %H:%M")} {a.status}：{a.reason}'
    s['attempts'] = s.get('attempts', 0) + (a.status == 'rework')
    if a.status == 'rework' and s['attempts'] >= 3: s['status'] = 'skip'; s['notes'] += '｜三稿未过，沿用超分块'
    save_state(st); print(f'{a.tile} → {s["status"]}')


def cmd_status(a):
    tot = {}
    for f in ORDER:
        for n in FAM[f]['maps']:
            p = INV / f'map{n}.json'
            if not p.exists(): continue
            for s in json.loads(p.read_text(encoding='utf-8'))['tiles'].values():
                k = (f, s.get('status', 'todo')); tot[k] = tot.get(k, 0) + 1
    for f in ORDER: print(f, {k[1]: v for k, v in tot.items() if k[0] == f})


def cmd_mask(a):
    n = int(a.map); prot = protect_walls(n) if a.walls else protect_mask(n)
    comp = np.asarray(world('composite', n).convert('RGB')).astype(np.float32)
    v = comp.copy(); v[prot] = v[prot] * 0.5 + np.array([200, 40, 40]) * 0.5; v[~prot] = v[~prot] * 0.5 + np.array([40, 200, 80]) * 0.5
    im = Image.fromarray(v.astype(np.uint8)); im.thumbnail((1000, 1000))
    p = INV / f'map{n}-protect{"-walls" if a.walls else ""}-preview.jpg'; im.save(p, quality=85)
    print(f'map{n} 保护区 {prot.mean():.0%}（红=保持原样，绿=可点缀）→ {rel(p)}')


def cmd_unbehind(a):
    """已启用的点缀块：把“墙后的黑”（behind_wall）退回超分底图（原版黑），另存新文件，旧版留档（2026-12-07）。"""
    n = int(a.map); st = load_state(n); bs = behind_soft(n)
    for tid, s in sorted(st['tiles'].items()):
        if s.get('status') != 'done' or not s.get('image') or s.get('behindFixed'): continue
        _, t, _ = tile_of(n, tid)
        base = np.asarray(Image.open(U.HD / t['image']).convert('RGB')); dec = np.asarray(Image.open(U.HD / s['image']).convert('RGB'))
        h, w = base.shape[:2]; x, y = t['x'], t['y']
        al = np.asarray(Image.fromarray((bs[y:y + t['height'], x:x + t['width']] * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)).astype(np.float32)[..., None] / 255
        if al.max() == 0: s['behindFixed'] = 'none'; continue
        out = np.clip(np.round(dec * (1 - al) + base * al), 0, 255).astype(np.uint8)
        p = OUT / Path(s['image']).name.replace('.png', '-bw.png'); Image.fromarray(out).save(p, optimize=True)
        register(n, tid, t, f'scenes/maze-decor/{p.name}', sha(p), [w, h])
        s.update(previousImage=s['image'], image=f'scenes/maze-decor/{p.name}', sha256=sha(p), behindFixed=time.strftime('%Y-%m-%d %H:%M'))
        s['notes'] = (s.get('notes', '') + '｜' if s.get('notes') else '') + '12-07 墙后的黑退回原版（用户：墙上面画深渊不对）'
        print(tid, f'退回 {float((al > 0.5).mean()):.0%}', rel(p))
    save_state(st)


def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('next'); p.add_argument('--n', type=int, default=8); p.add_argument('--family', default=''); p.add_argument('--maps', default='')
    p = sp.add_parser('prep'); p.add_argument('tile'); p.add_argument('--walls', action='store_true')
    p = sp.add_parser('finish'); p.add_argument('tile'); p.add_argument('gen'); p.add_argument('--note', default=''); p.add_argument('--dry-run', action='store_true'); p.add_argument('--walls', action='store_true', help='（记录在 prep 的 meta 里，这里可省）')
    p = sp.add_parser('mark'); p.add_argument('tile'); p.add_argument('status', choices=['rework', 'skip', 'done']); p.add_argument('reason')
    sp.add_parser('status')
    p = sp.add_parser('mask'); p.add_argument('map'); p.add_argument('--walls', action='store_true')
    p = sp.add_parser('unbehind'); p.add_argument('map')
    a = ap.parse_args()
    dict(next=cmd_next, prep=cmd_prep, finish=cmd_finish, mark=cmd_mark, status=cmd_status, mask=cmd_mask, unbehind=cmd_unbehind)[a.cmd](a)


if __name__ == '__main__':
    main()
