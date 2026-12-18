"""战斗演出截图拼图：py -3.11 pal-25d/tools/fx_sheet.py <标签目录> [最大时刻 ms，0=不限] [张数=12]
从 pal-25d/qa/battle-fx-2026-12-04/<标签>/f*.jpg 均匀取帧，左上角标时刻，存为同目录 sheet.jpg。"""
import sys, glob
from pathlib import Path
from PIL import Image, ImageDraw
d = Path(__file__).resolve().parents[1] / 'qa/battle-fx-2026-12-04' / sys.argv[1]
fs = sorted(glob.glob(str(d / 'f*.jpg')))
tmax = int(sys.argv[2]) if len(sys.argv) > 2 else 0
fs = [f for f in fs if '_tnull' not in f and '_tNone' not in f and (not tmax or int(Path(f).stem.split('_')[1][1:]) <= tmax)] or fs
n = int(sys.argv[3]) if len(sys.argv) > 3 else 12
sel = [fs[round(i * (len(fs) - 1) / max(1, n - 1))] for i in range(min(n, len(fs)))]
ims = [Image.open(f) for f in sel]; w, h = ims[0].size; s = 0.4; tw, th = int(w * s), int(h * s); cols = 4
sheet = Image.new('RGB', (tw * cols, th * ((len(ims) + cols - 1) // cols)))
for i, (f, im) in enumerate(zip(sel, ims)):
    t = im.resize((tw, th)); ImageDraw.Draw(t).text((6, 4), Path(f).stem.split('_')[1], fill=(255, 255, 0)); sheet.paste(t, ((i % cols) * tw, (i // cols) * th))
sheet.save(d / 'sheet.jpg', quality=85); print(d / 'sheet.jpg', len(fs), 'frames')
