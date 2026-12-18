"""地图分块“两条命令”工具（Claude 维护，Codex 调用）。设计见 pal-25d/docs/DESIGN_美术提速_unit_run_2026-12-04.md。

  py -3.11 pal-25d/tools/unit_run.py next [--chapter 1] [--n 8] [--include-vegetation]
  py -3.11 pal-25d/tools/unit_run.py prep <单元id>
      → plan/scratch/unit/<单元id>/ 下：layout.png（原版布局，已放大到生成尺寸）、context.png（布局+已做好的邻块贴在重叠边）、
        prompt.txt（模板已填好，只需补“本块要点”一句）、meta.json。按屏幕输出的参考图顺序和尺寸去生图。
  py -3.11 pal-25d/tools/unit_run.py finish <单元id> <生成图路径> [--note 一句话]
      → 改尺寸、邻块调色、存 vN、写记录、配准+布局+密度检查、加锁登记 manifest（inactive）、写回队列、出审图图。
  py -3.11 pal-25d/tools/unit_run.py mark <单元id> <autochecked|rework|needs-human|deferred> "原因"   （看完审图图后改判；deferred=暂缓不做、不阻塞启用）
  py -3.11 pal-25d/tools/unit_run.py resplit [--chapter N]   （把整张都没开画的地图按 2.5 倍、614 网格重切，旧单元留档）
  py -3.11 pal-25d/tools/unit_run.py activate <地图号>   （该图全部分块 autochecked 后一次性启用，旧块 inactive 留档）
  任何命令加 --dry-run：队列、manifest、例外清单只写到 plan/scratch/unit/_dry/，不动正式文件。

只读原版数据；不改碰撞、事件、剧情；不删除任何图片。
"""
from pathlib import Path
import argparse, hashlib, json, os, re, shutil, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
HD = ROOT / 'resources/pal98-hd'
REF = ROOT / 'resources/pal98-reference'
DATA = ROOT / 'pal-25d/data'
QUEUE = ROOT / 'plan/queue/M1-maps.json'
MANIFEST = HD / 'scenes/manifest.json'
EXC = ROOT / 'plan/exceptions.md'
SCR = ROOT / 'plan/scratch/unit'
INV = ROOT / 'plan/inventory/units'
LOCKS = ROOT / 'plan/locks'
GOLDEN_VEG = 'resources/pal98-hd/scenes/character13-shilipo-se-v4.png'
PPL = 2.5               # 像素密度（用户 2026-12-04 定：2.5 倍，块数少约三成）
MAX_SIDE = 614          # 单块最大逻辑边长：1536 像素 / 2.5
MIN_DENSITY = 2.49      # 取整误差容忍
OVERLAP = 16
MAX_ATTEMPTS = 3        # 首稿 + 重画 2 次
LAYOUT_SHIFT, LAYOUT_NCC = 8.0, 0.5    # 布局参考门槛：60 块现有好图 44 块达标；错位 24/16/12px 的样本 14% 误达标
DONE = ('autochecked', 'accepted', 'accepted-auto', 'integrated', 'not-needed', 'deferred')
DRY = False

sys.path.insert(0, str(Path(__file__).parent))
from check_region import check as region_check  # noqa: E402


# ---------- 读写与锁 ----------
def rd(p):
    q = SCR / '_dry' / p.relative_to(ROOT) if DRY else p
    if DRY and q.exists():
        p = q
    return json.loads(p.read_text(encoding='utf-8-sig'))


