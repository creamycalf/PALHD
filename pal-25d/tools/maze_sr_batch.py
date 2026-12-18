"""全部迷宫“路锁原版 + 超分底图”批处理（Claude 2026-12-05）。

  py -3.11 pal-25d/tools/maze_sr_batch.py build [--maps 40,76]   超分 + 切块，写 resources/pal98-hd/scenes/maze-sr/ 和 plan/inventory/maze-sr/
  py -3.11 pal-25d/tools/maze_sr_batch.py register [--maps ...]  拿锁写 manifest（新块启用、旧块留档）和 M1 队列（未完成单元转 deferred）
名单：pal-25d/data/maze-families.json。超分工具在仓库外（--exe），离线运行，不占生图额度。
"""
from pathlib import Path
import sys, json, argparse, subprocess, tempfile, time, hashlib
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'pal-25d/tools')); sys.path.insert(0, str(ROOT / 'tools/hd-reference'))
import unit_run as U  # noqa: E402  只用它的锁、读写、路径
import extract as X  # noqa: E402

FAM = json.loads((ROOT / 'pal-25d/data/maze-families.json').read_text(encoding='utf-8'))
OUT = U.HD / 'scenes/maze-sr'
LOG = ROOT / 'plan/inventory/maze-sr'
D = 2.5            # 像素密度（美术规格）
T = 512            # 切块边长（逻辑像素）
EXE = 'F:/aiworkspace/tools/realesrgan/realesrgan-ncnn-vulkan.exe'
MODEL = 'realesrgan-x4plus-anime'


