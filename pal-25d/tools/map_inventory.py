"""全地图清单（给 P0 生成 M1 队列用；只读）。

读取原版 SSS.MKF 场景表（chunk1：地图号/进入脚本/传送脚本/事件起始索引）、高清 scenes/manifest.json、
原版参考图（resources/pal98-reference/map-N-*），按“首次使用该地图的场景编号”排序（≈原剧情顺序），列出：
  使用该地图的场景、事件数、启用分块数、高清覆盖率（覆盖原版非黑区域的比例）、像素密度最小/最大、室内/室外、建议状态。
建议状态：todo（无分块）/ partial（覆盖率 < 0.9）/ lowres（最终画面可见部分像素密度的 10% 分位 < 2.5，走超分辨率评估，不重画）/ integrated（待配准检查）/ unused（无场景使用）。
输出：plan/inventory/maps.json、plan/inventory/maps.md
用法：py -3.11 pal-25d/tools/map_inventory.py
"""
from pathlib import Path
import json, struct, sys
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/hd-reference'))
import extract as X  # 只读复用 MKF 读取

REF = ROOT / 'resources/pal98-reference'
OUT = ROOT / 'plan/inventory'


def main():
    b = (X.SRC / 'sss.mkf').read_bytes(); sc = X.chunk(b, 1); ev = X.chunk(b, 0)
    scenes = [struct.unpack_from('<4H', sc, i * 8) for i in range(len(sc) // 8)]
    man = json.loads((ROOT / 'resources/pal98-hd/scenes/manifest.json').read_text(encoding='utf-8'))
    regions = {}
    for r in man['segments']:
        if r.get('active') is not False: regions.setdefault(r['map'], []).append(r)
    maps = sorted(int(p.stem.split('-')[1]) for p in REF.glob('map-*-collision.json'))
    rows = []
    for m in maps:
        used = [i for i, s in enumerate(scenes) if s[0] == m]
        nev = sum((scenes[i + 1][3] if i + 1 < len(scenes) else len(ev) // 32) - scenes[i][3] for i in used)
        comp = np.array(Image.open(REF / f'map-{m}-composite-full.png').convert('L').crop((16, 32, 2064, 2080)))
        content = comp > 6
        black = 1 - float(content.mean())
        regs = regions.get(m, [])
        cov = np.zeros_like(content)
        top = np.zeros(content.shape, np.float32)   # 最终画面里露在最上层的分块的像素密度（manifest 顺序，后者覆盖前者）
        dens = []
        for r in regs:
            x0, y0 = max(r['x'], 0), max(r['y'], 0)
            cov[y0:r['y'] + r['height'], x0:r['x'] + r['width']] = True
            p = r.get('pixelsPerLogicalPixel')
            d = min(p) if p else (min(r['generatedSize'][0] / r['width'], r['generatedSize'][1] / r['height']) if r.get('generatedSize') else 0)
            dens.append(d); top[y0:r['y'] + r['height'], x0:r['x'] + r['width']] = d
        coverage = float((cov & content).sum() / max(content.sum(), 1))
        vis = top[content & cov]
        dmin = round(float(np.percentile(vis, 10)), 2) if vis.size else None   # 可见部分密度的 10% 分位
        if not used: status = 'unused'
        elif not regs: status = 'todo'
        elif coverage < 0.9: status = 'partial'
        elif dmin is not None and dmin < 2.5: status = 'lowres'
        else: status = 'integrated'
        rows.append(dict(map=m, firstScene=used[0] if used else None, scenes=used, events=nev, regions=len(regs),
                         coverage=round(coverage, 3), densityVisibleP10=dmin, densityMax=round(max(dens), 2) if dens else None,
                         place='indoor' if black > 0.30 else 'outdoor', status=status))
    rows.sort(key=lambda r: (r['firstScene'] is None, r['firstScene'] if r['firstScene'] is not None else 0, r['map']))
    for i, r in enumerate(rows): r['order'] = (i + 1) * 10
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {k: sum(1 for r in rows if r['status'] == k) for k in ('todo', 'partial', 'lowres', 'integrated', 'unused')}
    (OUT / 'maps.json').write_text(json.dumps(dict(source='sss.mkf chunk1 场景表 + scenes/manifest.json + pal98-reference', summary=summary, maps=rows),
                                              ensure_ascii=False, indent=1), encoding='utf-8')
    lines = ['# 全地图清单（按首次使用场景排序 ≈ 原剧情顺序）', '', f'汇总：{summary}', '',
             '| 顺序 | 地图 | 首场景 | 场景数 | 事件 | 室内外 | 分块 | 覆盖率 | 可见密度P10 | 建议状态 |', '|---|---|---|---|---|---|---|---|---|---|']
    for r in rows:
        lines.append(f"| {r['order']} | {r['map']} | {r['firstScene']} | {len(r['scenes'])} | {r['events']} | {r['place']} | {r['regions']} | {r['coverage']} | {r['densityVisibleP10']} | {r['status']} |")
    (OUT / 'maps.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
