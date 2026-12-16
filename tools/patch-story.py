"""剧情补丁层构建步骤：把 engine/bridge/story/*.pss 汇编成 C 数据，接到构建目录里的 global.c / text.c 副本。
设计见 pal-25d/docs/DESIGN_剧情补丁层_2026-12-10.md。engine/sdlpal 原文件不动。

.pss 语法（每行一条，# 后为注释）：
  hook 02822 0050 -> 标签      把原版地址 02822（原指令码须为 0050）换成跳到标签；原指令会被记录并在运行时核对
  标签:                        定义标签
  0059 0023                    原版指令：指令码 + 至多三个操作数（十六进制）；操作数可写 @标签
  upper 15 / lower 0           对话框（上/下），参数为头像号（十六进制）
  say 文字                      显示一行对话（自动追加到对话表）
  redraw                       0005
"""
import re, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'resources/pal98-runtime'


def _chunk(path, n):
    b = path.read_bytes()
    offs = struct.unpack_from('<%dI' % (n + 2), b, 0)
    return b[offs[n]:offs[n + 1]]


def assemble(story_dir):
    sss = DATA / 'sss.mkf'
    script_raw = _chunk(sss, 4)
    base_script = len(script_raw) // 8
    base_msg = len(_chunk(sss, 3)) // 4 - 1
    orig = lambda a: struct.unpack_from('<4H', script_raw, a * 8)
    entries, msgs, labels, hooks, fix, sprites, items = [], [], {}, [], [], [], []
    recipes, item_ids = {}, None
    files = sorted(story_dir.glob('*.pss'))
    for f in files:
        for ln, raw in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
            line = raw.split('#', 1)[0].rstrip() if not raw.lstrip().startswith('say ') else raw.rstrip()
            s = line.strip()
            if not s:
                continue
            where = f'{f.name}:{ln}'
            m = re.match(r'hook\s+([0-9A-Fa-f]+)\s+([0-9A-Fa-f]{4})\s*->\s*(\S+)$', s)
            if m:
                a, op = int(m.group(1), 16), int(m.group(2), 16)
                o = orig(a)
                if o[0] != op:
                    raise RuntimeError(f'{where}: 原版 {a:05X} 指令码是 {o[0]:04X}，不是 {op:04X}')
                hooks.append((a, o, m.group(3), where))
                continue
            m = re.match(r'sprite\s+([0-9A-Fa-f]{4})\s+mgo\s+(\d+)\s+(\d+)\s+crop\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)$', s)
            if m:
                sid, src, fr, x0, y0, x1, y1 = int(m.group(1), 16), *map(int, m.group(2, 3, 4, 5, 6, 7))
                if sid < 0x800:
                    raise RuntimeError(f'{where}: 自定义小人编号须 >= 0800')
                sprites.append((sid, make_sprite(src, fr, (x0, y0, x1, y1)), f'mgo {src}:{fr} crop {x0},{y0}-{x1},{y1}'))
                continue
            # 坐起：sprite ID situp 被单小人 帧 身体小人 帧 dx dy 行数——被单整帧（尺寸不变，跟原对象对齐），
            # 左上 26×50 内不是被单颜色的像素（原来的头）去掉，身体小人的前 rows 行贴在 (dx,dy)，最下 6 行被被单遮住。rows=0 就是原帧照搬。
            m = re.match(r'sprite\s+([0-9A-Fa-f]{4})\s+situp\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)$', s)
            if m:
                sid, *nums = int(m.group(1), 16), *map(int, m.group(*range(2, 9)))
                if sid < 0x800:
                    raise RuntimeError(f'{where}: 自定义小人编号须 >= 0800')
                sprites.append((sid, make_situp(*nums), 'situp %s' % ' '.join(map(str, nums))))
                continue
            # 战斗图搬上地图：sprite ID abc 敌人图编号 ——原版 abc.mkf 的前两帧，12 个方向每向 3 帧（第 0/1/0 帧），切姿势就能"扭动"
            # 两帧小人（如原版灵蝶 166）：sprite ID mgo2 小人编号——前两帧排成 12 方向每向 0/1/0，走路时就会扇动
            m = re.match(r'sprite\s+([0-9A-Fa-f]{4})\s+mgo2\s+(\d+)$', s)
            if m:
                sid, src = int(m.group(1), 16), int(m.group(2))
                if sid < 0x800:
                    raise RuntimeError(f'{where}: 自定义小人编号须 >= 0800')
                sprites.append((sid, make_abc(src, 'mgo.mkf'), 'mgo2 %d' % src))
                continue
            # 空小人（隐身）：sprite ID blank
            m = re.match(r'sprite\s+([0-9A-Fa-f]{4})\s+blank$', s)
            if m:
                sprites.append((int(m.group(1), 16), make_blank(), 'blank'))
                continue
            # 发光：sprite ID glow 战斗形象 帧——原版 f.mkf 一帧外面描一圈白光（三层由亮到淡），12 方向同一帧
            m = re.match(r'sprite\s+([0-9A-Fa-f]{4})\s+glow\s+(\d+)\s+(\d+)$', s)
            if m:
                sprites.append((int(m.group(1), 16), make_glow(int(m.group(2)), int(m.group(3))), 'glow f %s:%s' % m.group(2, 3)))
                continue
            # 叠图：sprite ID stack 底小人 上小人 dx dy——两张原版 mgo 小人的前两帧逐帧叠起来（如船 196＋船夫 197），
            # 上小人左上角放在底小人左上角偏 (dx,dy)；底小人的底边和水平中心不变，原对象换上它位置照旧
            m = re.match(r'sprite\s+([0-9A-Fa-f]{4})\s+stack\s+(\d+)\s+(\d+)\s+(-?\d+)\s+(-?\d+)$', s)
            if m:
                sprites.append((int(m.group(1), 16), make_stack(*map(int, m.group(2, 3, 4, 5))), 'stack %s %s %s %s' % m.group(2, 3, 4, 5)))
                continue
            m = re.match(r'sprite\s+([0-9A-Fa-f]{4})\s+abc\s+(\d+)$', s)
            if m:
                sid, src = int(m.group(1), 16), int(m.group(2))
                if sid < 0x800:
                    raise RuntimeError(f'{where}: 自定义小人编号须 >= 0800')
                sprites.append((sid, make_abc(src), 'abc %d' % src))
                continue
            # 单帧姿势：sprite ID pose 小人 帧 [截掉行数]——原版一帧整张做成 12 方向同一帧（跪、坐、躺等），
            # 给了截掉行数就从身体中下部（高度 55% 处起）抽掉这么多行，下摆/脚保留，拼成跪姿。
            # 战斗姿势搬上地图：sprite ID f 战斗形象 帧——原版 f.mkf（我方战斗图，面朝左上＝面向敌人）一帧做成 12 方向同一帧。
            # 各人第 0 帧站姿、1 半跪（虚弱）、2 倒地；逍遥 9/10 前冲。
            m = re.match(r'sprite\s+([0-9A-Fa-f]{4})\s+f\s+(\d+)\s+(\d+)$', s)
            if m:
                sid, src, fr = int(m.group(1), 16), int(m.group(2)), int(m.group(3))
                if sid < 0x800:
                    raise RuntimeError(f'{where}: 自定义小人编号须 >= 0800')
                sprites.append((sid, make_pose(src, fr, 0, 'f.mkf'), 'f %d:%d' % (src, fr)))
                continue
            m = re.match(r'sprite\s+([0-9A-Fa-f]{4})\s+pose\s+(\d+)\s+(\d+)(?:\s+(\d+))?$', s)
            if m:
                sid, src, fr = int(m.group(1), 16), int(m.group(2)), int(m.group(3))
                cut = int(m.group(4) or 0)
                if sid < 0x800:
                    raise RuntimeError(f'{where}: 自定义小人编号须 >= 0800')
                sprites.append((sid, make_pose(src, fr, cut), 'pose %d:%d cut %d' % (src, fr, cut)))
                continue
            # 炼蛊配方：recipe 主料[/主料…] + 辅料[/辅料…] -> 成品；没有辅料的是蛊卵单炼。用物品名（word.dat 里 0x3D–0x127 的道具）
            m = re.match(r'recipe\s+(\S+?)(?:\s*\+\s*(\S+?))?\s*->\s*(\S+)$', s)
            if m:
                if item_ids is None:
                    item_ids = _item_names()
                def look(n):
                    if n not in item_ids:
                        raise RuntimeError(f'{where}: 炼蛊配方里的物品名查不到或不唯一：{n}')
                    return item_ids[n]
                c = look(m.group(3))
                for x in m.group(1).split('/'):
                    for y in (m.group(2).split('/') if m.group(2) else [None]):
                        k = (look(x), look(y) if y else 0)
                        if k in recipes and recipes[k][0] != c:
                            raise RuntimeError(f'{where}: {x}+{y} 已在 {recipes[k][1]} 定为另一成品')
                        recipes.setdefault(k, (c, where))
                continue
            m = re.match(r'item\s+([0-9A-Fa-f]{4})\s+(\S+)\s+bitmap\s+([0-9A-Fa-f]+)\s+flags\s+([0-9A-Fa-f]+)\s+desc\s+@(\S+)$', s)
            if m:
                iid = int(m.group(1), 16)
                if not (565 <= iid < 575):
                    raise RuntimeError(f'{where}: 新道具编号须在 0235..023E（原版对象表 565 项之后；575–598 存炼蛊笔记，599 存剧情标记）')
                items.append((iid, m.group(2), int(m.group(3), 16), int(m.group(4), 16), m.group(5), where))
                continue
            m = re.match(r'(\S+):$', s)
            if m:
                if m.group(1) in labels:
                    raise RuntimeError(f'{where}: 标签重复 {m.group(1)}')
                labels[m.group(1)] = base_script + len(entries)
                continue
            if s.startswith('say '):
                msgs.append(s[4:].strip())
                entries.append([0xFFFF, base_msg + len(msgs) - 1, 0, 0])
                continue
            parts = s.split()
            if parts[0] in ('upper', 'lower'):
                entries.append([0x3C if parts[0] == 'upper' else 0x3D, int(parts[1], 16) if len(parts) > 1 else 0, 0, 0])
                continue
            if parts[0] == 'redraw':
                entries.append([0x05, 0, 0, 0])
                continue
            if not re.fullmatch(r'[0-9A-Fa-f]{4}', parts[0]) or len(parts) > 4:
                raise RuntimeError(f'{where}: 看不懂这一行：{s}')
            e = [int(parts[0], 16)]
            for k, x in enumerate(parts[1:]):
                if x.startswith('@'):
                    fix.append((len(entries), k + 1, x[1:], where))
                    e.append(0)
                else:
                    e.append(int(x, 16))
            entries.append(e + [0] * (4 - len(e)))
    for i, k, name, where in fix:
        if name not in labels:
            raise RuntimeError(f'{where}: 没有标签 {name}')
        entries[i][k] = labels[name]
    hook_rows = []
    for a, o, name, where in hooks:
        if name not in labels:
            raise RuntimeError(f'{where}: 没有标签 {name}')
        hook_rows.append((a, o, (0x0003, labels[name], 0, 0)))
    item_rows = []
    for iid, name, bmp, flags, desc, where in items:
        if desc not in labels:
            raise RuntimeError(f'{where}: 没有标签 {desc}')
        item_rows.append((iid, name, bmp, flags, labels[desc]))
    for e in entries:
        if any(not (0 <= v <= 0xFFFF) for v in e):
            raise RuntimeError(f'操作数越界：{e}')
    return dict(recipes=sorted((a, b, c) for (a, b), (c, _) in recipes.items()), items=item_rows, sprites=sprites, base_script=base_script, base_msg=base_msg, entries=entries, msgs=msgs, hooks=hook_rows, labels=labels, files=[f.name for f in files])


