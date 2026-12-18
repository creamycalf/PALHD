"""人物/物件精灵帧自动筛查（只读）：把高清帧按 manifest 的显示规则放进原逻辑格，与原版帧对比，只列出异常帧。

检查项（逻辑像素）：
  height  高清不透明区高度 / 原版不透明区高度 偏离 1 超过 15%          （头身/比例走样）
  foot    高清脚底(不透明区下沿) 与原版相差 > 2（原版自带的脚下暗色阴影已排除）（落地错位、悬空）
  jitter  同组各帧高度相对组中位数偏离 > 10%（仅人形行走组）             （切帧跳变）
  color   主色与组内中位数相差 > 0.14（RGB 0-1 距离，仅人形行走组）       （同一人物配色不一致）
  facing  高清轮廓与“左右翻转的原版”更像（差值 > 0.15）                  （朝向反了）
输出：pal-25d/data/sprites/mgo-{chunk}.json、mgo-{chunk}.jpg（上排原版 ×4，下排高清，异常帧红框+标签）、summary.json
用法：py -3.11 pal-25d/tools/check_sprites.py --chunk 2 13 19    或    --all
      --kind f   查主角战斗帧（f:*，F0=李逍遥、F1=灵儿、F2=月如…）；--kind abc 查小怪/Boss 战斗帧。默认 mgo（地图/剧情帧）。
      战斗帧：动作姿势本来就高低不一，不查 jitter；主角战斗组仍查 color（同一人配色一致）。
      输出文件名 <kind>-<chunk>.json/.jpg（mgo 沿用 mgo-<chunk>）。
"""
from pathlib import Path
import json, argparse
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
HD = ROOT / 'resources/pal98-hd'
CAT = ROOT / 'resources/pal98-catalog'
OUT = ROOT / 'pal-25d/data/sprites'
SC = 4  # 联系表放大倍数


def load_assets():
    m = json.loads((HD / 'manifest.json').read_text(encoding='utf-8'))
    for p in m.get('packs', []):
        m['assets'].update(json.loads((HD / p).read_text(encoding='utf-8'))['assets'])
    return m['assets']


def load_orig(kind='mgo'):
    m = json.loads((CAT / f'{kind}/manifest.json').read_text(encoding='utf-8'))
    frames = {}
    for slot in m['assets']:
        frames[slot['chunk']] = (slot['atlas'], slot['frames'])
    return frames


_img = {}
def image(path):
    if path not in _img: _img[path] = Image.open(path).convert('RGBA')
    return _img[path]


def hd_frame(a):
    """按 app/hd-assets.mjs 的 draw 规则（spriteBounds、fit=contain 贴底居中、flipX）把高清帧放进逻辑格，返回放大 SC 倍的 RGBA 图。
    已用浏览器里正式 HDAssets.draw 对 mgo:2 帧 0/4/7/10 核对过上下沿。"""
    lw, lh = a['logicalSize']
    im = image(HD / a['image'])
    sx, sy, sw, sh = a['sourceRect']
    # manifest 的 sourceRect 以原图像素为单位；部分资产登记的是缩放前尺寸，按图像实际大小截取
    crop = im.crop((sx, sy, sx + sw, sy + sh))
    bx, by, bw, bh = a.get('spriteBounds') or [0, 0, lw, lh]
    if a.get('fit') == 'contain':
        l, t, r, b = a.get('fitInsets') or [0, 0, 0, 0]
        fw, fh = bw - l - r, bh - t - b; s = min(fw / sw, fh / sh)
        dw, dh = sw * s, sh * s; bx, by, bw, bh = bx + l + (fw - dw) / 2, by + t + fh - dh, dw, dh   # 与 app/hd-assets.mjs 相同：水平居中、贴底
    if a.get('flipX'): crop = crop.transpose(Image.FLIP_LEFT_RIGHT)   # 与正式绘制相同的镜像
    big = Image.new('RGBA', (lw * SC, lh * SC), (0, 0, 0, 0))
    big.alpha_composite(crop.resize((max(1, round(bw * SC)), max(1, round(bh * SC))), Image.LANCZOS), (round(bx * SC), round(by * SC)))
    return big


def opaque_stats(arr_rgba, scale, drop_shadow=False):
    a = arr_rgba[..., 3] > 96
    if not a.any(): return None
    if drop_shadow:  # 原版精灵脚下自带暗色抖点阴影：排除下部 35% 内的近黑像素
        ys0 = np.nonzero(a)[0]; cut = ys0.max() - (ys0.max() - ys0.min()) * 0.35
        dark = arr_rgba[..., :3].max(axis=2) < 64
        rows = np.arange(a.shape[0])[:, None] >= cut
        a = a & ~(dark & rows)
        if not a.any(): return None
    ys, xs = np.nonzero(a)
    rgb = arr_rgba[..., :3][a].astype(np.float64) / 255
    return dict(top=ys.min() / scale, bottom=(ys.max() + 1) / scale, left=xs.min() / scale, right=(xs.max() + 1) / scale,
                h=(ys.max() + 1 - ys.min()) / scale, color=np.median(rgb, axis=0), mask=a)


def silhouette(mask, size):
    return np.array(Image.fromarray((mask * 255).astype(np.uint8)).resize(size, Image.BILINEAR)).astype(np.float64) / 255


def corr(a, b):
    a = a - a.mean(); b = b - b.mean(); d = np.sqrt((a * a).sum() * (b * b).sum()); return float((a * b).sum() / d) if d else 0.0


