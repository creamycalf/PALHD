"""主角 A 版走路动图对照原版（2026-12-07，用户：“灵儿月如人物没有问题，除了走路不知道对不对”）。只读。
按引擎步态（scene.c，帧 = 方向×3 + [1,0,2,0]）把原版和 A 版候选（AB 样稿左三列）排成动图：上排原版、下排 A 版，四个朝向并排。
A 版每帧按 check_candidate.place 缩到原版同帧高度、脚底对齐，所以两排可以直接比哪只脚在前、身体起伏。
用法：py -3 pal-25d/tools/hero_walk_compare.py → pal-25d/qa/hero-walk-A-2026-12-07/mgoN-walk.gif / -frames.png"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).parent))
import check_candidate as C
ROOT = C.ROOT; OUT = ROOT / 'pal-25d/qa/hero-walk-A-2026-12-07'
H = ROOT / 'resources/pal98-hd/actors/hero-samples-2026-12-07'
SHEETS = {2: '李逍遥-mgo2-AB-v2.png', 3: '赵灵儿-mgo3-AB-v2.png', 5: '阿奴-mgo5-AB-v1.png', 7: '林月如-mgo7-AB-v2.png'}
NAMES = {2: '李逍遥', 3: '赵灵儿', 5: '阿奴', 7: '林月如'}
STEP = (1, 0, 2, 0)
FONT = C.FONT


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for n, f in SHEETS.items():
        of = C.orig_frames(n); figs, _ = C.cells(H / f, (6, 4), [0, 1, 2])
        cells = {}
        for i, fig in enumerate(figs):
            fr = i // 3 * 3 + i % 3; oarr, om = of[fr]
            big, _ = C.place(fig, om, om.shape)
            o4 = Image.fromarray(oarr).resize(big.size, Image.NEAREST)
            cells[fr] = (o4, big)
        w = max(c[0].width for c in cells.values()); h = max(c[0].height for c in cells.values())
        def frame(k, label=True):
            im = Image.new('RGB', (w * 4 + 50, h * 2 + 40), (70, 76, 82)); d = ImageDraw.Draw(im)
            for di in range(4):
                o, a = cells[di * 3 + k]; x = 50 + di * w
                im.paste(o, (x, 20 + h - o.height), o); im.paste(a, (x, 30 + 2 * h - a.height), a)
                d.text((x + 4, 2), f'{C.DIRS[di]} 帧{di * 3 + k}', fill=(255, 230, 120), font=FONT)
            d.text((4, 20 + h // 2), '原版', fill=(220, 220, 220), font=FONT); d.text((4, 30 + h + h // 2), 'A版', fill=(220, 220, 220), font=FONT)
            return im
        seq = [frame(k) for k in STEP]
        seq[0].save(OUT / f'mgo{n}-walk.gif', save_all=True, append_images=seq[1:], duration=180, loop=0)
        # 静态：三帧并排（站、步1、步2），方便逐帧看哪只脚在前
        st = Image.new('RGB', (seq[0].width * 3 + 20, seq[0].height + 24), (50, 54, 60)); d = ImageDraw.Draw(st)
        for j, k in enumerate((0, 1, 2)):
            st.paste(frame(k), (j * (seq[0].width + 10), 24)); d.text((j * (seq[0].width + 10) + 4, 2), ['站姿', '迈步 1', '迈步 2'][j], fill=(255, 255, 255), font=FONT)
        st.save(OUT / f'mgo{n}-frames.png'); print(NAMES[n], OUT / f'mgo{n}-walk.gif')


if __name__ == '__main__':
    main()