def _yj(src):
    import sys
    sys.path.insert(0, str(ROOT / 'tools/hd-reference'))
    from extract import yj2
    return bytes(yj2(src))


def _rle_decode(data, off):
    p = off + (4 if data[off:off + 4] == b'\x02\0\0\0' else 0)
    w, h = struct.unpack_from('<2H', data, p)
    p += 4
    g, pos = [None] * (w * h), 0
    while pos < w * h:
        r = data[p]; p += 1
        if r & 128 and r <= 128 + w:
            pos += r - 128
        else:
            for c in data[p:p + r]:
                g[pos] = c; pos += 1
            p += r
    return w, h, g


def _rle_encode(w, h, g):
    out = bytearray(struct.pack('<2H', w, h))
    for y in range(h):
        row, x = g[y * w:(y + 1) * w], 0
        while x < w:
            if row[x] is None:
                n = 0
                while x < w and row[x] is None and n < 0x7F:
                    x += 1; n += 1
                out.append(0x80 + n)
            else:
                run = []
                while x < w and row[x] is not None and len(run) < 0x7F:
                    run.append(row[x]); x += 1
                out.append(len(run)); out += bytes(run)
    return bytes(out)


def make_sprite(src, frame, box):
    """从原版 mgo 小人取一帧，裁出框内最大的一块连通图形（只用原版像素），做成 12 个方向都指向同一帧的小人。"""
    sss = DATA / 'mgo.mkf'
    b = sss.read_bytes()
    o0, o1 = struct.unpack_from('<2I', b, src * 4)
    d = _yj(b[o0:o1])
    w, h, g = _rle_decode(d, struct.unpack_from('<H', d, frame * 2)[0] * 2)
    x0, y0, x1, y1 = box
    cells = {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if 0 <= x < w and 0 <= y < h and g[y * w + x] is not None}
    best = set()
    while cells:
        seed = cells.pop(); comp = {seed}; st = [seed]
        while st:
            x, y = st.pop()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if q in cells:
                        cells.discard(q); comp.add(q); st.append(q)
        if len(comp) > len(best):
            best = comp
    xs = [x for x, _ in best]; ys = [y for _, y in best]
    bx0, by0, bw, bh = min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
    ng = [None] * (bw * bh)
    for x, y in best:
        ng[(y - by0) * bw + (x - bx0)] = g[y * w + x]
    rle = _rle_encode(bw, bh, ng)
    n = 12
    head = struct.pack('<%dH' % (n + 1), *([n + 1] * (n + 1)))
    return head + rle


def _mgo_frame(src, frame, mkf='mgo.mkf'):
    b = (DATA / mkf).read_bytes()
    o0, o1 = struct.unpack_from('<2I', b, src * 4)
    d = _yj(b[o0:o1])
    return _rle_decode(d, struct.unpack_from('<H', d, frame * 2)[0] * 2)


def make_pose(src, frame, cut, mkf='mgo.mkf'):
    w, h, g = _mgo_frame(src, frame, mkf)
    if cut:
        y0 = int(h * 0.55)
        rows = [g[y * w:(y + 1) * w] for y in range(h)]
        rows = rows[:y0] + rows[y0 + cut:]
        h = len(rows); g = [c for r in rows for c in r]
    rle = _rle_encode(w, h, g)
    n = 12
    return struct.pack('<%dH' % (n + 1), *([n + 1] * (n + 1))) + rle


