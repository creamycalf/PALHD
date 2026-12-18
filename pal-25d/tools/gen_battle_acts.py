"""生成 app/engine/battle-fx-acts-data.mjs：每个攻击法术对象的特效号与原版时序（帧数/起效帧/重复/速度/类型），
投掷道具 → 模拟的法术对象，角色 → 合击法术。只读原版 resources/pal98-runtime（逍遥神剑 347 按改后 zip 的数值写死见 battle-fx.mjs）。
用法：py -3.11 pal-25d/tools/gen_battle_acts.py"""
from pathlib import Path
import json, struct, sys
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / 'tools/hd-reference'))
from extract import SRC, chunk, yj2, u16  # noqa: E402
inv = json.loads((ROOT / 'pal-25d/data/attack-inventory.json').read_text(encoding='utf-8'))
data = (SRC / 'data.mkf').read_bytes(); sss = (SRC / 'sss.mkf').read_bytes(); fire = (SRC / 'fire.mkf').read_bytes()
magics = chunk(data, 4); objs = chunk(sss, 2); roles = chunk(data, 3)
rec = lambda n: struct.unpack_from('<16h', magics, n * 32)
frames = {}
def nfr(f):
    if f not in frames:
        c = chunk(fire, f); frames[f] = u16(yj2(c), 0) - 1 if c else 0
    return frames[f]
MAG = {}
for m in inv['magics']:
    r = rec(m['magic']); t = rec(r[0]) if r[1] == 9 else r
    MAG[m['object']] = dict(fire=t[0], n=nfr(t[0]), fireDelay=t[7], times=t[8], speed=t[5], type=r[1], elem=r[14], dmg=r[13], **({'sprite': r[4]} if r[1] == 9 else {}), **({'shake': t[9]} if t[9] > 0 else {}))   # shake：原版放完特效后整屏上下抖的帧数（2026-12-06 补）
THROWN = {i['object']: i['magicObject'] for i in inv['items'] if i['kind'] == 'throw'}
# 合击字段在 PLAYERROLES 末尾（见 hero_moves.py 字段表：coop 位于 walk 之后）
off = sum(n for _, n in [('avatar', 1), ('battleSprite', 1), ('sprite', 1), ('name', 1), ('attackAll', 1), ('u1', 1), ('level', 1), ('maxHP', 1), ('maxMP', 1), ('hp', 1), ('mp', 1),
              ('equip', 6), ('atk', 1), ('mag', 1), ('def', 1), ('dex', 1), ('flee', 1), ('poison', 1), ('elem', 5), ('u2', 1), ('u3', 1), ('u4', 1), ('cover', 1), ('magic', 32), ('walk', 1)])
COOP = {r: struct.unpack_from('<H', roles, (off * 6 + r) * 2)[0] for r in range(5)}
out = ROOT / 'app/engine/battle-fx-acts-data.mjs'
out.write_text('// 由 pal-25d/tools/gen_battle_acts.py 从原版数据生成（2026-12-06），勿手改。\n'
               f'export const MAGIC_T={json.dumps({str(k): v for k, v in MAG.items()}, ensure_ascii=False, separators=(",", ":"))};\n'
               f'export const THROWN={json.dumps({str(k): v for k, v in THROWN.items()}, separators=(",", ":"))};\n'
               f'export const COOP={json.dumps({str(k): v for k, v in COOP.items()}, separators=(",", ":"))};\n', encoding='utf-8')
print(len(MAG), 'magics', len(THROWN), 'thrown', COOP)
