"""植被点缀允许图：只读原碰撞 + bake_depth 的深度 + 原版合成图，算出每个位置“允许画多高的植物”。

“人去不到”按可达性判断：从入口点出发，按原版斜向四方向步进（±16,±8）在原碰撞上做连通搜索，
走不到的格子（例如被栅栏围住的田地、镇外草地）即使碰撞上是“可走”，也算人去不到。
起点自动取自原版 SSS.MKF：所有使用这张地图的场景里的全部事件点（门口、出口、NPC、楼梯、宝箱等），
这样同一张地图里互相走不通的各个房间都能覆盖到；另可用 --start x,y 追加。隐藏在封闭区里的事件会让该区被当成
“走得到”，结果只会更保守（少加植物），不会多加。

为什么要限高：后加的植物在原地图里属于“地面”，渲染层不会让它们挡住人物。若在可行走区北侧画高植物，
人物走到它后面会被画在植物前面（穿模）。因此植物高度 ≤ 它到北边最近可行走像素的距离 - 4。

植被分三层（2026-12-03 v2，用户反馈“人过不去的地方要多种花草”，旧版只算第 3 层，导致可走的大片草地和树林全被判为禁止）：
  1. 地面平铺点缀（ground）：走得到的**天然草地/土地**上，可画贴地的小花、三叶草、草丛色块、落花、小石子等，高度 ≤ 3 逻辑像素，
     属于地面纹理，不会挡人。排除：道路（偏黄褐的路面）、事件点（门口、出口、NPC、宝箱）周围 24px、物件、墙、水、黑区。
  2. 树冠丰富（canopy）：原版已有的树林/树冠（物件且偏绿，或暗绿的树林地面纹理）范围内，可换成多品种、多层次的树冠（深浅不同的绿、少量开花树），
     **轮廓、边界和高度不变**，不新增树干，也不越出原轮廓。
  3. 高植被（tall）：人去不到的地方，可画灌木/树丛，高度按“到北边最近可走处距离-4”限制（原规则）。
输出（世界坐标 2048x2048）：
  data/deco/map{N}-deco.png          L 通道 = 第 3 层允许高度（逻辑像素，0 = 禁止，上限 96），与旧版兼容
  data/deco/map{N}-deco-zones.png    RGB：R = 第 3 层允许高度，G = 255 表示第 1 层可铺地面点缀，B = 255 表示第 2 层可丰富树冠
  data/deco/map{N}-deco-preview.png  叠加在原版上的可视化：绿=可种高植被，黄=可铺贴地花草，青=可丰富树冠，红=禁止（路、门口、建筑、水）
  预览图只给人和 AI 自审看，**不要当作参考图喂给生图模型**（模型会把颜色画进去）；生图时用文字描述各区域。
用法：py -3.11 pal-25d/tools/deco_mask.py --map 1   （需先跑 bake_depth.py 生成 map{N}-depth.png）
"""
from pathlib import Path
import json, argparse, hashlib, struct, sys
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'pal-25d/data'
REF = ROOT / 'resources/pal98-reference'
W = H = 2048
MAXH, LOWH, REACH = 96, 12, 104
MIN_AREA = 900   # 可画区域的连通块小于此面积（约 30x30 逻辑像素）视为墙角、檐下等零碎误判，作废
sys.path.insert(0, str(ROOT / 'tools/hd-reference'))


