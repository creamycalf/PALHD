"""从原版 map.mkf 自动烘焙每像素“落地线”深度（只读原数据，不手修）。

规则与原引擎 scene.c:164 一致：格子 (dy,dh) 高度 H>0 时，其落地线 baseY=(dy+H)*16+dh*8。
地面像素 baseY = 像素自身 y。输出世界坐标（原 320x200 引擎像素），尺寸 2048x2048。

输出：
  data/map{N}-depth.png  RGBA: R,G = baseY 16位(高,低)，B = 255 表示“有高度的物体像素”，A=255
  data/map{N}-depth.json 元信息
用法：py -3.11 pal-25d/tools/bake_depth.py --map 1
"""
from pathlib import Path
import sys, json, argparse, hashlib, struct
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/hd-reference'))
import extract as X  # 只读复用 YJ2 解码与瓦片 RLE 解码，不修改原文件
import numpy as np

OUT = ROOT / 'pal-25d/data'
W = H = 2048


def bake(index):
    mb = (X.SRC / 'map.mkf').read_bytes(); gb = (X.SRC / 'gop.mkf').read_bytes()
    raw = X.chunk(mb, index); tiles = X.yj2(raw); sprite = X.chunk(gb, index)
    gray = [(i, i, i) for i in range(256)]
    alpha, pix = {}, {}
    for i in range(X.u16(sprite) - 1):
        t = X.tile(sprite, i, gray)
        if t is not None:
            arr = np.array(t); alpha[i] = arr[:, :, 3] > 0; pix[i] = arr[:, :, 0]  # 灰度调色板：R 通道即调色板索引

    def cell(layer, x, y, h):
        if not (0 <= x < 64 and 0 <= y < 128): return None, 0
        d = X.u32(tiles, ((y * 64 + x) * 2 + h) * 4); dd = d >> (16 * layer)
        return ((dd & 255) | ((dd >> 4) & 256)) - layer, ((d >> (16 if layer else 0)) >> 8) & 0xF

    def ground_ref(x, y, h):
        """物件格常是美术在一张地面格上画出来的：取相邻“无高度”底层格里最常见的那张作参照。"""
        nb = [(x - 1, y, h), (x + 1, y, h), (x, y - 1, h), (x, y + 1, h)]
        nb += [(x - 1, y - 1, 1), (x, y - 1, 1), (x - 1, y, 1), (x, y, 1)] if h == 0 else [(x, y, 0), (x + 1, y, 0), (x, y + 1, 0), (x + 1, y + 1, 0)]
        ids = [cell(0, *p) for p in nb]; ids = [t for t, ht in ids if t in pix and ht == 0]
        return max(set(ids), key=ids.count) if ids else None
    refined = 0
    base = np.tile(np.arange(H, dtype=np.int32)[:, None], (1, W))  # 默认：地面
    obj = np.zeros((H, W), bool)
    for layer in range(2):
        for y in range(128):
            for h in range(2):
                for x in range(64):
                    d = X.u32(tiles, ((y * 64 + x) * 2 + h) * 4)
                    dd = d >> (16 * layer)
                    tid = ((dd & 255) | ((dd >> 4) & 256)) - layer
                    a = alpha.get(tid)
                    if a is None:
                        continue
                    ht = ((d >> (16 if layer else 0)) >> 8) & 0xF
                    ox, oy = x * 32 + h * 16 - 16, y * 16 + h * 8 - 8  # 与 PAL_MapBlitToSurface 相同
                    th, tw = a.shape
                    x0, y0 = max(ox, 0), max(oy, 0); x1, y1 = min(ox + tw, W), min(oy + th, H)
                    if x1 <= x0 or y1 <= y0:
                        continue
                    m = a[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
                    sub_b = base[y0:y1, x0:x1]; sub_o = obj[y0:y1, x0:x1]
                    if ht > 0:
                        # 物件格里与参照地面格逐像素相同（同一调色板索引）的部分其实是地面：不挡人、按地面打光
                        ref = ground_ref(x, y, h) if layer == 0 else (lambda t: t[0] if t[0] in pix and t[1] == 0 else None)(cell(0, x, y, h))
                        same = np.zeros_like(m)
                        if ref is not None and pix[ref].shape == pix[tid].shape:
                            same = ((pix[tid] == pix[ref]) & alpha[ref])[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
                        mo = m & ~same; mg = m & same; refined += int(mg.sum())
                        sub_b[mo] = (y + ht) * 16 + h * 8
                        sub_o[mo] = True
                        if mg.any():
                            rows = np.arange(y0, y1)[:, None].repeat(x1 - x0, 1)
                            sub_b[mg] = rows[mg]; sub_o[mg] = False
                    else:
                        rows = np.arange(y0, y1)[:, None].repeat(x1 - x0, 1)
                        sub_b[m] = rows[m]
                        sub_o[m] = False
    # 自动补全“正面墙”：原数据里正面墙高度为0（原版人物不会走到墙后）。
    # 同一列里，像素若位于上方物体的落地线之上(y < baseY)，几何上必属于该物体。
    # 约束：只补落在原碰撞“阻挡格”上的像素，落地线收紧到该列阻挡区的下边缘。
    coll = np.array(json.loads((ROOT / f'resources/pal98-reference/map-{index}-collision.json').read_text()), np.uint8)
    px = np.arange(W)[None, :].repeat(H, 0).astype(np.float64); py = np.arange(H)[:, None].repeat(W, 1).astype(np.float64)
    best = None
    for hh in range(2):
        cx = np.round((px - hh * 16) / 32); cy = np.round((py - hh * 8) / 16)
        dist = np.abs(px - (cx * 32 + hh * 16)) / 16 + np.abs(py - (cy * 16 + hh * 8)) / 8
        cand = (dist, cx, cy, hh)
        if best is None: best = cand
        else:
            m = cand[0] < best[0]
            best = tuple(np.where(m, c, b) for c, b in zip(cand, best))
    _, cx, cy, hh = best
    cx = cx.clip(0, 63).astype(int); cy = cy.clip(0, 127).astype(int); hh = hh.astype(int)
    blocked = coll[cy * 2 + hh, cx].astype(bool)
    # 每像素向下第一个可走像素的 y
    next_walk = np.full((H, W), H, np.int32); cur = np.full(W, H, np.int32)
    for yy in range(H - 1, -1, -1):
        cur = np.where(~blocked[yy], yy, cur); next_walk[yy] = cur
    tile_obj = obj.copy()
    carry = np.full(W, -1, np.int64)
    for yy in range(H):
        row_o = obj[yy]
        carry = np.where(row_o, base[yy], carry)
        fill = (~row_o) & (carry > yy) & blocked[yy]
        if fill.any():
            base[yy][fill] = np.minimum(carry[fill], next_walk[yy][fill]); obj[yy][fill] = True
        carry = np.where((carry <= yy) | (~blocked[yy] & ~row_o), -1, carry)
    filled_ratio = float((obj & ~tile_obj).mean())
    base = np.clip(base, 0, 65535).astype(np.uint16)
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., 0] = base >> 8; rgba[..., 1] = base & 255
    rgba[..., 2] = np.where(obj, 255, 0); rgba[..., 3] = 255
    from PIL import Image
    OUT.mkdir(parents=True, exist_ok=True)
    png = OUT / f'map{index}-depth.png'
    Image.fromarray(rgba, 'RGBA').save(png)
    # 可视化：离地高度
    z = np.where(obj, base.astype(np.int32) - np.arange(H)[:, None], 0).clip(0, 255).astype(np.uint8)
    Image.fromarray(z).save(OUT / f'map{index}-height-preview.png')
    # 光照用的平滑深度：落地线做近似高斯模糊（三次盒式），去掉按格子量化的阶梯；遮挡仍用原始深度。
    def box(a, r, axis):
        c = np.cumsum(np.pad(a, [(r + 1, r) if i == axis else (0, 0) for i in range(2)], mode='edge'), axis=axis)
        hi = np.take(c, np.arange(2 * r + 1, c.shape[axis]), axis=axis); lo = np.take(c, np.arange(0, c.shape[axis] - 2 * r - 1), axis=axis)
        return (hi - lo) / (2 * r + 1)
    sm = base.astype(np.float64)
    for _ in range(3):
        sm = box(box(sm, 4, 0), 4, 1)
    sm = np.maximum(sm, np.arange(H)[:, None])  # 不低于自身所在地面
    q = np.clip(np.round(sm * 4), 0, 65535).astype(np.uint16)  # 1/4 像素精度
    srgba = np.zeros((H, W, 4), np.uint8); srgba[..., 0] = q >> 8; srgba[..., 1] = q & 255; srgba[..., 3] = 255
    Image.fromarray(srgba, 'RGBA').save(OUT / f'map{index}-depth-smooth.png')
    # 地面高度场 HF：只在原碰撞阻挡区（房屋/树/栅栏占地）内取值。
    # 高度 = 该地面点在屏幕上向上连续被物体像素覆盖的长度（即其上方建筑轮廓的高度）。不改原碰撞。
    run = np.zeros((H, W), np.int32); cur = np.zeros(W, np.int32)
    for yy in range(H):
        cur = np.where(obj[yy], cur + 1, 0); run[yy] = cur
    hf = np.where(blocked & obj, run, 0).astype(np.float64)
    hf = np.minimum(hf, 200)
    for _ in range(2):
        hf = box(box(hf, 2, 0), 2, 1)   # 轻微柔化，影子边缘不出锯齿
    Image.fromarray(hf.clip(0, 255).round().astype(np.uint8), 'L').save(OUT / f'map{index}-heightfield.png')
    meta = dict(map=index, heightfieldEncoding='L = 原碰撞阻挡区内地面点上方的物体高度(原像素)，用于实时投影', smoothEncoding='R,G = round(smoothBaseY*4) 16位，仅用于光照', size=[W, H], encoding='R=baseY>>8,G=baseY&255,B=object flag',
                rule='engine scene.c:164 (dy+H)*16+dh*8', sourceMapChunkSHA256=hashlib.sha256(raw).hexdigest(),
                objectPixelRatio=float(obj.mean()), refinedGroundPixels=refined, autoFilledFrontRatio=filled_ratio, maxHeight=int(z.max()),
                outputSHA256=hashlib.sha256(png.read_bytes()).hexdigest())
    (OUT / f'map{index}-depth.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    print(meta)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--map', type=int, default=1)
    bake(ap.parse_args().map)