def check_chunk(chunk, assets, orig, kind='mgo'):
    keys = sorted([k for k in assets if k.startswith(f'{kind}:{chunk}:')], key=lambda k: int(k.split(':')[2]))
    if not keys or chunk not in orig: return None
    atlas, oframes = orig[chunk]; atl = image(CAT / atlas); ofmap = {f['frame']: f for f in oframes}
    rows = []
    for k in keys:
        fr = int(k.split(':')[2]); a = assets[k]; o = ofmap.get(fr)
        if not o or 'logicalSize' not in a or 'sourceRect' not in a: continue
        try: big = hd_frame(a)
        except Exception as e: rows.append(dict(frame=fr, error=str(e))); continue
        lw, lh = a['logicalSize']
        # 原版帧放进同一逻辑格：按锚点对齐（原版 anchor 对应 manifest anchor）
        ox, oy, ow, oh = o['rect']; ocrop = atl.crop((ox, oy, ox + ow, oy + oh))
        oax, oay = o.get('anchor', [ow / 2, oh]); hax, hay = a.get('anchor', [lw / 2, lh])
        ocell = Image.new('RGBA', (lw, lh), (0, 0, 0, 0)); ocell.alpha_composite(ocrop, (round(hax - oax), round(hay - oay)))
        hs, os_ = opaque_stats(np.array(big), SC), opaque_stats(np.array(ocell), 1, drop_shadow=True)
        if not hs or not os_: rows.append(dict(frame=fr, error='empty')); continue
        hm, om = silhouette(hs['mask'], (lw, lh)), os_['mask'].astype(np.float64)
        rows.append(dict(frame=fr, image=a['image'], hdH=round(hs['h'], 1), origH=round(os_['h'], 1), heightRatio=round(hs['h'] / os_['h'], 3),
                         footDelta=round(hs['bottom'] - os_['bottom'], 1), color=hs['color'].round(3).tolist(),
                         facingSame=round(corr(hm, om), 3), facingFlipped=round(corr(hm, om[:, ::-1]), 3), _big=big, _orig=ocell))
    good = [r for r in rows if 'error' not in r]
    if not good: return dict(chunk=chunk, frames=len(rows), flagged=[], errors=[r for r in rows if 'error' in r])
    medH = float(np.median([r['hdH'] for r in good])); medC = np.median([r['color'] for r in good], axis=0)
    # 只有人形行走组才检查帧间跳变/配色（门、宝箱、特效等物件动画本来就会忽大忽小）
    humanoid = kind == 'mgo' and len(good) in (12, 16) and 36 <= float(np.median([r['origH'] for r in good])) <= 60
    same_person = humanoid or kind == 'f'   # 主角战斗组：同一人，查配色
    for r in good:
        f = []
        if abs(r['heightRatio'] - 1) > 0.15: f.append('height')
        if abs(r['footDelta']) > 2: f.append('foot')
        if humanoid and abs(r['hdH'] / medH - 1) > 0.10: f.append('jitter')
        if same_person and float(np.linalg.norm(np.array(r['color']) - medC)) > 0.14: f.append('color')
        if r['facingFlipped'] - r['facingSame'] > 0.15: f.append('facing')
        r['flags'] = f
    # 联系表
    cw = max(r['_big'].width for r in good); ch = max(r['_big'].height for r in good)
    sheet = Image.new('RGB', (len(good) * (cw + 6) + 6, ch * 2 + 40), (36, 40, 38)); d = ImageDraw.Draw(sheet)
    for i, r in enumerate(good):
        x = 6 + i * (cw + 6)
        fw, fh = r['_big'].size
        bg = Image.new('RGBA', (fw, fh), (70, 76, 72, 255))
        sheet.paste(Image.alpha_composite(bg, r['_orig'].resize((fw, fh), Image.NEAREST)).convert('RGB'), (x, 20 + ch - fh))
        sheet.paste(Image.alpha_composite(bg, r['_big']).convert('RGB'), (x, 24 + ch + ch - fh))
        if r['flags']:
            d.rectangle([x - 2, 18, x + cw + 1, 26 + ch * 2], outline=(255, 60, 60), width=2)
            d.text((x, 26 + ch * 2), ','.join(r['flags'])[:14], fill=(255, 120, 120))
        d.text((x, 4), str(r['frame']), fill=(220, 220, 220))
    OUT.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT / f'{kind}-{chunk}.jpg', quality=88)
    for r in good: r.pop('_big'); r.pop('_orig')
    flagged = [r for r in good if r['flags']]
    res = dict(kind=kind, chunk=chunk, humanoid=humanoid, frames=len(good), medianHeight=round(medH, 1), flagged=flagged, sheet=f'pal-25d/data/sprites/{kind}-{chunk}.jpg',
               errors=[r for r in rows if 'error' in r])
    (OUT / f'{kind}-{chunk}.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    return res


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--chunk', type=int, nargs='*', default=[]); ap.add_argument('--all', action='store_true'); ap.add_argument('--kind', choices=['mgo', 'f', 'abc'], default='mgo')
    a = ap.parse_args()
    assets, orig = load_assets(), load_orig(a.kind)
    chunks = sorted({int(k.split(':')[1]) for k in assets if k.startswith(a.kind + ':')}) if a.all else a.chunk
    summary = []
    for c in chunks:
        r = check_chunk(c, assets, orig, a.kind)
        if not r: continue
        kinds = {}
        for f in r['flagged']:
            for t in f['flags']: kinds[t] = kinds.get(t, 0) + 1
        summary.append(dict(chunk=c, frames=r['frames'], flaggedFrames=len(r['flagged']), kinds=kinds, sheet=r.get('sheet')))
        print(f"{a.kind} {c:>4}: {r['frames']:>3} 帧，异常 {len(r['flagged']):>3}  {kinds}")
    if a.all:
        (OUT / ('summary.json' if a.kind == 'mgo' else f'summary-{a.kind}.json')).write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf-8')
