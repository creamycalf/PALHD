"""生成 5 个试看存档（只给用户看图用，不改游戏数据）：基于 engine/qa-opening-save.rpg，改场景、位置，HP 设 999 防止迷宫里被打死。
输出 pal-25d/qa/test-saves-2026-12-06/1.rpg…5.rpg 和 试看存档.zip（可在游戏“设置→导入存档”里导入）。
"""
from pathlib import Path
import struct, zipfile
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / 'pal-25d/qa/test-saves-2026-12-06'
sss = (ROOT / 'resources/pal98-runtime/sss.mkf').read_bytes()
u32 = lambda p: struct.unpack_from('<I', sss, p)[0]; ch = lambda i: sss[u32(i * 4):u32(i * 4 + 4)]
scenes, scripts = ch(1), ch(4)
SLOTS = [('余杭城镇', 1, 1216, 928), ('余杭码头', 2, 1040, 1360), ('仙灵岛瀑布', 7, 1232, 1232), ('隐龙窟', 40, 1392, 1520), ('血池', 76, 1024, 1024)]
base = (ROOT / 'engine/qa-opening-save.rpg').read_bytes()
with zipfile.ZipFile(OUT / '试看存档.zip', 'w') as z:
    for slot, (title, mp, x, y) in enumerate(SLOTS, 1):
        sc = next(i + 1 for i in range(len(scenes) // 8) if struct.unpack_from('<H', scenes, i * 8)[0] == mp)
        s = bytearray(base); struct.pack_into('<H', s, 2, x - 160); struct.pack_into('<H', s, 4, y - 112); struct.pack_into('<H', s, 8, sc)
        at = struct.unpack_from('<H', scenes, (sc - 1) * 8 + 2)[0]; n = 0
        while at and n < 16:   # 复制入口脚本里的战斗场地/音乐设置（同 tests/full-game-scene.cjs）
            op, v = struct.unpack_from('<2H', scripts, at * 8)
            if op not in (0x4a, 0x45): break
            struct.pack_into('<H', s, 18 if op == 0x4a else 14, v); at += 1; n += 1
        struct.pack_into('<H', s, 592, 999); struct.pack_into('<H', s, 616, 999)   # 李逍遥最大 HP / 当前 HP
        (OUT / f'{slot}.rpg').write_bytes(s); z.writestr(f'{slot}.rpg', bytes(s))
        print(slot, title, 'scene', sc, 'map', mp, (x, y))