def _pack_frames(frames, order):
    head = (len(order) + 1) * 2
    body, pos, at = b'', head, []
    for fr in frames:
        at.append(pos); body += fr; pos += len(fr)
        if pos % 2: body += b'\0'; pos += 1
    offs = [at[i] // 2 for i in order] + [pos // 2]
    return struct.pack('<%dH' % len(offs), *offs) + body


def make_blank():
    return _pack_frames([_rle_encode(1, 1, [None])], [0] * 12)


def _pal_nearest(rgb):
    pat = (DATA / 'pat.mkf').read_bytes()
    o0 = struct.unpack_from('<I', pat, 0)[0]
    best, bi = None, 0
    for i in range(1, 256):
        r, g, b = (pat[o0 + i * 3 + k] * 4 for k in range(3))
        d = (r - rgb[0]) ** 2 + (g - rgb[1]) ** 2 + (b - rgb[2]) ** 2
        if best is None or d < best:
            best, bi = d, i
    return bi


def make_glow(src, frame):
    w, h, g = _mgo_frame(src, frame, 'f.mkf')
    pad = 3
    W, H = w + pad * 2, h + pad * 2
    ng = [None] * (W * H)
    for y in range(h):
        for x in range(w):
            ng[(y + pad) * W + x + pad] = g[y * w + x]
    cols = [_pal_nearest(c) for c in ((255, 255, 255), (250, 240, 200), (200, 210, 230))]
    for ring, col in enumerate(cols):
        add = []
        for y in range(H):
            for x in range(W):
                if ng[y * W + x] is None and any(0 <= x + dx < W and 0 <= y + dy < H and ng[(y + dy) * W + x + dx] is not None
                                                 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    add.append(y * W + x)
        for i in add:
            ng[i] = col
    return _pack_frames([_rle_encode(W, H, ng)], [0] * 12)


def make_stack(base, top, dx, dy):
    frames = []
    for k in range(2):
        bw, bh, bg = _mgo_frame(base, k)
        tw, th, tg = _mgo_frame(top, k)
        x0, y0 = min(0, dx), min(0, dy)
        x1, y1 = max(bw, dx + tw), max(bh, dy + th)
        half = max(bw // 2 - x0, x1 - bw // 2)
        ox, W, H = half - bw // 2, half * 2, bh - y0
        ng = [None] * (W * H)
        for y in range(bh):
            for x in range(bw):
                if bg[y * bw + x] is not None: ng[(y - y0) * W + x + ox] = bg[y * bw + x]
        for y in range(th):
            for x in range(tw):
                yy = y + dy - y0
                if tg[y * tw + x] is not None and 0 <= yy < H: ng[yy * W + x + dx + ox] = tg[y * tw + x]
        frames.append(_rle_encode(W, H, ng))
    return _pack_frames(frames, [0, 1])


def make_abc(src, mkf='abc.mkf'):
    b = (DATA / mkf).read_bytes()
    o0, o1 = struct.unpack_from('<2I', b, src * 4)
    d = _yj(b[o0:o1])
    n = struct.unpack_from('<H', d, 0)[0]
    frames = [_rle_encode(*_rle_decode(d, struct.unpack_from('<H', d, i * 2)[0] * 2)) for i in range(min(n, 2))]
    order = [0, 1 % len(frames), 0] * 4
    head = (len(order) + 1) * 2
    offs, body, pos = [], b'', head
    uniq = {}
    for i in range(len(frames)):
        uniq[i] = pos; body += frames[i]; pos += len(frames[i])
        if pos % 2: body += b'\0'; pos += 1
    offs = [uniq[i] // 2 for i in order] + [pos // 2]
    return struct.pack('<%dH' % len(offs), *offs) + body


def make_situp(sheet, sf, body, bf, dx, dy, rows):
    """只用原版像素拼"坐起来"：见 assemble 里 situp 的说明。被单颜色 = 被单小人第 0 帧（整张盖住）用到的颜色。"""
    w, h, g = _mgo_frame(sheet, sf)
    cover = {c for c in _mgo_frame(sheet, 0)[2] if c is not None}
    ng = list(g)
    if rows:
        for y in range(min(h, 50)):
            for x in range(min(w, 26)):
                if ng[y * w + x] is not None and ng[y * w + x] not in cover:
                    ng[y * w + x] = None
        bw, bh, bg = _mgo_frame(body, bf)
        for y in range(min(rows, bh)):
            for x in range(bw):
                c = bg[y * bw + x]
                X, Y = x + dx, y + dy
                if c is None or not (0 <= X < w and 0 <= Y < h):
                    continue
                if y >= rows - 6 and ng[Y * w + X] is not None:
                    continue
                ng[Y * w + X] = c
    rle = _rle_encode(w, h, ng)
    n = 12
    return struct.pack('<%dH' % (n + 1), *([n + 1] * (n + 1))) + rle


def _item_names():
    # 道具名 → 对象号（只认 0x3D–0x127 的道具，同名的报不唯一）；笔记把物品号存成（号−0x30）一个字节，所以也要在 0x31–0x12E 之内
    d = (DATA / 'word.dat').read_bytes()
    seen = {}
    for i in range(0x3D, 0x128):
        n = d[i * 10:i * 10 + 10].decode('gbk', errors='replace').strip()
        if n:
            seen.setdefault(n, []).append(i)
    return {n: v[0] for n, v in seen.items() if len(v) == 1}


def c_wide(s):
    return 'L"' + ''.join(c if c not in '"\\' else '\\' + c for c in s) + '"'


def generate(story_dir, runtime_c):
    a = assemble(story_dir)
    se = lambda e: '{0x%04X,{0x%04X,0x%04X,0x%04X}}' % tuple(e)
    out = ['/* 由 tools/patch-story.py 生成，勿手改。来源：%s */' % ', '.join(a['files']),
           '#include "main.h"',
           '#define STORY_BASE_SCRIPT %d' % a['base_script'],
           '#define STORY_BASE_MSG %d' % a['base_msg'],
           '#define STORY_SCRIPT_COUNT %d' % len(a['entries']),
           '#define STORY_MSG_COUNT %d' % len(a['msgs']),
           '#define STORY_HOOK_COUNT %d' % len(a['hooks']),
           'static const SCRIPTENTRY STORY_SCRIPTS[] = {' + ','.join(se(e) for e in a['entries']) + '};',
           'static const WCHAR *const STORY_MSGS[] = {' + ','.join(c_wide(m) for m in a['msgs']) + '};',
           'typedef struct { WORD addr; SCRIPTENTRY orig, repl; } STORYHOOK;',
           'static const STORYHOOK STORY_HOOKS[] = {' + ','.join('{0x%04X,%s,%s}' % (h[0], se(h[1]), se(h[2])) for h in a['hooks']) + '};',
           '#define STORY_SPRITE_COUNT %d' % len(a['sprites']),
           ''.join('static const BYTE STORY_SPRITE_%d[] = {%s}; /* %04X %s */\n' % (i, ','.join(str(x) for x in s[1]), s[0], s[2]) for i, s in enumerate(a['sprites'])),
           'typedef struct { WORD id; const BYTE *data; int len; } STORYSPRITE;',
           'static const STORYSPRITE STORY_SPRITES[] = {' + (','.join('{0x%04X,STORY_SPRITE_%d,%d}' % (s[0], i, len(s[1])) for i, s in enumerate(a['sprites'])) or '{0,0,0}') + '};',
           '#define STORY_RECIPE_COUNT %d' % len(a['recipes']),
           'static const WORD STORY_RECIPES[][3] = {' + (','.join('{0x%04X,0x%04X,0x%04X}' % r for r in a['recipes']) or '{0,0,0}') + '};',
           '#define STORY_ITEM_COUNT %d' % len(a['items']),
           'typedef struct { WORD id; const WCHAR *name; WORD bitmap, flags, desc; } STORYITEM;',
           'static const STORYITEM STORY_ITEMS[] = {' + (','.join('{0x%04X,%s,%d,0x%04X,0x%04X}' % (i[0], c_wide(i[1]), i[2], i[3], i[4]) for i in a['items']) or '{0,0,0,0,0}') + '};',
           '/* 标签：' + ', '.join('%s=%05X' % kv for kv in a['labels'].items()) + ' */',
           runtime_c.read_text(encoding='utf-8')]
    return '\n'.join(out) + '\n', a


def patch_story_sources(sources, src, build, engine):
    def once(s, a, b, what):
        if s.count(a) != 1:
            raise RuntimeError(f'story patch boundary changed in {what}: {a[:60]} ({s.count(a)})')
        return s.replace(a, b, 1)
    out = build / 'story'
    out.mkdir(exist_ok=True)
    code, info = generate(engine / 'bridge/story', engine / 'bridge/pal_story_patch.c')
    gen = out / 'pal_story_patch.c'
    gen.write_text(code, encoding='utf-8', newline='\n')
    by_name = {p.name: p for p in sources}
    g = by_name['global.c'].read_text(encoding='utf-8', errors='surrogateescape')
    g = once(g, '      PAL_ReadGlobalGameData();\n   }', '      PAL_ReadGlobalGameData();\n      PAL_StoryPatchScripts();\n   }', 'global.c')
    g = once(g, '#include "main.h"', '#include "main.h"\nextern void PAL_StoryPatchScripts(void);\nextern void PAL_StoryPatchObjects(void);', 'global.c')
    # 新游戏：原版只读 565 项进对象表，后面的项（新道具、剧情标记 599）会残留上一局的值，先清零
    g = once(g, '   if (gConfig.fIsWIN95)\n   {\n      PAL_MKFReadChunk((LPBYTE)(p->rgObject), sizeof(p->rgObject), 2, gpGlobals->f.fpSSS);',
             '   if (gConfig.fIsWIN95)\n   {\n      memset(p->rgObject, 0, sizeof(p->rgObject));\n      PAL_MKFReadChunk((LPBYTE)(p->rgObject), sizeof(p->rgObject), 2, gpGlobals->f.fpSSS);', 'global.c')
    # 新道具：新游戏和读档都会整表覆盖对象表，所以每次 PAL_InitGameData 结尾补写
    g = once(g, '   memset(gpGlobals->rgPlayerStatus, 0, sizeof(gpGlobals->rgPlayerStatus));\n\n   PAL_UpdateEquipments();\n}',
             '   memset(gpGlobals->rgPlayerStatus, 0, sizeof(gpGlobals->rgPlayerStatus));\n\n   PAL_StoryPatchObjects();\n   PAL_UpdateEquipments();\n}', 'global.c')
    # 物品菜单：有紫金葫芦时加「炼蛊」「炼蛊笔记」（PAL_StoryInventoryMenu 返回 1 就不走原版两项菜单）
    ug = by_name['uigame.c'].read_text(encoding='utf-8', errors='surrogateescape')
    ug = once(ug, '      { 2,      INVMENU_LABEL_USE,        TRUE,     PAL_XY(43, 73 + 18) },\n   };\n',
              '      { 2,      INVMENU_LABEL_USE,        TRUE,     PAL_XY(43, 73 + 18) },\n   };\n\n   if (PAL_StoryInventoryMenu()) return;\n', 'uigame.c')
    ug = once(ug, '#include "main.h"', '#include "main.h"\nextern int PAL_StoryInventoryMenu(void);', 'uigame.c')
    t = by_name['text.c'].read_text(encoding='utf-8', errors='surrogateescape')
    t = once(t, '       g_TextLib.iFontFlavor = kFontFlavorAuto;\n   }',
             '       g_TextLib.iFontFlavor = kFontFlavorAuto;\n       PAL_StoryPatchText(&g_TextLib.lpMsgBuf, &g_TextLib.nMsgs);\n       PAL_StoryPatchWords(g_TextLib.lpWordBuf, g_TextLib.nWords);\n   }', 'text.c')
    t = once(t, '#include "main.h"', '#include "main.h"\nextern void PAL_StoryPatchText(LPWSTR **, int *);\nextern void PAL_StoryPatchWords(LPWSTR *, int);', 'text.c')
    # 自定义指令 00F0 obj sprite：设置事件对象的小人（原版脚本没有这条指令；须在切场景之前用，切场景时才载入图）
    sc = by_name['script.c'].read_text(encoding='utf-8', errors='surrogateescape')
    sc = once(sc, '      VIDEO_BackupScreen(gpScreen);\n      break;\n\n   default:',
              '      VIDEO_BackupScreen(gpScreen);\n      break;\n\n   case 0x00F0: /* 剧情补丁层：设置事件对象小人 */\n'
              '      if (pScript->rgwOperand[0] > 0 && pScript->rgwOperand[0] <= gpGlobals->g.nEventObject)\n'
              '      {\n'
              '         gpGlobals->g.lprgEventObject[pScript->rgwOperand[0] - 1].wSpriteNum = pScript->rgwOperand[1];\n'
              '         /* 对象在当前场景里：立刻重载场景小人，换图马上生效（会把 partyoffset 复位，镜头移动要放在换图之后） */\n'
              '         if (pScript->rgwOperand[0] > gpGlobals->g.rgScene[gpGlobals->wNumScene - 1].wEventObjectIndex &&\n'
              '             pScript->rgwOperand[0] <= gpGlobals->g.rgScene[gpGlobals->wNumScene].wEventObjectIndex)\n'
              '         {\n'
              '            PAL_SetLoadFlags(kLoadScene);\n'
              '            PAL_LoadResources();\n'
              '         }\n'
              '      }\n'
              '      break;\n\n'
              '   case 0x00FB: /* 剧情补丁层：角色 r-1 入队（已在队则不动）；队伍满（原版 3 人上限）就顶替最后一人；op1 非 0 则回满 HP/MP */\n'
              '      {\n'
              '         WORD r = pScript->rgwOperand[0] - 1;\n'
              '         int have = 0, n;\n'
              '         if (pScript->rgwOperand[0] == 0 || r >= MAX_PLAYER_ROLES) break;\n'
              '         for (i = 0; i <= gpGlobals->wMaxPartyMemberIndex; i++) if (gpGlobals->rgParty[i].wPlayerRole == r) have = 1;\n'
              '         if (!have)\n'
              '         {\n'
              '            if (gpGlobals->wMaxPartyMemberIndex < MAX_PLAYERS_IN_PARTY - 1)\n'
              '            {\n'
              '               n = ++gpGlobals->wMaxPartyMemberIndex;\n'
              '               gpGlobals->rgParty[n] = gpGlobals->rgParty[n - 1];\n'
              '               gpGlobals->rgTrail[n] = gpGlobals->rgTrail[n - 1];\n'
              '            }\n'
              '            else n = gpGlobals->wMaxPartyMemberIndex;\n'
              '            gpGlobals->rgParty[n].wPlayerRole = r;\n'
              '         }\n'
              '         if (pScript->rgwOperand[1])\n'
              '         {\n'
              '            gpGlobals->g.PlayerRoles.rgwHP[r] = gpGlobals->g.PlayerRoles.rgwMaxHP[r];\n'
              '            gpGlobals->g.PlayerRoles.rgwMP[r] = gpGlobals->g.PlayerRoles.rgwMaxMP[r];\n'
              '         }\n'
              '         else if (gpGlobals->g.PlayerRoles.rgwHP[r] == 0) gpGlobals->g.PlayerRoles.rgwHP[r] = 1;\n'
              '         PAL_SetLoadFlags(kLoadPlayerSprite);\n'
              '      }\n'
              '      break;\n\n'
              '   case 0x00FC: /* 剧情补丁层：提前播放原版结局的女娲篇（FBP75/74 + 结局动画），之后 00A0 不再重播洪水和女娲篇 */\n'
              '      if (pScript->rgwOperand[0] == 6) PAL_StoryCranes(); /* 6：原版开场白鹤段（山水＋九只白鹤，不带标题） */\n'
              '      else if (pScript->rgwOperand[0] == 5) PAL_Shutdown(0); /* 5：直接结束游戏（与原版 00A0 最后一步相同），不放原版结局后段和片尾字幕 */\n'
              '      else if (pScript->rgwOperand[0] == 1) PAL_StoryEndingSkip();\n'
              '      else if (pScript->rgwOperand[0] == 2) { SDL_FillRect(gpScreen, NULL, 0); PAL_SetPalette(0, FALSE); VIDEO_UpdateScreen(NULL); }\n'
              '      else if (pScript->rgwOperand[0] == 3 || pScript->rgwOperand[0] == 4)\n'
              '      {  /* 3：紧跟其后的各句（FFFF）当诗，一字一字显示在当前画面（压暗）上；4：紧跟其后的一句显示在黑屏中央（全剧终） */\n'
              '         WORD msgs[16]; int n = 0;\n'
              '         while (n < 16 && gpGlobals->g.lprgScriptEntry[wScriptEntry + 1].wOperation == 0xFFFF)\n'
              '            msgs[n++] = gpGlobals->g.lprgScriptEntry[++wScriptEntry].rgwOperand[0];\n'
              '         if (pScript->rgwOperand[0] == 3) PAL_StoryPoem(msgs, n); else if (n > 0) PAL_StoryEndCaption(msgs[0]);\n'
              '      }\n'
              '      else PAL_StoryEndingNuwa();\n'
              '      break;\n\n'
              '   case 0x00F8: /* 剧情补丁层：记下当前场景、队伍、位置、背景音乐，以及场景 n 的进场脚本，供 00F9 原样回来（过场切到别处再回来用） */\n'
              '   case 0x00F9: /* 剧情补丁层：复原 00F8 记下的一切，并切回原场景 */\n'
              '      {\n'
              '         static PARTY s_party[MAX_PLAYABLE_PLAYER_ROLES];\n'
              '         static TRAIL s_trail[MAX_PLAYABLE_PLAYER_ROLES];\n'
              '         static PAL_POS s_vp;\n'
              '         static WORD s_dir, s_layer, s_scene, s_other, s_enter, s_max, s_music, s_ok = 0;\n'
              '         if (pScript->wOperation == 0x00F8)\n'
              '         {\n'
              '            memcpy(s_party, gpGlobals->rgParty, sizeof(s_party));\n'
              '            memcpy(s_trail, gpGlobals->rgTrail, sizeof(s_trail));\n'
              '            s_vp = gpGlobals->viewport; s_dir = gpGlobals->wPartyDirection; s_layer = gpGlobals->wLayer;\n'
              '            s_max = gpGlobals->wMaxPartyMemberIndex; s_scene = gpGlobals->wNumScene; s_music = gpGlobals->wNumMusic;\n'
              '            s_other = pScript->rgwOperand[0];\n'
              '            if (s_other > 0 && s_other <= MAX_SCENES) s_enter = gpGlobals->g.rgScene[s_other - 1].wScriptOnEnter;\n'
              '            s_ok = 1;\n'
              '         }\n'
              '         else if (s_ok)\n'
              '         {\n'
              '            if (s_other > 0 && s_other <= MAX_SCENES) { gpGlobals->g.rgScene[s_other - 1].wScriptOnEnter = s_enter; g_StoryEnterScene = s_other; g_StoryEnterValue = s_enter; }\n'
              '            memcpy(gpGlobals->rgParty, s_party, sizeof(s_party));\n'
              '            memcpy(gpGlobals->rgTrail, s_trail, sizeof(s_trail));\n'
              '            gpGlobals->viewport = s_vp; gpGlobals->wPartyDirection = s_dir;\n'
              '            gpGlobals->wMaxPartyMemberIndex = s_max;\n'
              '            if (gpGlobals->wNumScene != s_scene)\n'
              '            {\n'
              '               gpGlobals->wNumScene = s_scene;\n'
              '               PAL_SetLoadFlags(kLoadScene);\n'
              '               gpGlobals->fEnteringScene = TRUE;\n'
              '            }\n'
              '            gpGlobals->wLayer = s_layer;\n'
              '            if (gpGlobals->wNumMusic != s_music) { gpGlobals->wNumMusic = s_music; AUDIO_PlayMusic(s_music, TRUE, 1.0f); }\n'
              '            PAL_SetLoadFlags(kLoadPlayerSprite);\n'
              '            PAL_UpdateEquipments();\n'
              '            s_ok = 0;\n'
              '         }\n'
              '      }\n'
              '      break;\n\n'
              '   case 0x00F6: /* 剧情补丁层：设剧情标记 n（存在对象表末项 599，随存档保存） */\n'
              '      if (pScript->rgwOperand[0] < 7 * 16)\n'
              '         gpGlobals->g.rgObject[MAX_OBJECTS - 1].rgwData[pScript->rgwOperand[0] / 16] |= (WORD)(1 << (pScript->rgwOperand[0] % 16));\n'
              '      break;\n\n'
              '   case 0x00F7: /* 剧情补丁层：剧情标记 n 没设就跳到 addr */\n'
              '      if (pScript->rgwOperand[0] >= 7 * 16 ||\n'
              '          !(gpGlobals->g.rgObject[MAX_OBJECTS - 1].rgwData[pScript->rgwOperand[0] / 16] & (1 << (pScript->rgwOperand[0] % 16))))\n'
              '         wScriptEntry = pScript->rgwOperand[1] - 1;\n'
              '      break;\n\n'
              '   case 0x00F5: /* 剧情补丁层：白光 dir steps */\n'
              '      PAL_StoryWhite(pScript->rgwOperand[0], pScript->rgwOperand[1]);\n'
              '      break;\n\n'
              '   case 0x00F4: /* 剧情补丁层：闪电 n 次 */\n'
              '      PAL_StoryLightning(pScript->rgwOperand[0]);\n'
              '      break;\n\n'
              '   case 0x00F3: /* 剧情补丁层：下雨 n（0 停） */\n'
              '      PAL_StorySetRain(pScript->rgwOperand[0]);\n'
              '      break;\n\n'
              '   case 0x00ED: /* 剧情补丁层：RNG 过场动画上叠画小人 n（0＝关掉），关键帧用 00EE 给 */\n'
              '      PAL_StoryRngOverlay(pScript->rgwOperand[0]);\n'
              '      break;\n\n'
              '   case 0x00EE: /* 剧情补丁层：叠画关键帧——RNG 帧号（高 4 位是朝向）、屏幕脚底 x、y */\n'
              '      PAL_StoryRngKey(pScript->rgwOperand[0], pScript->rgwOperand[1], pScript->rgwOperand[2]);\n'
              '      break;\n\n'
              '   case 0x00EC: /* 剧情补丁层：炼蛊（新仙剑式两件合一＋炼蛊笔记），原版炼蛊皿的使用脚本 hook 到这里 */\n'
              '      if (pScript->rgwOperand[0] == 1) PAL_StoryGuFill(); /* QA：填笔记 */\n'
              '      else PAL_StoryAlchemy();\n'
              '      break;\n\n'
              '   case 0x00EB: /* 剧情补丁层：终战把八头蛇临时换成拜月·水魔兽（1 ready脚本）/ 换回（0）/ 吸血回体力（2 回复量） */\n'
              '      PAL_StoryBoss(pScript->rgwOperand[0], pScript->rgwOperand[1], wEventObjectID);\n'
              '      break;\n\n'
              '   case 0x00EA: /* 剧情补丁层：事件对象 obj 的状态不等于 s 就跳到 addr（用原版对象状态判断剧情进度） */\n'
              '      if (pScript->rgwOperand[0] == 0 || pScript->rgwOperand[0] > gpGlobals->g.nEventObject ||\n'
              '          gpGlobals->g.lprgEventObject[pScript->rgwOperand[0] - 1].sState != (SHORT)pScript->rgwOperand[1])\n'
              '         wScriptEntry = pScript->rgwOperand[2] - 1;\n'
              '      break;\n\n'
              '   case 0x00FA: /* 剧情补丁层：在地图上逐帧播原版战斗效果 fire.mkf #n，效果图右下角对准地图像素 (x,y)，每帧 110 毫秒 */\n'
              '      PAL_StoryFire(pScript->rgwOperand[0], (SHORT)pScript->rgwOperand[1], (SHORT)pScript->rgwOperand[2]);\n'
              '      break;\n\n'
              '   case 0x00FD: /* 剧情补丁层：角色 r-1（不在队里就不管）画到地图像素 (x,y)；镜头不动 */\n'
              '   case 0x00FE: /* 剧情补丁层：角色 r-1 朝向 dir、姿势 g（只改这一人） */\n'
              '      for (i = 0; i <= (short)gpGlobals->wMaxPartyMemberIndex; i++)\n'
              '      {\n'
              '         if (gpGlobals->rgParty[i].wPlayerRole != pScript->rgwOperand[0] - 1) continue;\n'
              '         if (pScript->wOperation == 0x00FD)\n'
              '         {\n'
              '            gpGlobals->rgParty[i].x = (SHORT)pScript->rgwOperand[1] - PAL_X(gpGlobals->viewport);\n'
              '            gpGlobals->rgParty[i].y = (SHORT)pScript->rgwOperand[2] - PAL_Y(gpGlobals->viewport);\n'
              '         }\n'
              '         else\n'
              '         {\n'
              '            int f = gpGlobals->g.PlayerRoles.rgwWalkFrames[gpGlobals->rgParty[i].wPlayerRole];\n'
              '            if (f == 0) f = 3;\n'
              '            gpGlobals->rgParty[i].wFrame = pScript->rgwOperand[1] * f + pScript->rgwOperand[2];\n'
              '            if (i == 0) gpGlobals->wPartyDirection = pScript->rgwOperand[1];\n'
              '         }\n'
              '      }\n'
              '      break;\n\n'
              '   case 0x00F1: /* 剧情补丁层：记下当前队伍（角色顺序），供 00F2 复原 */\n'
              '   case 0x00F2: /* 剧情补丁层：复原 00F1 记下的队伍 */\n'
              '      {\n'
              '         static WORD s_roles[MAX_PLAYABLE_PLAYER_ROLES];\n'
              '         static int s_max = -1;\n'
              '         if (pScript->wOperation == 0x00F1)\n'
              '         {\n'
              '            s_max = gpGlobals->wMaxPartyMemberIndex;\n'
              '            for (i = 0; i <= s_max; i++) s_roles[i] = gpGlobals->rgParty[i].wPlayerRole;\n'
              '         }\n'
              '         else if (s_max >= 0)\n'
              '         {\n'
              '            gpGlobals->wMaxPartyMemberIndex = s_max;\n'
              '            for (i = 0; i <= s_max; i++) gpGlobals->rgParty[i].wPlayerRole = s_roles[i];\n'
              '            s_max = -1;\n'
              '            PAL_SetLoadFlags(kLoadPlayerSprite);\n'
              '            PAL_LoadResources();\n'
              '            PAL_UpdateEquipments();\n'
              '         }\n'
              '      }\n'
              '      break;\n\n   default:', 'script.c')
    sc = once(sc, '#include "main.h"', '#include "main.h"\nWORD g_StoryEnterScene = 0, g_StoryEnterValue = 0; /* 剧情补丁层 00F9：进场脚本跑完后再复原（否则会被进场脚本的返回值覆盖） */\nextern void PAL_StorySetRain(int);\nextern void PAL_StoryLightning(int);\nextern void PAL_StoryWhite(int, int);\nextern VOID PAL_StoryEndingNuwa(VOID);\nextern VOID PAL_StoryEndingSkip(VOID);\nextern VOID PAL_StoryPoem(const WORD *, int);\nextern VOID PAL_StoryEndCaption(WORD);\nextern VOID PAL_StoryCranes(VOID);\nextern VOID PAL_StoryFire(WORD, int, int);\nextern VOID PAL_StoryAlchemy(VOID);\nextern VOID PAL_StoryGuFill(VOID);\nextern VOID PAL_StoryBoss(WORD, WORD, WORD);\nextern VOID PAL_StoryRngOverlay(WORD);\nextern VOID PAL_StoryRngKey(WORD, WORD, WORD);', 'script.c')
    t = once(t, '   PAL_ClearKeyState();\n\n   while (TRUE)\n   {\n      UTIL_Delay(100);\n',
             '   PAL_ClearKeyState();\n   PAL_StoryRainBegin();\n\n   while (TRUE)\n   {\n      UTIL_Delay(100);\n      PAL_StoryRainTick();\n', 'text.c')
    t = once(t, 'extern void PAL_StoryPatchText(LPWSTR **, int *);', 'extern void PAL_StoryPatchText(LPWSTR **, int *);\nextern void PAL_StoryRainBegin(void);\nextern void PAL_StoryRainTick(void);', 'text.c')
    sn = by_name['scene.c'].read_text(encoding='utf-8', errors='surrogateescape')
    sn = once(sn, '   PAL_SceneDrawSprites();\n\n#if PAL_DEBUG_SHOW_SEARCH_TRIGGER_RANGE', '   PAL_SceneDrawSprites();\n   PAL_StoryRainScene();\n\n#if PAL_DEBUG_SHOW_SEARCH_TRIGGER_RANGE', 'scene.c')
    sn = once(sn, '#include "main.h"', '#include "main.h"\nextern void PAL_StoryRainScene(void);', 'scene.c')
    rs = by_name['res.c'].read_text(encoding='utf-8', errors='surrogateescape')
    rs = once(rs, '         l = PAL_MKFGetDecompressedSize(n, gpGlobals->f.fpMGO);', '         l = PAL_StorySpriteSize(n, gpGlobals->f.fpMGO);', 'res.c')
    rs = once(rs, '         if (PAL_MKFDecompressChunk(gpResources->lppEventObjectSprites[i], l,\n            n, gpGlobals->f.fpMGO) > 0)',
              '         if (PAL_StorySpriteLoad(gpResources->lppEventObjectSprites[i], l,\n            n, gpGlobals->f.fpMGO) > 0)', 'res.c')
    # 队员小人也走补丁小人（0065 换成自制姿势用）
    assert rs.count('l = PAL_MKFGetDecompressedSize(wSpriteNum, gpGlobals->f.fpMGO);') == 2 and rs.count('PAL_MKFDecompressChunk(gpResources->rglpPlayerSprite[') == 2
    rs = rs.replace('l = PAL_MKFGetDecompressedSize(wSpriteNum, gpGlobals->f.fpMGO);', 'l = PAL_StorySpriteSize(wSpriteNum, gpGlobals->f.fpMGO);')
    rs = rs.replace('PAL_MKFDecompressChunk(gpResources->rglpPlayerSprite[', 'PAL_StorySpriteLoad((LPBYTE)gpResources->rglpPlayerSprite[')
    rs = once(rs, '#include "main.h"', '#include "main.h"\nextern INT PAL_StorySpriteSize(UINT, FILE *);\nextern INT PAL_StorySpriteLoad(LPBYTE, UINT, UINT, FILE *);', 'res.c')
    pl = by_name['play.c'].read_text(encoding='utf-8', errors='surrogateescape')
    pl = once(pl, '         gpGlobals->g.rgScene[i].wScriptOnEnter = PAL_RunTriggerScript(gpGlobals->g.rgScene[i].wScriptOnEnter, 0xFFFF);\n',
              '         gpGlobals->g.rgScene[i].wScriptOnEnter = PAL_RunTriggerScript(gpGlobals->g.rgScene[i].wScriptOnEnter, 0xFFFF);\n'
              '         if (g_StoryEnterScene > 0 && g_StoryEnterScene <= MAX_SCENES) { gpGlobals->g.rgScene[g_StoryEnterScene - 1].wScriptOnEnter = g_StoryEnterValue; g_StoryEnterScene = 0; }\n', 'play.c')
    pl = once(pl, '#include "main.h"', '#include "main.h"\nextern WORD g_StoryEnterScene, g_StoryEnterValue;', 'play.c')
    # 结局：原版 00A0 → PAL_EndingScreen = 洪水(RNG 110–末) → 女娲篇(FBP75/74+结局动画) → 后段。
    # 00FC 先单独播女娲篇并记标记；之后 00A0 跳过洪水和女娲篇，只播后段（真结局 ⑦⑧ 用）。
    en = by_name['ending.c'].read_text(encoding='utf-8', errors='surrogateescape')
    rg_name = 'rngplay_observed.c' if 'rngplay_observed.c' in by_name else 'rngplay.c'  # build-engine 先把它拷成 rngplay_observed.c
    rg = by_name[rg_name].read_text(encoding='utf-8', errors='surrogateescape')
    rg = once(rg, 'PAL_RNGBlitToSurface(rng, Decompress(buf, rng, 65000), gpScreen) == -1', 'PAL_StoryRngBlit(rng, Decompress(buf, rng, 65000), iStartFrame) == -1', 'rngplay.c')
    rg = once(rg, '#include "main.h"', '#include "main.h"\nextern INT PAL_StoryRngBlit(const uint8_t *, int, int);', 'rngplay.c')
    rg += '\n/* 剧情补丁层：给 00ED 叠画用（原函数是 static） */\nINT PAL_StoryRngBlitRaw(const uint8_t *rng, int len, SDL_Surface *s) { return PAL_RNGBlitToSurface(rng, len, s); }\n'
    en = once(en, '\t\tif (!win_music) AUDIO_PlayMusic(0x1a, TRUE, 0);\n\t\tPAL_RNGPlay(gpGlobals->iCurPlayingRNG, 110, 150, 7);\n\t\tPAL_RNGPlay(gpGlobals->iCurPlayingRNG, 151, -1, 9);\n\n\t\tPAL_FadeOut(2);\n\n\t\tif (!win_music) AUDIO_PlayMusic(0x19, TRUE, 0);\n\n\t\tPAL_ShowFBP(75, 0);\n\t\tPAL_FadeIn(5, FALSE, 1);\n\t\tPAL_ScrollFBP(74, 0xf, TRUE);\n\n\t\tPAL_FadeOut(1);\n\n\t\tSDL_FillRect(gpScreen, NULL, 0);\n\t\tgpGlobals->wNumPalette = 4;\n\t\tgpGlobals->fNeedToFadeIn = TRUE;\n\t\tPAL_EndingAnimation();\n',
              '\t\tif (!g_StoryNuwaDone)\n\t\t{\n\t\tif (!win_music) AUDIO_PlayMusic(0x1a, TRUE, 0);\n\t\tPAL_RNGPlay(gpGlobals->iCurPlayingRNG, 110, 150, 7);\n\t\tPAL_RNGPlay(gpGlobals->iCurPlayingRNG, 151, -1, 9);\n\n\t\tPAL_FadeOut(2);\n\n\t\tif (!win_music) AUDIO_PlayMusic(0x19, TRUE, 0);\n\n\t\tPAL_ShowFBP(75, 0);\n\t\tPAL_FadeIn(5, FALSE, 1);\n\t\tPAL_ScrollFBP(74, 0xf, TRUE);\n\n\t\tPAL_FadeOut(1);\n\n\t\tSDL_FillRect(gpScreen, NULL, 0);\n\t\tgpGlobals->wNumPalette = 4;\n\t\tgpGlobals->fNeedToFadeIn = TRUE;\n\t\tPAL_EndingAnimation();\n\t\t}\n\t\tg_StoryNuwaDone = 0;\n', 'ending.c')
    en = once(en, '#include "main.h"', '#include "main.h"\n'
              'static int g_StoryNuwaDone = 0;\n'
              'VOID PAL_EndingAnimation(VOID);\n'
              '/* 剧情补丁层 00FC：单独播原版结局的女娲篇（灵儿化女娲迎战水魔兽），并让随后的 00A0 跳过洪水和女娲篇 */\n'
              'VOID PAL_StoryEndingNuwa(VOID)\n{\n'
              '   PAL_FadeOut(2);\n'
              '   AUDIO_PlayMusic(0x19, TRUE, 0);\n'
              '   /* 用户 2026-12-15：原版 FBP 75（逍遥落水、灵儿飞越巨浪）和 74（拜月合体水魔兽）在新剧情里不要，直接接女娲大战水魔兽 */\n'
              '   SDL_FillRect(gpScreen, NULL, 0);\n'
              '   gpGlobals->wNumPalette = 4;\n'
              '   gpGlobals->fNeedToFadeIn = TRUE;\n'
              '   PAL_EndingAnimation();\n'
              '   g_StoryNuwaDone = 1;\n}\n'
              '/* 剧情补丁层 00FC 0001：真结局 ⑧ 已演完，随后的 00A0 跳过原版结局的洪水、女娲篇和悲剧收尾，直接放片尾字幕 */\n'
              'VOID PAL_StoryEndingSkip(VOID) { g_StoryNuwaDone = 2; }\n'
              "\n/* 剧情补丁层 00FC 0003：诗。把当前画面隔点压暗当底图（以后换成 Codex 的收尾剧情图），诗逐句、逐字显示，全部显示完停一会儿（可按键跳过）后淡出 */\nstatic VOID PAL_StoryWaitMs(DWORD ms)\n{\n   DWORD end = SDL_GetTicks() + ms;\n   while (SDL_GetTicks() < end) { PAL_ProcessEvent(); UTIL_Delay(10); }\n}\nVOID PAL_StoryPoem(const WORD *msgs, int n)\n{\n   int i, k, y0, step = 22;\n   if (SDL_MUSTLOCK(gpScreen)) SDL_LockSurface(gpScreen);\n   for (i = 0; i < gpScreen->h; i++)\n   {\n      LPBYTE row = (LPBYTE)gpScreen->pixels + i * gpScreen->pitch;\n      for (k = (i & 1); k < gpScreen->w; k += 2) row[k] = 0;\n   }\n   if (SDL_MUSTLOCK(gpScreen)) SDL_UnlockSurface(gpScreen);\n   VIDEO_UpdateScreen(NULL);\n   PAL_StoryWaitMs(600);\n   y0 = (200 - n * step) / 2;\n   for (i = 0; i < n; i++)\n   {\n      LPCWSTR s = PAL_GetMsg(msgs[i]);\n      WCHAR buf[64];\n      int len = (int)wcslen(s), w, x;\n      if (len > 63) len = 63;\n      w = PAL_TextWidth(s);\n      x = (320 - w) / 2; if (x < 0) x = 0;\n      for (k = 1; k <= len; k++)\n      {\n         wcsncpy(buf, s, k); buf[k] = 0;\n         PAL_DrawText(buf, PAL_XY(x, y0 + i * step), 0x4F, TRUE, TRUE, FALSE);\n         PAL_StoryWaitMs(s[k - 1] == L'，' || s[k - 1] == L'。' ? 450 : 160);\n      }\n      PAL_StoryWaitMs(700);\n   }\n   PAL_ClearKeyState();\n   PAL_WaitForKey(5000);\n   PAL_FadeOut(2);\n}\n/* 剧情补丁层 00FC 0006：原版开场白鹤段（FBP 3/4 山水、白鹤小人 0x49），不带标题；约 8 秒或按键，淡出 */\nVOID PAL_StoryCranes(VOID)\n{\n   SDL_Surface *up = VIDEO_CreateCompatibleSurface(gpScreen), *down = VIDEO_CreateCompatibleSurface(gpScreen);\n   LPBYTE buf = (LPBYTE)UTIL_calloc(1, 320 * 200 * 2), buf2 = buf + 320 * 200;\n   LPSPRITE crane = (LPSPRITE)UTIL_calloc(1, 32000);\n   SDL_Rect s, d;\n   int pos[9][3], i, img = 120, fr = 0;\n   DWORD t0;\n   PAL_MKFReadChunk(buf, 320 * 200, gConfig.fIsWIN95 ? 0x03 : 0x26, gpGlobals->f.fpFBP);\n   Decompress(buf, buf2, 320 * 200);\n   PAL_FBPBlitToSurface(buf2, up);\n   PAL_MKFReadChunk(buf, 320 * 200, gConfig.fIsWIN95 ? 0x04 : 0x27, gpGlobals->f.fpFBP);\n   Decompress(buf, buf2, 320 * 200);\n   PAL_FBPBlitToSurface(buf2, down);\n   PAL_MKFReadChunk(buf, 32000, 0x49, gpGlobals->f.fpMGO);\n   Decompress(buf, crane, 32000);\n   for (i = 0; i < 9; i++) { pos[i][0] = RandomLong(140, 420); pos[i][1] = RandomLong(5, 90); pos[i][2] = RandomLong(0, 7); }\n   s.x = 0; s.w = 320; d.x = 0; d.w = 320;\n   PAL_ClearKeyState();\n   t0 = SDL_GetTicks();\n   while (SDL_GetTicks() - t0 < 8000)\n   {\n      PAL_ProcessEvent();\n      if (img > 1) img--;\n      s.y = img; s.h = 200 - img; d.y = 0; d.h = s.h;\n      VIDEO_CopySurface(up, &s, gpScreen, &d);\n      s.y = 0; s.h = img; d.y = 200 - img; d.h = s.h;\n      VIDEO_CopySurface(down, &s, gpScreen, &d);\n      for (i = 0; i < 9; i++)\n      {\n         LPCBITMAPRLE f = PAL_SpriteGetFrame(crane, pos[i][2] = (pos[i][2] + (fr & 1)) % 8);\n         if (img > 1 && (img & 1)) pos[i][1]++;\n         PAL_RLEBlitToSurface(f, gpScreen, PAL_XY(pos[i][0], pos[i][1]));\n         pos[i][0]--;\n      }\n      fr++;\n      if (fr == 1) { PAL_FadeIn(1, FALSE, 1); }\n      else VIDEO_UpdateScreen(NULL);\n      if (g_InputState.dwKeyPress & (kKeyMenu | kKeySearch)) break;\n      UTIL_Delay(60);\n   }\n   PAL_FadeOut(2);\n   VIDEO_FreeSurface(up); VIDEO_FreeSurface(down);\n   free(buf); free(crane);\n   PAL_ClearKeyState();\n}\n/* 剧情补丁层 00FA：在地图上逐帧播原版战斗效果（fire.mkf），效果图右下角对准地图像素 (x,y)；效果号低 8 位是编号，8–11 位起始帧，12–15 位结束帧（不含，0＝到最后） */\nVOID PAL_StoryFire(WORD eff, int x, int y)\n{\n   INT l, i, n;\n   WORD num = eff & 0xFF;\n   l = PAL_MKFGetDecompressedSize(num, gpGlobals->f.fpFIRE);\n   LPSPRITE spr;\n   if (l <= 0) return;\n   spr = (LPSPRITE)UTIL_malloc(l);\n   if (PAL_MKFDecompressChunk((LPBYTE)spr, l, num, gpGlobals->f.fpFIRE) <= 0) { free(spr); return; }\n   n = PAL_SpriteGetNumFrames(spr);\n   if (eff >> 12) n = eff >> 12;\n   for (i = (eff >> 8) & 15; i < n; i++)\n   {\n      LPCBITMAPRLE f = PAL_SpriteGetFrame(spr, i);\n      PAL_MakeScene();\n      if (f) PAL_RLEBlitToSurface(f, gpScreen, PAL_XY(x - PAL_X(gpGlobals->viewport) - PAL_RLEGetWidth(f), y - PAL_Y(gpGlobals->viewport) - PAL_RLEGetHeight(f)));\n      VIDEO_UpdateScreen(NULL);\n      UTIL_Delay(110);\n   }\n   free(spr);\n}\n/* 剧情补丁层 00FC 0004：黑屏中央一句（全剧终），淡入，停住（可按键跳过），淡出 */\nVOID PAL_StoryEndCaption(WORD msg)\n{\n   LPCWSTR s = PAL_GetMsg(msg);\n   int w = PAL_TextWidth(s);\n   SDL_FillRect(gpScreen, NULL, 0);\n   PAL_DrawText(s, PAL_XY((320 - w) / 2, 92), 0x4F, TRUE, FALSE, FALSE);\n   PAL_FadeIn(0, FALSE, 2);\n   PAL_ClearKeyState();\n   PAL_WaitForKey(5000);\n   PAL_FadeOut(2);\n}", 'ending.c')
    en = once(en, '\tif (!(avi_played = PAL_PlayAVI("5.avi")))',
              '\tif (g_StoryNuwaDone == 2)\n\t{\n\t\tPAL_FadeOut(2);\n\t\tSDL_FillRect(gpScreen, NULL, 0);\n\t\tPAL_SetPalette(5, FALSE);\n\t\tPAL_EndingSetEffectSprite(0);\n\t\tg_StoryNuwaDone = 0;\n\t}\n\telse if (!(avi_played = PAL_PlayAVI("5.avi")))', 'ending.c')
    # 已被其他补丁暂存过的副本就地修改（保留其所在目录的头文件查找）；原版文件则复制到 build/story
    staged = {}
    for name, s in (('global.c', g), ('text.c', t), ('script.c', sc), ('res.c', rs), ('scene.c', sn), ('play.c', pl), ('ending.c', en), ('uigame.c', ug), (rg_name, rg)):
        cur = by_name[name]
        p = out / name if cur.parent == src else cur
        p.write_text(s, encoding='utf-8', errors='surrogateescape', newline='\n')
        staged[name] = p
    sources = [staged.get(p.name, p) for p in sources] + [gen]
    print('story patch: %d scripts, %d msgs, %d hooks from %s' % (len(info['entries']), len(info['msgs']), len(info['hooks']), info['files']), flush=True)
    return sources


if __name__ == '__main__':
    code, info = generate(ROOT / 'engine/bridge/story', ROOT / 'engine/bridge/pal_story_patch.c')
    print('base script %d, base msg %d, %d scripts, %d msgs, hooks %s' % (info['base_script'], info['base_msg'], len(info['entries']), len(info['msgs']), [('%05X' % h[0]) for h in info['hooks']]))
    for k, v in info['labels'].items():
        print('  %s = %05X' % (k, v))
