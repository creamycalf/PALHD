"""批量联系表：把多个单元的对照图拼成少量总图，供 Codex 做 AI 自审（一批只看一张，节省上下文）。只读。

地图分块：每格 = 原版裁切 | 高清（同尺寸缩略），标注 区域id、配准结论（来自 check_region 的结果，若有）。
人物精灵：每行 = check_sprites 生成的“上原版/下高清”对照条（缩放到页宽），标注 mgo 编号与异常帧数。
每页长边 <= 1600 像素；地图每页最多 12 格，人物每页最多 6 行。

用法：
  py -3.11 pal-25d/tools/batch_sheet.py --map 1                 # 地图 1 全部启用分块
  py -3.11 pal-25d/tools/batch_sheet.py --map 1 --ids a b c     # 只拼指定区域
  py -3.11 pal-25d/tools/batch_sheet.py --mgo 2 13 19           # 人物（需先跑 check_sprites.py）
  py -3.11 pal-25d/tools/batch_sheet.py --f 0 2                  # 主角战斗帧（需先跑 check_sprites.py --kind f）；--abc 同理
输出：pal-25d/data/batch/<名称>-p<页>.jpg，并打印每页包含的单元列表。
"""
from pathlib import Path
import json, argparse
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
HD = ROOT / 'resources/pal98-hd'
REF = ROOT / 'resources/pal98-reference'
DATA = ROOT / 'pal-25d/data'
OUT = DATA / 'batch'
PAGE_W = 1600
try: FONT = ImageFont.truetype('msyh.ttc', 14)   # 中文标注（Windows 微软雅黑）；没有就用默认字体
except OSError: FONT = None


def region_pages(index, ids=None, per_page=12):
    man = json.loads((HD / 'scenes/manifest.json').read_text(encoding='utf-8'))
    regs = [r for r in man['segments'] if r.get('map') == index and r.get('active') is not False and (not ids or r['id'] in ids)]
    verdict = {}
    chk = DATA / f'check/map{index}-regions.json'
    if chk.exists():
        for r in json.loads(chk.read_text(encoding='utf-8'))['regions']:
            verdict[r['id']] = f"{r['verdict']} {r['badTiles']}/{r['judged']} max{r['maxShift']}"
    comp = Image.open(REF / f'map-{index}-composite-full.png').convert('RGB')
    cols, cw = 3, PAGE_W // 3              # 每格宽约 533：原版 | 高清 各约 260
    pages, names = [], []
    for start in range(0, len(regs), per_page):
        chunk = regs[start:start + per_page]
        rows = (len(chunk) + cols - 1) // cols
        half = (cw - 14) // 2
        ch = half + 24
        sheet = Image.new('RGB', (PAGE_W, rows * ch + 6), (26, 30, 28)); d = ImageDraw.Draw(sheet)
        for i, r in enumerate(chunk):
            x0, y0 = (i % cols) * cw + 4, (i // cols) * ch + 4
            x, y, w, h = r['x'], r['y'], r['width'], r['height']
            s = half / max(w, h)
            sz = (max(1, int(w * s)), max(1, int(h * s)))
            ref = comp.crop((x + 16, y + 32, x + 16 + w, y + 32 + h)).resize(sz, Image.NEAREST)
            hd = Image.open(HD / r['image']).convert('RGB').resize(sz, Image.LANCZOS)
            sheet.paste(ref, (x0, y0 + 20)); sheet.paste(hd, (x0 + half + 6, y0 + 20))
            v = verdict.get(r['id'], '未跑配准')
            col = (255, 120, 110) if v.startswith('fail') else ((255, 210, 110) if v.startswith('warn') else (200, 230, 200))
            d.text((x0, y0 + 4), f"{start + i + 1}. {r['id']}  [{v}]", fill=col, font=FONT)
        pages.append(sheet); names.append([r['id'] for r in chunk])
    return pages, names


def sprite_pages(chunks, per_page=6, kind='mgo'):
    pages, names = [], []
    for start in range(0, len(chunks), per_page):
        part = chunks[start:start + per_page]
        strips = []
        for c in part:
            p = DATA / f'sprites/{kind}-{c}.jpg'
            if not p.exists(): continue
            im = Image.open(p).convert('RGB')
            if im.width > PAGE_W - 8: im = im.resize((PAGE_W - 8, int(im.height * (PAGE_W - 8) / im.width)))
            info = json.loads((DATA / f'sprites/{kind}-{c}.json').read_text(encoding='utf-8'))
            strips.append((c, im, len(info['flagged']), info['frames']))
        if not strips: continue
        H = sum(im.height + 22 for _, im, _, _ in strips) + 6
        sheet = Image.new('RGB', (PAGE_W, H), (26, 30, 28)); d = ImageDraw.Draw(sheet); y = 4
        for c, im, nf, fr in strips:
            d.text((6, y + 3), f"{kind} {c}  异常 {nf}/{fr} 帧（上原版 下高清；红框=脚本标出的异常帧）", fill=(255, 150, 140) if nf else (200, 230, 200), font=FONT)
            sheet.paste(im, (4, y + 20)); y += im.height + 22
        pages.append(sheet); names.append([f'{kind}{c}' for c, *_ in strips])
    return pages, names


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--map', type=int); ap.add_argument('--ids', nargs='*'); ap.add_argument('--mgo', type=int, nargs='*'); ap.add_argument('--f', type=int, nargs='*'); ap.add_argument('--abc', type=int, nargs='*')
    ap.add_argument('--name')
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.map is not None:
        pages, names = region_pages(a.map, a.ids); base = a.name or f'map{a.map}'
    else:
        kind = 'f' if a.f else ('abc' if a.abc else 'mgo'); ch = a.f or a.abc or a.mgo or []
        pages, names = sprite_pages(ch, kind=kind); base = a.name or f'{kind}-' + '-'.join(map(str, ch[:4]))
    for i, (pg, nm) in enumerate(zip(pages, names), 1):
        if max(pg.size) > PAGE_W:
            s = PAGE_W / max(pg.size); pg = pg.resize((int(pg.width * s), int(pg.height * s)))
        path = OUT / f'{base}-p{i}.jpg'; pg.save(path, quality=85)
        print(f'{path.relative_to(ROOT)}  {pg.size[0]}x{pg.size[1]}  {nm}')
