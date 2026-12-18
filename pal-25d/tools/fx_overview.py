"""多招总览图：每招取最接近指定时刻的一帧（或 #序号 取第几张截图），配中文标签。py -3.11 pal-25d/tools/fx_overview.py <输出名> 标签:时刻:中文名 ..."""
import sys, glob
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
Q = Path(__file__).resolve().parents[1] / 'qa/battle-fx-2026-12-04'
font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 26)
items = []
for a in sys.argv[2:]:
    tag, t, name = a.split(':', 2)
    fs = [f for f in glob.glob(str(Q / tag / 'f*.jpg')) if '_tnull' not in f]
    if t.startswith('#'): items.append((Image.open(sorted(fs)[int(t[1:])]), name)); continue   # #序号：按截图顺序取
    t = int(t); f = min(fs, key=lambda f: abs(int(Path(f).stem.split('_')[1][1:]) - t)); items.append((Image.open(f), name))
w, h = items[0][0].size; s = 0.42; tw, th = int(w * s), int(h * s); cols = 4
out = Image.new('RGB', (tw * cols, th * ((len(items) + cols - 1) // cols)))
for i, (im, name) in enumerate(items):
    t = im.resize((tw, th)); d = ImageDraw.Draw(t); d.rectangle((0, 0, 12 + 28 * len(name), 38), fill=(0, 0, 0)); d.text((6, 3), name, font=font, fill=(255, 230, 150))
    out.paste(t, ((i % cols) * tw, (i // cols) * th))
p = Q / (sys.argv[1] + '.jpg'); out.save(p, quality=86); print(p)