def all_maps():
    return [(m, k) for k, f in FAM['families'].items() for m in f['maps']]


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def build(n, fam):
    comp = Image.open(ROOT / f'resources/pal98-reference/map-{n}-composite-full.png').convert('RGB').crop((16, 32, 2064, 2080))
    lum = np.asarray(comp).astype(np.float32).mean(2)
    ys, xs = np.nonzero(lum > 6)
    x0, y0 = (max(int(xs.min()) - 8, 0) // 8) * 8, (max(int(ys.min()) - 8, 0) // 8) * 8
    x1, y1 = min(int(xs.max()) + 9, 2048), min(int(ys.max()) + 9, 2048)
    tmp = Path(tempfile.mkdtemp(prefix=f'mazesr{n}-'))
    src, dst = tmp / 'in.png', tmp / 'out.png'
    comp.crop((x0, y0, x1, y1)).save(src)
    t = time.time()
    r = subprocess.run([EXE, '-i', str(src), '-o', str(dst), '-n', MODEL, '-s', '4', '-t', '256', '-f', 'png'], capture_output=True, text=True)
    if r.returncode != 0 or not dst.exists(): raise RuntimeError(f'map{n} 超分失败 rc={r.returncode} {r.stderr[-500:]}')
    secs = round(time.time() - t, 1)
    W, H = round((x1 - x0) * D), round((y1 - y0) * D)
    sr = np.asarray(Image.open(dst).convert('RGB').resize((W, H), Image.LANCZOS)).astype(np.float32)
    # 原版大片纯黑处强制纯黑（彩色深渊不受影响）
    void = Image.fromarray(((lum < 10) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
    vd = np.asarray(void.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(0.6)).resize((W, H), Image.BILINEAR)).astype(np.float32)[..., None] / 255
    sr = sr * (1 - vd)
    # 轮廓核对（逻辑尺度）
    small = np.asarray(Image.fromarray(np.clip(sr, 0, 255).astype(np.uint8)).resize((x1 - x0, y1 - y0), Image.BILINEAR)).astype(np.float32).mean(2) > 10
    edge_diff = float((small != (lum[y0:y1, x0:x1] > 10)).mean())
    # 切块：512 逻辑像素网格（对齐到 x0,y0），全黑块不出
    OUT.mkdir(parents=True, exist_ok=True)
    tiles = []
    for ty in range(y0, y1, T):
        for tx in range(x0, x1, T):
            w, h = min(T, x1 - tx), min(T, y1 - ty)
            if (lum[ty:ty + h, tx:tx + w] > 6).mean() < 0.002: continue
            px0, py0 = round((tx - x0) * D), round((ty - y0) * D)
            px1, py1 = round((tx - x0 + w) * D), round((ty - y0 + h) * D)
            tid = f'M1-map{n}-sr-{(ty - y0) // T:02d}{(tx - x0) // T:02d}'
            p = OUT / f'{tid}.png'
            Image.fromarray(np.clip(sr[py0:py1, px0:px1], 0, 255).astype(np.uint8)).save(p, optimize=True)
            tiles.append(dict(id=tid, image=f'scenes/maze-sr/{tid}.png', x=tx, y=ty, width=w, height=h, size=[px1 - px0, py1 - py0], sha256=sha(p)))
    LOG.mkdir(parents=True, exist_ok=True)
    mapsha = hashlib.sha256(X.chunk((X.SRC / 'map.mkf').read_bytes(), n)).hexdigest()
    rec = dict(map=n, family=fam, model=MODEL, scale='x4 -> 2.5', seconds=secs, crop=[x0, y0, x1, y1], edgeDiff=round(edge_diff, 4),
               sourceMapChunkSHA256=mapsha, sourceComposite=f'resources/pal98-reference/map-{n}-composite-full.png',
               sourceCompositeSHA256=sha(ROOT / f'resources/pal98-reference/map-{n}-composite-full.png'), tiles=tiles, builtAt=time.strftime('%Y-%m-%d %H:%M'))
    (LOG / f'map{n}.json').write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding='utf-8')
    # 审图缩略图
    th = Image.fromarray(np.clip(sr, 0, 255).astype(np.uint8)); th.thumbnail((900, 900)); th.save(LOG / f'map{n}-preview.jpg', quality=85)
    return rec


def register(maps):
    recs = [json.loads((LOG / f'map{n}.json').read_text(encoding='utf-8')) for n, _ in maps if (LOG / f'map{n}.json').exists()]
    mapset = {r['map'] for r in recs}
    note = '改用超分底图（路锁原版，Claude 2026-12-05；见 pal-25d/docs/DESIGN_全部迷宫超分底图上线_2026-12-05.md）'
    with U.Lock('queue.lock'):
        q = U.load_queue(); deferred = 0
        for u in q:
            if u['type'] != 'map-region' or u['target'].get('map') not in mapset: continue
            if note in (u.get('notes') or ''): continue
            if u['status'] not in ('resplit', 'split', 'deferred', 'not-needed'):
                u['statusBeforeSuperRes'] = u['status']; u['status'] = 'deferred'; deferred += 1
            u['notes'] = (u.get('notes') or '') + '｜' + note
        with U.Lock('manifest.lock'):
            man = U.rd(U.MANIFEST); retired = 0
            ids = {t['id'] for r in recs for t in r['tiles']}
            man['segments'] = [s for s in man['segments'] if s['id'] not in ids]
            for s in man['segments']:
                if s.get('map') in mapset and s.get('active') is not False:
                    s['active'] = False; s['retiredBy'] = 'maze_sr_batch（迷宫改用超分底图）'; retired += 1
            for r in recs:
                for t in r['tiles']:
                    man['segments'].append(dict(map=r['map'], id=t['id'], image=t['image'], x=t['x'], y=t['y'], width=t['width'], height=t['height'],
                                                active=True, feather=0, generatedSize=t['size'], pixelsPerLogicalPixel=[D, D],
                                                tool=f'realesrgan-ncnn-vulkan {r["model"]} x4 -> {D}（原版整图超分，不重画）', sha256=t['sha256'],
                                                sourceMapChunkSHA256=r['sourceMapChunkSHA256'], review='autochecked', superRes=True, mazeFamily=r['family']))
            U.wr(U.MANIFEST, man)
        U.wr(U.QUEUE, q)
    print(json.dumps({'maps': len(recs), 'tiles': len(ids), 'retiredSegments': retired, 'deferredUnits': deferred}, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['build', 'register']); ap.add_argument('--maps', default='')
    a = ap.parse_args()
    maps = all_maps()
    if a.maps: want = {int(v) for v in a.maps.split(',')}; maps = [m for m in maps if m[0] in want]
    if a.cmd == 'register': return register(maps)
    for i, (n, fam) in enumerate(maps):
        if (LOG / f'map{n}.json').exists(): print(f'[{i + 1}/{len(maps)}] map{n} 已有，跳过', flush=True); continue
        try:
            r = build(n, fam)
            print(f'[{i + 1}/{len(maps)}] map{n} {fam} {r["seconds"]}s tiles={len(r["tiles"])} edgeDiff={r["edgeDiff"]}', flush=True)
        except Exception as e:
            print(f'[{i + 1}/{len(maps)}] map{n} 失败：{e}', flush=True)


if __name__ == '__main__':
    main()