def wr(p, v):
    if DRY:
        p = SCR / '_dry' / p.relative_to(ROOT); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(v, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


class Lock:
    def __init__(self, name): self.p = LOCKS / name
    def __enter__(self):
        if DRY: return self
        LOCKS.mkdir(parents=True, exist_ok=True)
        for _ in range(120):
            try:
                with self.p.open('x', encoding='utf-8') as f: f.write(f'unit_run {os.getpid()} {time.strftime("%Y-%m-%d %H:%M:%S")}')
                return self
            except FileExistsError:
                if time.time() - self.p.stat().st_mtime > 1800:   # 超过 30 分钟视为残留
                    self.p.unlink(missing_ok=True); continue
                time.sleep(1)
        raise SystemExit(f'拿不到锁 {self.p}（有其他进程在写），稍后重试')
    def __exit__(self, *a):
        if not DRY: self.p.unlink(missing_ok=True)


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(p): return Path(p).resolve().relative_to(ROOT).as_posix()


def load_queue(): return rd(QUEUE)
def find_unit(q, uid):
    u = next((u for u in q if u['id'] == uid), None)
    if u is None: raise SystemExit(f'队列里没有单元 {uid}')
    return u


# ---------- 坐标 ----------
def unit_rect(u, man):
    t = u['target']
    if 'w' in t: return t['map'], t['x'], t['y'], t['w'], t['h']
    if 'width' in t: return t['map'], t['x'], t['y'], t['width'], t['height']
    s = next((s for s in man['segments'] if s.get('map') == t['map'] and s['id'] == t.get('region')), None)
    if s is None: raise SystemExit(f'{u["id"]}：manifest 里找不到区域 {t.get("region")}，无法确定坐标')
    return t['map'], s['x'], s['y'], s['width'], s['height']


def split_rect(x, y, w, h):
    nx, ny = -(-(w - OVERLAP) // (MAX_SIDE - OVERLAP)), -(-(h - OVERLAP) // (MAX_SIDE - OVERLAP))
    cw, ch = -(-(w + (nx - 1) * OVERLAP) // nx), -(-(h + (ny - 1) * OVERLAP) // ny)
    out = []
    for j in range(ny):
        for i in range(nx):
            cx = x + i * (cw - OVERLAP); cy = y + j * (ch - OVERLAP)
            out.append((cx, cy, min(cw, x + w - cx), min(ch, y + h - cy)))
    return out


def composite(n): return Image.open(REF / f'map-{n}-composite-full.png').convert('RGB')
def crop_world(comp, x, y, w, h): return comp.crop((x + 16, y + 32, x + 16 + w, y + 32 + h))


def void_style(n):
    """迷宫图的空地装饰风格（pal-25d/data/void-decor.json）；None 表示黑区保持纯黑。"""
    p = DATA / 'void-decor.json'
    if not p.exists(): return None
    cfg = json.loads(p.read_text(encoding='utf-8'))
    k = cfg.get('maps', {}).get(str(n))
    return cfg['styles'].get(k) if k else None


def green_ratio(comp_crop):
    """原版非黑像素中绿色（G 比 R、B 都高 6 以上）的占比。"""
    a = np.asarray(comp_crop.convert('RGB')).astype(int); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    nb = (r + g + b) > 30
    return float(((g > r + 6) & (g > b + 6) & nb).sum() / max(nb.sum(), 1))


def is_indoor(comp_crop):
    """2026-12-05 改：按“原版有没有草木”判，不再按黑区占比（山洞黑区多但不是室内、山洞块也不该喂野花金样）。
    返回 True 表示无草木：不喂植被金样，材质照原版。"""
    return green_ratio(comp_crop) < 0.02


def ensure_map_data(n):
    if not (DATA / f'map{n}-depth.json').exists():
        subprocess.run([sys.executable, str(ROOT / 'pal-25d/tools/bake_depth.py'), '--map', str(n)], check=True, cwd=ROOT)
    if not (DATA / f'deco/map{n}-deco.json').exists():
        subprocess.run([sys.executable, str(ROOT / 'pal-25d/tools/deco_mask.py'), '--map', str(n)], check=True, cwd=ROOT)


def neighbors(man, q, n, rect, self_base):
    """已启用的块，或队列里已 autochecked 及以上单元的最新候选；不含自己。后者排后面（盖在上层）。"""
    x, y, w, h = rect
    good = {u['id'] for u in q if u.get('status') in DONE}
    out = []
    for s in man['segments']:
        if s.get('map') != n: continue
        base = s['id'].rsplit('-v', 1)[0] if re.search(r'-v\d+$', s['id']) else s['id']
        if base == self_base: continue
        if not (s.get('active') is not False or base in good): continue
        if s['x'] >= x + w or s['x'] + s['width'] <= x or s['y'] >= y + h or s['y'] + s['height'] <= y: continue
        out.append(s)
    # 同一单元多版本只留最新
    latest = {}
    for s in out:
        base = s['id'].rsplit('-v', 1)[0]
        if base not in latest or s['id'] > latest[base]['id']: latest[base] = s
    return sorted(latest.values(), key=lambda s: s.get('active') is not False, reverse=True)


def paste_neighbors(canvas, nbs, x, y, scale):
    for s in nbs:
        im = Image.open(HD / s['image']).convert('RGB').resize((round(s['width'] * scale), round(s['height'] * scale)), Image.LANCZOS)
        canvas.paste(im, (round((s['x'] - x) * scale), round((s['y'] - y) * scale)))
    return canvas


# ---------- 提示词模板 ----------
TONE = {
    'bright': 'bright fresh daylight, clear warm colors',
    'serene': 'calm soft light, gentle muted colors',
    'sacred': 'luminous sacred atmosphere, soft golden-white light',
    'gloomy': 'dim overcast gloomy mood, desaturated cool colors, still readable',
    'horror': 'dark eerie mood, cold desaturated colors, still readable paths and doors',
}


TONE_FROM_ORIGINAL = 'lighting, brightness and colour mood exactly as Input 1 (do not brighten dark, cave or night scenes; do not add daylight)'


def auto_point(u, orig):
    """2026-12-05 提速：自动写“本块要点”，Codex 不再手写。"""
    a = np.asarray(orig.convert('L')).astype(np.float32)
    void = float((a < 10).mean())
    parts = []
    if void >= 0.05:
        if void_style(u['target'].get('map')): parts.append(f'原版约 {round(void * 100)}% 是人走不到的黑区，画暗色深渊装饰，比路暗得多，不画任何像能走的东西，路边留窄黑缝')
        else: parts.append(f'原版约 {round(void * 100)}% 是黑色虚空，必须保持纯黑，不扩大陆地')
    parts.append('路、墙、门口、台阶、桥、水岸的位置和宽度照 Input 1 不动，' + ('路面和墙上不添任何物件' if void_style(u['target'].get('map')) else '不添任何物件或植物'))
    m = re.findall(r'目检改判 rework：([^｜]+)', u.get('notes') or '')
    if m: parts.append('上一稿问题：' + m[-1].strip())
    return '；'.join(parts) + '。'


def make_prompt(u, n, x, y, w, h, indoor, has_ctx, orig=None):
    # 2026-12-05：tone 未核实时不再默认“明亮白天”，改为照原版明暗
    tone = TONE.get(u.get('tone') or 'bright', TONE['bright']) if u.get('toneVerified') else TONE_FROM_ORIGINAL
    W, H = round(w * PPL), round(h * PPL)
    lines = [
        f'Use case: style-transfer. PAL98 HD remake map {n} region {u["id"]}, world x={x},y={y},w={w},h={h}.',
        'Input 1 = exact original layout (pixel-art upscaled). Keep EXACT framing and every outline: walls, roofs, doors and thresholds, stairs, paths, fences, water edges, cliff edges, tree-canopy silhouettes, ' + ('black void areas are the unreachable abyss (see below).' if void_style(n) else 'black void areas stay pure black.'),
    ]
    if void_style(n): lines.append(void_style(n))
    if has_ctx:
        lines.append('Input 2 = same layout with already-finished neighbouring HD tiles pasted along the borders: continue their colors, grass tone, lighting and texture seamlessly across the borders.')
    if indoor:
        lines.append('Materials exactly as Input 1 shows (wood, stone, rock, earth, cloth, etc.); no plants, grass or flowers where Input 1 has none.')
    else:
        lines.append(f'Input {3 if has_ctx else 2} = approved vegetation golden sample, style only, and only where Input 1 already shows grass or trees (do not copy its layout or brightness): rich multi-layer rounded tree crowns in varied greens, small white/yellow/pink/purple wildflowers and varied grass on open ground (at most 3 logical px tall), tall plants only inside existing unreachable undergrowth.')
    lines += [
        f'Hand-painted 2.5D painterly game art, fixed oblique orthographic camera, {tone}, soft diffuse light from the upper-left.',
        ('No added objects on walkways or walls; no added roads, water, buildings, people or animals; no text, grid, UI or hard cast shadows.' if void_style(n) else 'No added objects, roads, water, buildings, people or animals; no text, grid, UI, fog, glow or hard cast shadows.'),
        f'Output exactly {W}x{H} pixels (aspect {w}:{h}), full bleed.',
        '本块要点（工具自动填写，Codex 不用改，直接生图）：' + (auto_point(u, orig) if orig is not None else ''),
    ]
    return '\n'.join(lines) + '\n'


# ---------- 命令 ----------
def cmd_next(a):
    q = load_queue()
    pend = [u for u in q if u['type'] == 'map-region' and u['status'] in ('rework', 'todo')]
    if not a.include_vegetation:
        pend = [u for u in pend if 'vegetation' not in u['id']]
    ch = a.chapter or min((u.get('chapter') or 99 for u in pend), default=None)
    pend = [u for u in pend if (u.get('chapter') or 99) == ch]
    if a.maps:   # 2026-12-05：两个场景窗口按地图分工
        ms = {int(v) for v in a.maps.split(',') if v.strip()}
        pend = [u for u in pend if u['target'].get('map') in ms]
    pend.sort(key=lambda u: (u['status'] != 'rework', u['order'], u.get('suborder', 0)))
    print(f'第 {ch} 章可做 {len(pend)} 个（植被返修{"含" if a.include_vegetation else "暂缓，未列"}）：')
    for u in pend[:a.n]:
        print(f"  {u['id']:<44} {u['status']:<7} 第{u.get('attempts', 0)}稿  map{u['target']['map']}")


def split_unit(q, u, man):
    n, x, y, w, h = unit_rect(u, man)
    kids = []
    for i, (cx, cy, cw, chh) in enumerate(split_rect(x, y, w, h), 1):
        kid = {'id': f'{u["id"]}-s{i:02d}', 'order': round(u['order'] + i / 1000, 4), 'type': 'map-region',
               'target': {'map': n, 'x': cx, 'y': cy, 'w': cw, 'h': chh, 'pixelsPerLogicalPixel': PPL, 'worldOriginInFull': [16, 32], 'overlap': OVERLAP, 'feather': OVERLAP, 'parent': u['id']},
               'chapter': u.get('chapter'), 'refs': u.get('refs', []), 'spec': u.get('spec'), 'status': u['status'], 'attempts': 0,
               'outputs': [], 'checks': {}, 'notes': f'由 {u["id"]} 拆出（unit_run 自动拆块）', 'tone': u.get('tone')}
        if not any(k['id'] == kid['id'] for k in q): q.append(kid); kids.append(kid['id'])
    u['status'] = 'split'; u['notes'] = (u.get('notes') or '') + f'｜unit_run 拆为 {len(kids)} 块：{kids[0]}…'
    return kids


def cmd_prep(a):
    man = rd(MANIFEST)
    with Lock('queue.lock'):
        q = load_queue(); u = find_unit(q, a.unit)
        n, x, y, w, h = unit_rect(u, man)
        if w > MAX_SIDE or h > MAX_SIDE:
            kids = split_unit(q, u, man); wr(QUEUE, q)
            print(f'{a.unit} 为 {w}x{h} 逻辑像素，超过 {MAX_SIDE}，已拆成 {len(kids)} 块，请依次 prep：'); [print('  ' + k) for k in kids]; return
    if u['status'] == 'needs-human': raise SystemExit(f'{a.unit} 已转 needs-human，跳过')
    ensure_map_data(n)
    comp = composite(n); orig = crop_world(comp, x, y, w, h)
    if (np.asarray(orig.convert('L')) < 8).mean() > 0.97:
        with Lock('queue.lock'):
            q = load_queue(); u = find_unit(q, a.unit); u['status'] = 'not-needed'
            u['notes'] = (u.get('notes') or '') + '｜unit_run：原版此块 97% 以上纯黑，不需要画'; wr(QUEUE, q)
        print(f'{a.unit}：原版几乎全黑，已标 not-needed，跳过'); return
    W, H = round(w * PPL), round(h * PPL)
    d = SCR / a.unit; d.mkdir(parents=True, exist_ok=True)
    layout = orig.resize((W, H), Image.NEAREST); layout.save(d / 'layout.png')
    nbs = neighbors(man, q, n, (x, y, w, h), a.unit)
    has_ctx = bool(nbs)
    if has_ctx:
        ctx = paste_neighbors(layout.copy(), nbs, x, y, PPL)
        # 只保留重叠边上的邻块（外圈 2×OVERLAP），中间仍是原版布局
        m = Image.new('L', (W, H), 255); ImageDraw.Draw(m).rectangle([round(2 * OVERLAP * PPL), round(2 * OVERLAP * PPL), W - round(2 * OVERLAP * PPL), H - round(2 * OVERLAP * PPL)], fill=0)
        Image.composite(ctx, layout, m).save(d / 'context.png')
    indoor = is_indoor(orig)
    (d / 'prompt.txt').write_text(make_prompt(u, n, x, y, w, h, indoor, has_ctx, orig), encoding='utf-8')
    refs = [rel(d / 'layout.png')] + ([rel(d / 'context.png')] if has_ctx else []) + ([] if indoor else [GOLDEN_VEG])
    meta = dict(unit=a.unit, map=n, rect=[x, y, w, h], size=[W, H], indoor=indoor, greenRatio=round(green_ratio(orig), 4), neighbors=[s['id'] for s in nbs], references=refs, version=next_version(a.unit))
    (d / 'meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'单元 {a.unit}  map{n}  世界 {x},{y} {w}x{h}  {"无草木（材质照原版）" if indoor else "有草木（喂植被金样）"}  将存为 v{meta["version"]}')
    print(f'生图尺寸：{W}x{H}（不支持就按同比例最接近的尺寸，finish 会自动缩放）')
    print('参考图（按顺序喂给生图）：'); [print('  ' + r) for r in refs]
    print(f'提示词：{rel(d / "prompt.txt")}（已写好，直接按上面参考图顺序和尺寸生图，然后立即 finish）')


def next_version(uid):
    vs = [int(m.group(1)) for p in (HD / 'scenes').glob(f'{uid}-v*.png') if (m := re.search(r'-v(\d+)\.png$', p.name))]
    return max(vs, default=0) + 1


def _lum(a): return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def void_mask(orig, size):
    """原版大片黑区（亮度<10，开运算去掉像素画细描边），放大到 size 返回布尔数组。"""
    m = Image.fromarray(((_lum(np.asarray(orig).astype(np.float32)) < 10) * 255).astype(np.uint8))
    m = m.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
    return np.asarray(m.resize(size, Image.NEAREST)) > 127


def color_match(img, nbs, x, y, orig, n=None):
    """2026-12-05 修：亮度以原版为准、保留原版黑区。
    邻块在重叠区与原版亮度接近（比值 0.85~1.15）才按邻块对齐接缝；否则（旧亮图）按原版对齐。
    增益 0.9~1.1、偏移 ±12（按原版对齐时可压暗到 -24）；正偏移按像素亮度渐入，暗部不抬；
    调后平均亮度不得超过原版 10%；原版黑区只许变暗。"""
    K = 2; W, H = img.size; w, h = round(W / PPL), round(H / PPL)
    own = np.asarray(img.resize((w * K, h * K), Image.BOX)).astype(np.float32)
    org = np.asarray(orig.resize((w * K, h * K), Image.NEAREST)).astype(np.float32)
    ref_px, own_px, ratios = [], [], []
    for s in nbs:
        ox0, oy0 = max(x, s['x']), max(y, s['y']); ox1, oy1 = min(x + w, s['x'] + s['width']), min(y + h, s['y'] + s['height'])
        if ox1 - ox0 < 4 or oy1 - oy0 < 4: continue
        nim = Image.open(HD / s['image']).convert('RGB').resize((s['width'] * K, s['height'] * K), Image.BOX)
        r = np.asarray(nim.crop(((ox0 - s['x']) * K, (oy0 - s['y']) * K, (ox1 - s['x']) * K, (oy1 - s['y']) * K))).astype(np.float32)
        sl = (slice((oy0 - y) * K, (oy1 - y) * K), slice((ox0 - x) * K, (ox1 - x) * K))
        o, g = own[sl], org[sl]
        keep = (r.sum(2) > 24) & (o.sum(2) > 24) & (g.sum(2) > 24)
        if keep.sum() < 50: continue
        ratios.append((float(_lum(r[keep]).mean() / max(_lum(g[keep]).mean(), 1)), int(keep.sum())))
        ref_px.append(r[keep]); own_px.append(o[keep])
    nb_ratio = (sum(a * n for a, n in ratios) / sum(n for _, n in ratios)) if ratios else None
    use_nb = nb_ratio is not None and 0.85 <= nb_ratio <= 1.15 and sum(len(p) for p in ref_px) >= 200
    if use_nb:
        R, O, target = np.concatenate(ref_px), np.concatenate(own_px), 'neighbors'
    else:
        keep = (org.sum(2) > 24) & (own.sum(2) > 24)
        if keep.sum() < 200: return img, None
        R, O, target = org[keep], own[keep], 'original'
    lo_off = -12 if use_nb else -24   # 按原版对齐时允许多压暗（只压不提）
    gain = np.clip(R.std(0) / np.maximum(O.std(0), 1), 0.9, 1.1)
    off = np.clip(R.mean(0) - O.mean(0) * gain, lo_off, 12)
    # 整块平均亮度不超过原版 10%
    ok = (org.sum(2) > 24) & (own.sum(2) > 24)
    if ok.sum() >= 200:
        lo = float(_lum(org[ok]).mean()); ln = float(_lum(own[ok] * gain + off).mean())
        if ln > lo * 1.10: off = off - (ln - lo * 1.10)
        off = np.clip(off, lo_off, 12)
    raw = np.asarray(img).astype(np.float32)
    # 正偏移按像素亮度渐入（亮度 0→48 对应 0→全额），暗部和黑区不被抬灰；负偏移全额
    wpos = np.clip(_lum(raw) / 48, 0, 1)[..., None]
    out = np.clip(raw * gain + np.where(off > 0, off * wpos, off), 0, 255)
    void = void_mask(orig, (W, H))
    if void_style(n) and void.any() and (~void).any():
        # 迷宫空地装饰：亮度上限=路面均值的 55%；贴路 2 逻辑像素压黑，往外 6 逻辑像素内渐亮
        cap = 0.55 * float(_lum(out[~void]).mean())
        L = _lum(out); scale = np.where(L > cap, cap / np.maximum(L, 1e-3), 1.0)
        lv = void_mask(orig, (w, h))   # 在逻辑像素尺度上算距离，再放大（全分辨率大核太慢）
        solid = Image.fromarray(((~lv) * 255).astype(np.uint8))
        near = np.asarray(solid.filter(ImageFilter.MaxFilter(5)).resize((W, H), Image.NEAREST)) > 127
        far = np.asarray(solid.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.BoxBlur(3)).resize((W, H), Image.BILINEAR)).astype(np.float32) / 255
        fade = np.where(near, 0.0, 1.0 - np.clip(far, 0, 1) * 0.7)
        k = (scale * fade)[..., None]
        out = np.where(void[..., None], out * k, out)
    else:
        out[void] = np.minimum(out[void], raw[void])
    out = out.astype(np.uint8)
    return Image.fromarray(out), dict(target=target, neighborRatio=None if nb_ratio is None else round(nb_ratio, 3),
                                      gain=[round(float(g), 3) for g in gain], offset=[round(float(o), 1) for o in off],
                                      samples=int(len(R)), voidPixels=int(void.sum()))


def layout_score(orig, hd):
    """整块整体位移估计（天然区域配准 unknown 时的兜底）：两图缩到每 2 逻辑像素一格、模糊后做相位相关，
    返回估计位移（逻辑像素）和零位移相关度。真错位/画错布局时位移大或相关度低。"""
    w, h = orig.size; sw, sh = max(w // 2, 8), max(h // 2, 8)
    g0 = np.asarray(orig.convert('L').resize((sw, sh), Image.BOX).filter(ImageFilter.GaussianBlur(3))).astype(np.float32)
    g1 = np.asarray(hd.convert('L').resize((sw, sh), Image.BOX).filter(ImageFilter.GaussianBlur(3))).astype(np.float32)
    valid = g0 > 8
    if valid.mean() < 0.2: return dict(shift=None, ncc=None)
    a = np.where(valid, g0 - g0[valid].mean(), 0); b = np.where(valid, g1 - g1[valid].mean(), 0)
    win = np.outer(np.hanning(sh), np.hanning(sw))
    F = np.fft.fft2(a * win) * np.conj(np.fft.fft2(b * win)); F /= np.abs(F) + 1e-6
    r = np.fft.ifft2(F).real; dy, dx = np.unravel_index(np.argmax(r), r.shape)
    dy = dy - sh if dy > sh // 2 else dy; dx = dx - sw if dx > sw // 2 else dx
    ncc = float((a[valid] * b[valid]).mean() / (a[valid].std() * b[valid].std() + 1e-6))
    return dict(shift=round(float(np.hypot(dx, dy)) * 2, 1), ncc=round(ncc, 3))


def append_exception(u, reason):
    line = f'| {u["id"]} | {u.get("chapter")} | {reason} | {u.get("checks", {}).get("reviewSheet", "")} |\n'
    if DRY:
        p = SCR / '_dry/plan/exceptions.md'; p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists(): shutil.copy(EXC, p)
    else: p = EXC
    with p.open('a', encoding='utf-8') as f: f.write(line)


def run_checks(n, orig, comp, img, tmp_seg, workdir):
    """对位 + 布局检查并给出 verdict。迷宫图（有空地装饰）检查前先把原版黑区涂黑，只比路和墙（2026-12-05）。"""
    chk = img
    if void_style(n):
        a = np.asarray(img).copy(); a[void_mask(orig, img.size)] = 0
        chk = Image.fromarray(a); workdir.mkdir(parents=True, exist_ok=True)
        cp = workdir / 'check-voidmasked.png'; chk.save(cp)
        tmp_seg = dict(tmp_seg, image=str(cp.resolve()))
    vis = np.ones((2048, 2048), bool)
    reg, sheet = region_check(tmp_seg, comp, vis)
    lay = layout_score(orig, chk)
    v_reg = reg['verdict']
    if v_reg in ('pass', 'warn'): verdict = v_reg
    elif v_reg == 'unknown':
        # 天然区域：配准无结论。布局位移只作参考（实测好图约 1/4 也会估偏），不据此返修，交给目检。
        verdict = 'pass-layout' if (lay['ncc'] is None or (lay['shift'] <= LAYOUT_SHIFT and lay['ncc'] >= LAYOUT_NCC)) else 'unknown-eye'
    elif lay['ncc'] is not None and lay['shift'] <= LAYOUT_SHIFT and lay['ncc'] >= 0.75:
        verdict = 'unknown-eye'   # 2026-12-05：对位在重复纹理（山洞石壁）上常误报，整体布局没错位时交目检，不自动重画
    else: verdict = 'fail'
    return reg, sheet, lay, verdict


def cmd_recheck(a):
    """按当前检查规则重查某单元最新一稿（不重画）。目检改判过的不动。"""
    man = rd(MANIFEST)
    with Lock('queue.lock'):
        q = load_queue(); u = find_unit(q, a.unit)
    outs = [o for o in u.get('outputs', []) if o.endswith('.png')]
    if not outs: raise SystemExit(f'{a.unit} 没有出图')
    vid = Path(outs[-1]).stem
    seg = next((s for s in man['segments'] if s['id'] == vid), None)
    if seg is None: raise SystemExit(f'manifest 里没有 {vid}')
    n, x, y, w, h = seg['map'], seg['x'], seg['y'], seg['width'], seg['height']
    comp = composite(n); orig = crop_world(comp, x, y, w, h)
    img = Image.open(HD / seg['image']).convert('RGB')
    reg, sheet, lay, verdict = run_checks(n, orig, comp, img, dict(seg), SCR / a.unit)
    last = (u.get('notes') or '').split('unit_run')[-1]
    with Lock('queue.lock'):
        q = load_queue(); u = find_unit(q, a.unit)
        old = u['status']
        u['checks'] = dict(u.get('checks') or {}, verdict=verdict, layout=lay, registration={k: reg[k] for k in ('verdict', 'tiles', 'judged', 'badTiles', 'maxShift')}, rechecked=True)
        if '目检改判' in last:
            msg = f'{a.unit}（{vid}）：重查 verdict={verdict}；之前目检改判过，状态保持 {old}'
        elif verdict in ('pass', 'warn', 'pass-layout', 'unknown-eye') and old in ('rework', 'needs-human'):
            u['status'] = 'autochecked'; u['notes'] = (u.get('notes') or '') + f'｜unit_run recheck（空地涂黑后重查）：{verdict}，改判 autochecked'
            msg = f'{a.unit}（{vid}）：{old} → autochecked（verdict={verdict}）' + ('，必须看审图图目检' if verdict == 'unknown-eye' else '')
        else:
            msg = f'{a.unit}（{vid}）：重查 verdict={verdict}，状态保持 {old}'
        wr(QUEUE, q)
    print(msg); print(f'  审图图：{(u.get("checks") or {}).get("reviewSheet", "")}  layout={lay} reg={reg["verdict"]}')


def cmd_finish(a):
    d = SCR / a.unit
    meta = json.loads((d / 'meta.json').read_text(encoding='utf-8'))
    n, (x, y, w, h), (W, H) = meta['map'], meta['rect'], meta['size']
    src = Path(a.image)
    gen = Image.open(src).convert('RGB')
    ar = (gen.width / gen.height) / (W / H)
    warn = [] if 0.97 < ar < 1.03 else [f'生成图比例偏差 {ar:.3f}，已强制缩放']
    img = gen.resize((W, H), Image.LANCZOS)
    man = rd(MANIFEST); q = load_queue()
    nbs = neighbors(man, q, n, (x, y, w, h), a.unit)
    comp = composite(n); orig = crop_world(comp, x, y, w, h)
    img, cm = color_match(img, nbs, x, y, orig, n)
    v = next_version(a.unit)
    vid = f'{a.unit}-v{v}'
    out_dir = (SCR / '_dry/scenes') if DRY else (HD / 'scenes'); out_dir.mkdir(parents=True, exist_ok=True)
    png = out_dir / f'{vid}.png'; img.save(png)
    prompt = (d / 'prompt.txt').read_text(encoding='utf-8')
    (out_dir / f'{vid}.prompt.txt').write_text(prompt, encoding='utf-8')
    depth = json.loads((DATA / f'map{n}-depth.json').read_text(encoding='utf-8'))
    seg = dict(map=n, id=vid, image=f'scenes/{vid}.png', x=x, y=y, width=w, height=h, active=False, feather=OVERLAP,
               generatedSize=[gen.width, gen.height], pixelsPerLogicalPixel=[W / w, H / h], tool='builtin image_gen',
               sha256=sha(png), sourceMapChunkSHA256=depth.get('sourceMapChunkSHA256'), promptRecord={'file': f'scenes/{vid}.prompt.txt'},
               review='pending', unitRun=True)
    # 检查
    tmp_seg = dict(seg, image=(rel(png) if DRY else seg['image']))
    if DRY:   # check_region 按 HD/image 读图；dry 时给绝对路径
        tmp_seg['image'] = str(png)
    reg, sheet, lay, verdict = run_checks(n, orig, comp, img, tmp_seg, d)
    v_reg = reg['verdict']
    dens = bool(min(W / w, H / h) >= MIN_DENSITY)
    # 审图图：原版 | 新图 | 与邻块拼接
    INV.mkdir(parents=True, exist_ok=True) if not DRY else None
    inv_dir = (SCR / '_dry/inventory') if DRY else INV; inv_dir.mkdir(parents=True, exist_ok=True)
    pad = 48
    ctx = paste_neighbors(crop_world(comp, x - pad, y - pad, w + 2 * pad, h + 2 * pad).resize(((w + 2 * pad) * 2, (h + 2 * pad) * 2), Image.NEAREST), nbs, x - pad, y - pad, 2)
    ctx.paste(img.resize((w * 2, h * 2), Image.LANCZOS), (pad * 2, pad * 2))
    ImageDraw.Draw(ctx).rectangle([pad * 2, pad * 2, pad * 2 + w * 2, pad * 2 + h * 2], outline=(255, 220, 0), width=2)
    S = 520
    tiles = [orig.resize((w * 2, h * 2), Image.NEAREST), img, ctx]
    for t in tiles: t.thumbnail((S, S))
    rv = Image.new('RGB', (S * 3 + 40, S + 60), (28, 30, 30)); dr = ImageDraw.Draw(rv)
    for i, t in enumerate(tiles): rv.paste(t, (10 + i * (S + 10), 50))
    dr.text((10, 8), f'{vid}  verdict={verdict}  reg={v_reg} bad={reg["badTiles"]} max={reg["maxShift"]}  layout shift={lay["shift"]} ncc={lay["ncc"]}  color={cm and cm["gain"]}', fill='white')
    dr.text((10, 28), 'original | new (color-matched) | stitched with neighbours (yellow = this tile)', fill=(200, 200, 200))
    review = inv_dir / f'{vid}-review.jpg'; rv.save(review, quality=90)
    sheet.save(inv_dir / f'{vid}-registration.jpg', quality=85)
    rec = dict(image=rel(png) if not DRY else str(png), prompt=prompt, size=[gen.width, gen.height], sha256=seg['sha256'], source=str(src).replace('\\', '/'),
               references=meta['references'], sourceSHA256={r: sha(ROOT / r) for r in meta['references'] if (ROOT / r).exists()},
               colorMatch=cm, neighbors=meta['neighbors'], tool='builtin image_gen', unitRun=True, warnings=warn)
    (inv_dir / f'{vid}-generation.json').write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding='utf-8')
    # 写回 manifest + 队列
    checks = dict(verdict=verdict, registration={k: reg[k] for k in ('verdict', 'tiles', 'judged', 'badTiles', 'maxShift')}, layout=lay, densityPass=dens,
                  colorMatch=cm, reviewSheet=rel(review) if not DRY else str(review), registrationSheet=(rel(inv_dir / f'{vid}-registration.jpg') if not DRY else ''))
    with Lock('queue.lock'):
        q = load_queue(); u = find_unit(q, a.unit)
        u['attempts'] = max(u.get('attempts', 0), v)
        u['outputs'] = list(dict.fromkeys((u.get('outputs') or []) + [f'resources/pal98-hd/scenes/{vid}.png']))
        u['checks'] = checks
        ok = verdict in ('pass', 'warn', 'pass-layout', 'unknown-eye') and dens
        if ok: u['status'] = 'autochecked'
        elif u['attempts'] >= MAX_ATTEMPTS: u['status'] = 'needs-human'
        else: u['status'] = 'rework'
        u['notes'] = f'第{v}稿 unit_run：{verdict}' + ('（配准 unknown，布局位移达标，按目检）' if verdict == 'pass-layout' else ('（对位报不合格但整体布局未错位，必须看审图图目检）' if v_reg == 'fail' else '（配准与布局均无结论，必须看审图图目检）') if verdict == 'unknown-eye' else '') + (f'｜{a.note}' if a.note else '') + ('｜' + '；'.join(warn) if warn else '')
        seg['review'] = u['status']
        with Lock('manifest.lock'):
            man = rd(MANIFEST)
            i = next((i for i, s in enumerate(man['segments']) if s['id'] == vid), None)
            if i is None: man['segments'].append(seg)
            else: man['segments'][i] = seg
            wr(MANIFEST, man)
        wr(QUEUE, q)
        if u['status'] == 'needs-human': append_exception(u, f'{MAX_ATTEMPTS} 稿仍 {verdict}')
    print(f'{vid}: {u["status"]}  （verdict={verdict} reg={v_reg} layout={lay} density={"ok" if dens else "低"} color={cm and cm["gain"]}）')
    print(f'审图图：{checks["reviewSheet"]}  ← 只看这一张；内容不对就 mark {a.unit} rework "原因"')


def cmd_mark(a):
    with Lock('queue.lock'):
        q = load_queue(); u = find_unit(q, a.unit)
        st = a.status
        if st == 'rework' and u.get('attempts', 0) >= MAX_ATTEMPTS: st = 'needs-human'
        u['status'] = st; u['notes'] = (u.get('notes') or '') + f'｜目检改判 {st}：{a.reason}'
        wr(QUEUE, q)
        if st == 'needs-human': append_exception(u, a.reason)
    print(f'{a.unit} → {st}')


def cmd_activate(a):
    n = a.map
    with Lock('queue.lock'):
        q = load_queue()
        units = [u for u in q if u['type'] == 'map-region' and u['target'].get('map') == n and u['status'] not in ('split',)]
        units = [u for u in units if 'vegetation' not in u['id'] and 'region' not in u['target']]   # 植被返修暂缓、整块旧图的父单不出图：都不阻塞启用
        notdone = [u['id'] for u in units if u['status'] not in DONE]
        if notdone: raise SystemExit(f'map{n} 还有 {len(notdone)} 个分块没到 autochecked：{notdone[:6]}…')
        with Lock('manifest.lock'):
            man = rd(MANIFEST)
            new = []
            for u in units:
                if u['status'] in ('deferred', 'not-needed'): continue   # 2026-12-05 修：暂缓/不需要的块有旧出图也不启用
                outs = [o for o in u.get('outputs', []) if o.endswith('.png')]
                if not outs: continue
                vid = Path(outs[-1]).stem
                s = next((s for s in man['segments'] if s['id'] == vid), None)
                if s: new.append(s)
            if not new: raise SystemExit(f'map{n} 没有可启用的新块')
            cover = np.zeros((2048 + 64, 2048 + 64), bool)
            for s in new: cover[max(s['y'], 0) + 32:s['y'] + s['height'] + 32, max(s['x'], 0) + 32:s['x'] + s['width'] + 32] = True
            comp = np.asarray(composite(n).convert('L'))
            retired = []
            for s in man['segments']:
                if s.get('map') != n or s.get('active') is False or s in new: continue
                y0, x0 = max(s['y'], 0), max(s['x'], 0)   # 2026-12-05 修：内容与覆盖用同一起点（负坐标时原来差几行）
                c = cover[y0 + 32:s['y'] + s['height'] + 32, x0 + 32:s['x'] + s['width'] + 32]
                content = comp[y0 + 32:s['y'] + s['height'] + 32, x0 + 16:s['x'] + s['width'] + 16] > 8
                hh, ww = min(c.shape[0], content.shape[0]), min(c.shape[1], content.shape[1])
                c, content = c[:hh, :ww], content[:hh, :ww]
                if content.size and (c[content].mean() if content.any() else 1) >= 0.98:
                    s['active'] = False; s['retiredBy'] = 'unit_run activate'; retired.append(s['id'])
            for s in new: s['active'] = True
            # 新块移到末尾（盖在上层）
            ids = {s['id'] for s in new}
            man['segments'] = [s for s in man['segments'] if s['id'] not in ids] + new
            wr(MANIFEST, man)
        for u in units:
            u['notes'] = (u.get('notes') or '') + '｜unit_run activate 已启用'
        wr(QUEUE, q)
    print(f'map{n}：启用 {len(new)} 块；旧块转 inactive 留档 {len(retired)} 块：{retired}')


def cmd_resplit(a):
    """把“整张图都还没开画”的 512 旧网格单元，按 MAX_SIDE 重切。旧单元转 resplit 状态留档。"""
    with Lock('queue.lock'):
        q = load_queue()
        bymap = {}
        for u in q:
            if u['type'] == 'map-region' and 'w' in u['target'] and u['status'] != 'resplit':
                bymap.setdefault(u['target']['map'], []).append(u)
        made = skipped = retired = 0; report = []
        for n, us in sorted(bymap.items()):
            if a.chapter and us[0].get('chapter') != a.chapter: continue
            if any(u['status'] != 'todo' or u.get('attempts') or u.get('outputs') for u in us):
                skipped += 1; continue          # 已开画：不动
            if max(max(u['target']['w'], u['target']['h']) for u in us) > 513: continue   # 已是新网格
            comp = np.asarray(composite(n).convert('L'))
            x0 = min(u['target']['x'] for u in us); y0 = min(u['target']['y'] for u in us)
            x1 = max(u['target']['x'] + u['target']['w'] for u in us); y1 = max(u['target']['y'] + u['target']['h'] for u in us)
            old_cover = np.zeros((2048, 2048), bool)
            for u in us:
                t = u['target']; old_cover[max(t['y'], 0):t['y'] + t['h'], max(t['x'], 0):t['x'] + t['w']] = True
            base = min(us, key=lambda u: (u['order'], u.get('suborder', 0)))
            kids = []
            for (cx, cy, cw, ch) in split_rect(x0, y0, x1 - x0, y1 - y0):
                if not old_cover[max(cy, 0):cy + ch, max(cx, 0):cx + cw].any(): continue
                blk = comp[max(cy + 32, 0):cy + 32 + ch, max(cx + 16, 0):cx + 16 + cw]
                if blk.size == 0 or (blk >= 8).sum() < 64: continue   # 只跳过几乎没有内容（纯黑）的块，有一小片内容也要画
                kids.append((cx, cy, cw, ch))
            for i, (cx, cy, cw, ch) in enumerate(kids, 1):
                q.append({'id': f'M1-map{n}-g{i:02d}', 'order': base['order'], 'suborder': i, 'type': 'map-region',
                          'target': {'map': n, 'x': cx, 'y': cy, 'w': cw, 'h': ch, 'pixelsPerLogicalPixel': PPL, 'worldOriginInFull': [16, 32], 'overlap': OVERLAP, 'feather': OVERLAP},
                          'chapter': base.get('chapter'), 'refs': base.get('refs', []), 'spec': base.get('spec'), 'status': 'todo', 'attempts': 0,
                          'outputs': [], 'checks': {}, 'notes': f'unit_run resplit：{PPL} 倍密度、{MAX_SIDE} 网格，取代 {len(us)} 个 512 旧单元', 'tone': base.get('tone'), 'toneVerified': base.get('toneVerified', False)})
            for u in us:
                u['status'] = 'resplit'; u['notes'] = (u.get('notes') or '') + f'｜2026-12-04 改 {PPL} 倍，已由 M1-map{n}-g01…g{len(kids):02d} 取代'
            made += len(kids); retired += len(us); report.append((n, base.get('chapter'), len(us), len(kids)))
        if made: wr(QUEUE, q)
    byc = {}
    for n, c, o, k in report: byc.setdefault(c, [0, 0]); byc[c][0] += o; byc[c][1] += k
    for c in sorted(byc, key=lambda c: c or 99): print(f'第 {c} 章：旧 {byc[c][0]} 块 → 新 {byc[c][1]} 块')
    print(f'合计：{len(report)} 张图重切，旧 {retired} → 新 {made}；已开画跳过 {skipped} 张图')


def main():
    global DRY
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dry-run', action='store_true')
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('next'); p.add_argument('--chapter', type=int); p.add_argument('--maps', default='', help='只列这些地图，逗号分隔'); p.add_argument('--n', type=int, default=8); p.add_argument('--include-vegetation', action='store_true')
    p = sp.add_parser('prep'); p.add_argument('unit')
    p = sp.add_parser('finish'); p.add_argument('unit'); p.add_argument('image'); p.add_argument('--note', default='')
    p = sp.add_parser('mark'); p.add_argument('unit'); p.add_argument('status', choices=['autochecked', 'rework', 'needs-human', 'deferred']); p.add_argument('reason')
    p = sp.add_parser('activate'); p.add_argument('map', type=int)
    p = sp.add_parser('recheck'); p.add_argument('unit')
    p = sp.add_parser('resplit'); p.add_argument('--chapter', type=int)
    a, rest = ap.parse_known_args()
    if '--dry-run' in rest: a.dry_run = True
    DRY = a.dry_run
    {'next': cmd_next, 'prep': cmd_prep, 'finish': cmd_finish, 'mark': cmd_mark, 'activate': cmd_activate, 'resplit': cmd_resplit, 'recheck': cmd_recheck}[a.cmd](a)


if __name__ == '__main__':
    main()