def event_points(index):
    """原版 SSS.MKF：chunk1 场景表(地图号, 进入脚本, 传送脚本, 事件起始索引)，chunk0 事件对象(32 字节，x/y 在偏移 2/4)。"""
    import extract as X
    b = (X.SRC / 'sss.mkf').read_bytes(); ev = X.chunk(b, 0); sc = X.chunk(b, 1)
    scenes = [struct.unpack_from('<4H', sc, i * 8) for i in range(len(sc) // 8)]
    pts, used = [], []
    for i, (mp, _, _, first) in enumerate(scenes):
        if mp != index: continue
        last = scenes[i + 1][3] if i + 1 < len(scenes) else len(ev) // 32
        used.append(i)
        for j in range(first, last):
            x, y = struct.unpack_from('<HH', ev, j * 32 + 2)
            if 0 < x < W and 0 < y < H: pts.append((x, y))
    return pts, used


KNOWN_STARTS = {1: [(1216, 928)], 10: [(1200, 1640), (1152, 1360)], 12: [(1280, 320)]}  # 原型实测过的出生点，作为补充


def walk_mask(index, starts=None):
    coll = np.array(json.loads((REF / f'map-{index}-collision.json').read_text()), np.uint8)
    px = np.arange(W)[None, :].repeat(H, 0).astype(np.float64); py = np.arange(H)[:, None].repeat(W, 1).astype(np.float64)
    best = None
    for hh in range(2):  # 与 bake_depth 相同：每像素取最近的菱形格中心
        cx = np.round((px - hh * 16) / 32); cy = np.round((py - hh * 8) / 16)
        dist = np.abs(px - (cx * 32 + hh * 16)) / 16 + np.abs(py - (cy * 16 + hh * 8)) / 8
        cand = (dist, cx, cy, hh)
        best = cand if best is None else tuple(np.where(cand[0] < best[0], c, b) for c, b in zip(cand, best))
    _, cx, cy, hh = best
    cx = cx.clip(0, 63).astype(int); cy = cy.clip(0, 127).astype(int); hh = hh.astype(int)
    cellid = (cy * 2 + hh) * 64 + cx

    def cell_of(x, y):  # 与引擎/原型相同的格子换算
        X, Y, h = x // 32, y // 16, 0; xr, yr = x % 32, y % 16
        if xr + yr * 2 >= 16:
            if xr + yr * 2 >= 48: X += 1; Y += 1
            elif 32 - xr + yr * 2 < 16: X += 1
            elif 32 - xr + yr * 2 < 48: h = 1
            else: Y += 1
        return X, Y, h
    def ok(x, y):
        X, Y, h = cell_of(x, y); return 0 <= X < 64 and 0 <= Y < 128 and coll[Y * 2 + h, X] == 0
    from collections import deque
    def bfs(seed):
        seen = {seed}; q = deque([seed])
        while q:
            x, y = q.popleft()
            for dx, dy in ((-16, 8), (-16, -8), (16, -8), (16, 8)):
                p = (x + dx, y + dy)
                if 0 <= p[0] < W and 0 <= p[1] < H and p not in seen and ok(*p): seen.add(p); q.append(p)
        return seen
    evpts, scenes_used = event_points(index)
    seeds = list(starts or []) + KNOWN_STARTS.get(index, []) + evpts
    snap = []
    for x, y in seeds:   # 对齐到原版步进格点（x 为 16 的倍数、y 为 8 的倍数且奇偶相符），取周围可走的点
        bx, by = round(x / 16) * 16, round(y / 8) * 8
        for dx, dy in ((0, 0), (0, 8), (0, -8), (16, 0), (-16, 0), (16, 8), (-16, 8), (16, -8), (-16, -8)):
            px_, py_ = bx + dx, by + dy
            if (px_ // 16 + py_ // 8) % 2 == 0 and 0 <= px_ < W and 0 <= py_ < H and ok(px_, py_): snap.append((px_, py_)); break
    confirmed = {'scenes': scenes_used, 'eventSeeds': len(evpts), 'usableSeeds': len(snap)}
    if snap:
        pos = set()
        for sd in snap:
            if sd not in pos: pos |= bfs(sd)
    else:  # 没有任何起点：取最大连通区
        pos, done = set(), set()
        for y in range(0, H, 8):
            for x in range(0, W, 16):
                if (x // 16 + y // 8) % 2 or (x, y) in done or not ok(x, y): continue
                comp = bfs((x, y)); done |= comp
                if len(comp) > len(pos): pos = comp
    reach_cells = np.zeros(128 * 2 * 64, bool)
    for x, y in pos:
        X, Y, h = cell_of(x, y); reach_cells[(Y * 2 + h) * 64 + X] = True
    return reach_cells[cellid], confirmed, len(pos), coll.reshape(-1)[cellid] == 1


def build(index, starts=None, place='auto'):
    walk, confirmed, npos, blocked = walk_mask(index, starts)
    d = np.array(Image.open(DATA / f'map{index}-depth.png')).astype(np.int32)
    obj = d[..., 2] > 0
    base = d[..., 0] * 256 + d[..., 1]
    # 正面墙/檐下：像素位于上方某物体的落地线以上（同一列向下扫描，携带最近物体的落地线），视觉上属于该物体，不加植物
    under = np.zeros((H, W), bool); carry = np.full(W, -1, np.int64)
    for y in range(H):
        carry = np.where(obj[y], base[y], carry)
        under[y] = (~obj[y]) & (carry > y + 1)
        carry = np.where(carry <= y, -1, carry)
    # 侧墙等：位于原碰撞阻挡格内、且同列上方 64px 内有物体像素 → 视为墙体（被围起来的院子在碰撞上是可走格，不受影响）
    lastobj = np.full(W, -10 ** 6, np.int64); wall = np.zeros((H, W), bool)
    for y in range(H):
        lastobj = np.where(obj[y], y, lastobj); wall[y] = blocked[y] & (~obj[y]) & (y - lastobj <= 64)
    under |= wall
    comp = Image.open(REF / f'map-{index}-composite-full.png').convert('RGB')
    rgb = np.array(comp.crop((16, 32, 16 + W, 32 + H))).astype(np.int32)   # 世界坐标 = 全图 - (16,32)
    black = rgb.sum(axis=2) < 12
    water = (rgb[..., 2] > rgb[..., 0] + 25) & (rgb[..., 2] > rgb[..., 1] + 5)
    # 室内地图不加花草（室内点缀应是盆栽/摆件，另按物件规格处理）。自动判断：原版画面纯黑超过 30% 视为室内
    indoor = place == 'indoor' or (place == 'auto' and float(black.mean()) > 0.30)

    # 到北边（同一列上方）最近可行走像素的距离
    dist = np.full((H, W), 10 ** 6, np.int64); last = np.full(W, -10 ** 6, np.int64)
    for y in range(H):
        last = np.where(walk[y], y, last); dist[y] = y - last
    allowed = np.minimum(MAXH, np.where(dist > REACH, MAXH, dist - 4)).clip(0, MAXH)
    # 横向 ±6px 取最小（植物有宽度），但贴着路的阻挡地面至少允许 6px 高的花草
    m = allowed.copy()
    for s in range(1, 7):
        m = np.minimum(m, np.minimum(np.roll(allowed, s, 1), np.roll(allowed, -s, 1)))
    allowed = np.maximum(m, 6)
    allowed[walk | obj | under | black | water] = 0
    if indoor: allowed[:] = 0
    # 第 1 层：可走的天然草地/土地（偏绿，非偏黄褐的路面），离事件点 24px 以外
    # 原版草地/树林是暗色抖点画法，逐像素判断不可靠：按 15x15 区域平均色判断
    from PIL import ImageFilter
    avg = np.array(Image.fromarray(rgb.astype(np.uint8)).filter(ImageFilter.BoxBlur(7))).astype(np.int32)
    r_, g_, b_ = avg[..., 0], avg[..., 1], avg[..., 2]
    natural = (g_ >= r_ - 2) & (g_ > b_ + 10) & (avg.sum(axis=2) > 40)
    darkleaf = natural & (avg.sum(axis=2) < 150)   # 暗绿 = 树林/树冠纹理（原版镇外大片树林是可走的地面纹理）
    near_ev = np.zeros((H, W), bool)
    for ex, ey in event_points(index)[0]:
        near_ev[max(0, ey - 24):ey + 24, max(0, ex - 24):ex + 24] = True
    ground = walk & natural & ~darkleaf & ~(obj | under | black | water | near_ev)
    # 第 2 层：原版树冠（物件且偏绿），以及暗绿的树林地面纹理
    canopy = (obj & natural | darkleaf & ~obj & ~under) & ~(water | near_ev)
    if indoor: ground[:] = False; canopy[:] = False
    # 去掉零碎小块（墙角、檐下、房屋内部的封闭小格等误判）
    cand = allowed > 0; seen = np.zeros_like(cand); ys, xs = np.nonzero(cand); dropped = 0
    from collections import deque
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]: continue
        q = deque([(y0, x0)]); seen[y0, x0] = True; comp = []
        while q:
            y, x = q.popleft(); comp.append((y, x))
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < H and 0 <= xx < W and cand[yy, xx] and not seen[yy, xx]: seen[yy, xx] = True; q.append((yy, xx))
        if len(comp) < MIN_AREA:
            cy_, cx_ = zip(*comp); allowed[list(cy_), list(cx_)] = 0; dropped += len(comp)

    out = DATA / 'deco'; out.mkdir(parents=True, exist_ok=True)
    png = out / f'map{index}-deco.png'
    Image.fromarray(allowed.astype(np.uint8), 'L').save(png)
    vis = rgb.astype(np.float64) * 0.55
    col = np.zeros_like(vis)
    col[:] = (200, 40, 30)
    col[ground] = (235, 205, 40)
    col[canopy] = (40, 200, 210)
    col[allowed > 0] = (40, 190, 60)
    vis = rgb * 0.55 + col * 0.45
    zones = np.stack([allowed.astype(np.uint8), (ground * 255).astype(np.uint8), (canopy * 255).astype(np.uint8)], -1)
    Image.fromarray(zones, 'RGB').save(out / f'map{index}-deco-zones.png')
    Image.fromarray(vis.clip(0, 255).astype(np.uint8)).save(out / f'map{index}-deco-preview.png')
    stats = dict(map=index, place='indoor' if indoor else 'outdoor', blackRatio=float(black.mean()), seeds=confirmed, droppedSmallPixels=dropped, waterNote='水面按原版合成图偏蓝色近似识别，可能遗漏', reachablePositions=npos, reachableRatio=float(walk.mean()), encoding='L = 允许植物高度(逻辑像素)，0 禁止，上限 96', forbiddenRatio=float((allowed == 0).mean()),
                 lowOnlyRatio=float(((allowed > 0) & (allowed <= LOWH)).mean()), tallRatio=float((allowed > LOWH).mean()),
                 groundDecoRatio=float(ground.mean()), canopyRatio=float(canopy.mean()),
                 rule='高度 ≤ 到北侧最近可行走像素距离-4；横向±6px取最小，贴路至少6；可走/已有物体/正面墙与檐下/纯黑/水面=0；面积<900的零碎块作废',
                 outputSHA256=hashlib.sha256(png.read_bytes()).hexdigest())
    (out / f'map{index}-deco.json').write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--map', type=int, required=True)
    ap.add_argument('--start', action='append', default=[], help='追加起点 x,y（世界坐标，可多个）；默认已自动使用原版全部事件点')
    ap.add_argument('--place', choices=['auto', 'indoor', 'outdoor'], default='auto', help='室内地图不加花草；auto 按原版纯黑占比>30%% 判断')
    a = ap.parse_args()
    build(a.map, [tuple(int(v) for v in s.split(',')) for s in a.start] or None, a.place)
