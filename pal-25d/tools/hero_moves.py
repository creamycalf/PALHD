"""主角招式清单：只读原版 data.mkf / sss.mkf / word.dat，输出 pal-25d/data/hero-moves.json。
来源：PLAYERROLES（data 第3块，初始法术与合体法术）、LEVELUPMAGIC（第6块，升级学会）、
剧情脚本指令 0x0055（加法术；0x0056 删法术），MAGIC（第4块，特效/类型/耗蓝/威力/属性）。
用法：py -3.11 pal-25d/tools/hero_moves.py
"""
from pathlib import Path
import struct, json, sys
from collections import defaultdict
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / 'tools/hd-reference'))
from extract import SRC, chunk  # noqa: E402

data = (SRC / 'data.mkf').read_bytes(); sss = (SRC / 'sss.mkf').read_bytes(); words = (SRC / 'word.dat').read_bytes()
objs = chunk(sss, 2); scripts = chunk(sss, 4); roles = chunk(data, 3); magics = chunk(data, 4); lvl = chunk(data, 6)
name = lambda i: words[i * 10:i * 10 + 10].decode('gb18030', 'replace').strip('\x00 ')
obj = lambda i: struct.unpack_from('<7H', objs, i * 14)
R = 6
def field(off_words, idx=None):
    return [struct.unpack_from('<H', roles, (off_words + k) * 2)[0] for k in range(R)]
# PLAYERROLES 字段偏移（以 PLAYERS=6 个 WORD 为单位）
off = 0; F = {}
for nm, n in [('avatar', 1), ('battleSprite', 1), ('sprite', 1), ('name', 1), ('attackAll', 1), ('u1', 1), ('level', 1), ('maxHP', 1), ('maxMP', 1), ('hp', 1), ('mp', 1),
              ('equip', 6), ('atk', 1), ('mag', 1), ('def', 1), ('dex', 1), ('flee', 1), ('poison', 1), ('elem', 5), ('u2', 1), ('u3', 1), ('u4', 1), ('cover', 1), ('magic', 32), ('walk', 1), ('coop', 1)]:
    F[nm] = off; off += n * R
def role_word(nm, r, k=0): return struct.unpack_from('<H', roles, (F[nm] + k * R + r) * 2)[0]
TYPE = {0: '单体', 1: '全体（逐个）', 2: '全体', 3: '全场', 4: '我方单人', 5: '我方全体', 8: '变身', 9: '召唤'}
ELEM = {0: '无', 1: '风', 2: '雷', 3: '水', 4: '火', 5: '土', 6: '毒'}
def magic_info(oid):
    mn = obj(oid)[0]; m = struct.unpack_from('<16H', magics, mn * 32)
    return dict(object=oid, name=name(oid), magic=mn, effect=m[0], type=TYPE.get(m[1], m[1]), costMP=m[12], baseDamage=m[13], elemental=ELEM.get(m[14], m[14]),
                summonEffect=m[4] if m[1] == 9 else None, shake=m[9], wave=m[10])
heroes = {}
for r in range(5):
    heroes[r] = dict(role=r, name=name(role_word('name', r)), battleSprite=role_word('battleSprite', r), moves={})
    for k in range(32):
        v = role_word('magic', r, k)
        if v: heroes[r]['moves'].setdefault(v, []).append('初始')
    c = role_word('coop', r)
    if c: heroes[r]['coop'] = magic_info(c)
for i in range(len(lvl) // 20):
    for r in range(5):
        lv, mg = struct.unpack_from('<2H', lvl, i * 20 + r * 4)
        if mg: heroes[r]['moves'].setdefault(mg, []).append(f'{lv}级')
story = defaultdict(list)
for i in range(len(scripts) // 8):
    op, a, b, c = struct.unpack_from('<4H', scripts, i * 8)
    if op == 0x55 and b: story[(b - 1, a)].append(i)
for (r, oid), at in story.items():
    if r in heroes: heroes[r]['moves'].setdefault(oid, []).append(f'剧情脚本{at[0]:04X}')
out = []
for r, h in heroes.items():
    mv = []
    for oid, how in h['moves'].items():
        d = magic_info(oid); d['learn'] = how; mv.append(d)
    mv.sort(key=lambda d: (0 if any('级' in x for x in d['learn']) else 1, min([int(x[:-1]) for x in d['learn'] if x.endswith('级')] or [999])))
    out.append(dict(role=r, name=h['name'], battleSprite=h['battleSprite'], coop=h.get('coop'), moves=mv))
effuse = defaultdict(set)
for h in out:
    for d in h['moves']: effuse[d['effect']].add(h['name'])
for h in out:
    for d in h['moves']: d['effectSharedWith'] = sorted(effuse[d['effect']] - {h['name']})
p = ROOT / 'pal-25d/data/hero-moves.json'; p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
for h in out:
    print(h['role'], h['name'], 'f', h['battleSprite'], '合体:', (h['coop'] or {}).get('name'))
    for d in h['moves']: print('   ', d['name'], d['learn'], d['type'], 'MP', d['costMP'], '威力', d['baseDamage'], d['elemental'], 'fire', d['effect'])
