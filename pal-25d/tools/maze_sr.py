"""迷宫“路锁原版 + 超分底图”（第 6 版样张）。只读原版，只写 pal-25d/data/maze 与 qa。

做法：原版整图（世界 2048²）裁到有内容的范围 → Real-ESRGAN 4 倍超分（外部可执行文件，仓库外）→ 缩到对比页的 K 倍 →
黑区照第 5 版：原版黑区纯黑，离路 3 逻辑像素外贴已画的空地装饰。超分只放大，不改形状。
用法：py -3.11 pal-25d/tools/maze_sr.py --map 40 [--model realesrgan-x4plus-anime] [--exe F:/aiworkspace/tools/realesrgan/realesrgan-ncnn-vulkan.exe]
"""
from pathlib import Path
import argparse, json, subprocess, time, tempfile
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'pal-25d/data/maze'
QA = ROOT / 'pal-25d/qa/maze-align-2026-12-05'
K = 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--map', type=int, required=True)
    ap.add_argument('--model', default='realesrgan-x4plus-anime')
    ap.add_argument('--exe', default='F:/aiworkspace/tools/realesrgan/realesrgan-ncnn-vulkan.exe')
    ap.add_argument('--tag', default='sr')
    a = ap.parse_args(); n = a.map
    comp = Image.open(ROOT / f'resources/pal98-reference/map-{n}-composite-full.png').convert('RGB').crop((16, 32, 2064, 2080))
    lum = np.asarray(comp).astype(np.float32).mean(2)
    ys, xs = np.nonzero(lum > 6)
    pad = 8
    x0, y0 = max(int(xs.min()) - pad, 0), max(int(ys.min()) - pad, 0)
    x1, y1 = min(int(xs.max()) + pad + 1, 2048), min(int(ys.max()) + pad + 1, 2048)
    tmp = Path(tempfile.mkdtemp(prefix='mazesr-'))
    src, dst = tmp / 'in.png', tmp / 'out.png'
    comp.crop((x0, y0, x1, y1)).save(src)
    t = time.time()
    r = subprocess.run([a.exe, '-i', str(src), '-o', str(dst), '-n', a.model, '-s', '4', '-t', '256', '-f', 'png'], capture_output=True, text=True)
    secs = round(time.time() - t, 1)
    if r.returncode != 0 or not dst.exists():
        raise SystemExit(f'超分失败 rc={r.returncode}\n{r.stderr[-2000:]}')
    sr = Image.open(dst).convert('RGB').resize(((x1 - x0) * K, (y1 - y0) * K), Image.LANCZOS)
    full = np.zeros((2048 * K, 2048 * K, 3), np.float32)
    full[y0 * K:y1 * K, x0 * K:x1 * K] = np.asarray(sr).astype(np.float32)
    # 黑区：与第 5 版相同的遮罩
    void = Image.fromarray(((lum < 10) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
    vd = np.asarray(void.resize((2048 * K, 2048 * K), Image.NEAREST)).astype(np.float32)[..., None] / 255
    deco = np.asarray(void.filter(ImageFilter.MinFilter(7)).filter(ImageFilter.GaussianBlur(2)).resize((2048 * K, 2048 * K), Image.BILINEAR)).astype(np.float32)[..., None] / 255
    dr = np.asarray(Image.open(DATA / f'map{n}-drafts.jpg').convert('RGB')).astype(np.float32)
    out = full * (1 - vd)
    out = out * (1 - deco) + dr * deco
    res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    res.save(DATA / f'map{n}-{a.tag}.jpg', quality=92)
    # 轮廓核对：超分图与原版的“非黑区”边界逐像素比较（逻辑尺度）
    srl = np.asarray(sr.resize((x1 - x0, y1 - y0), Image.BILINEAR)).astype(np.float32).mean(2) > 10
    ol = lum[y0:y1, x0:x1] > 10
    diff = float((srl != ol).mean())
    # 对比小图：原版 3 倍最近邻 | 第 5 版 | 第 6 版
    cx0, cy0, cx1, cy1 = 1300, 1450, 1700, 1750
    tri = [comp.crop((cx0, cy0, cx1, cy1)).resize(((cx1 - cx0) * K, (cy1 - cy0) * K), Image.NEAREST),
           Image.open(DATA / f'map{n}-locked.jpg').crop((cx0 * K, cy0 * K, cx1 * K, cy1 * K)), res.crop((cx0 * K, cy0 * K, cx1 * K, cy1 * K))]
    w, h = tri[0].size; sheet = Image.new('RGB', (w * 3 + 20, h), (30, 30, 30))
    for i, im in enumerate(tri): sheet.paste(im, (i * (w + 10), 0))
    sheet.save(QA / f'map{n}-{a.tag}-compare.jpg', quality=90)
    print(json.dumps({'map': n, 'model': a.model, 'seconds': secs, 'cropLogical': [x0, y0, x1, y1], 'voidEdgeDiff': round(diff, 4)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
