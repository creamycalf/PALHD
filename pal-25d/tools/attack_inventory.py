"""全部攻击演出清单（只读原版数据）：主角法术、合击、召唤（神）、可投掷/可使用道具里模拟法术的脚本（0x0042 / 0x0066）。
输出 pal-25d/data/attack-inventory.json。用法：py -3.11 pal-25d/tools/attack_inventory.py"""
from pathlib import Path
import struct, json, sys
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / 'tools/hd-reference'))
from extract import SRC, chunk  # noqa: E402
data = (SRC / 'data.mkf').read_bytes(); sss = (SRC / 'sss.mkf').read_bytes(); words = (SRC / 'word.dat').read_bytes()
objs = chunk(sss, 2); scripts = chunk(sss, 4); magics = chunk(data, 4)
name = lambda i: words[i * 10:i * 10 + 10].decode('gb18030', 'replace').strip('\x00 ')
obj = lambda i: struct.unpack_from('<7H', objs, i * 14)
op = lambda i: struct.unpack_from('<4H', scripts, i * 8)
def mrec(n): return struct.unpack_from('<16h', magics, n * 32)
def fire_of(mobj):
    m = mrec(obj(mobj)[0])
    if m[1] == 9: return dict(summon=True, sprite=m[4], fire=mrec(m[0])[0], borrow=m[0])
    return dict(summon=False, fire=m[0])
def scan(s, seen=None, depth=0):
    seen = seen or set(); out = []
    while s and s not in seen and len(seen) < 200 and s * 8 < len(scripts):
        seen.add(s); o, a, b, c = op(s)
        if o == 0: break
        if o in (0x42, 0x66): out.append((o, a))
        if o in (0x02, 0x03) and depth < 3: out += scan(a, seen, depth + 1)
        if o == 0x01: break
        s += 1
    return out
items = []
for i in range(0x3D, 0x128):
    o = obj(i); flags = o[6]
    if not (flags & 4 or flags & 1): continue
    for kind, s in (('throw', o[4]), ('use', o[2])):
        if kind == 'throw' and not flags & 4: continue
        for code, m in scan(s):
            if 0x128 <= m < 0x18E:
                items.append(dict(object=i, name=name(i), kind=kind, op=hex(code), magicObject=m, magicName=name(m), **fire_of(m)))
mags = []
for i in range(0x128, 0x18E):
    mn = obj(i)[0]; m = mrec(mn)
    if m[13] > 0 or m[1] == 9:
        mags.append(dict(object=i, name=name(i), magic=mn, type=m[1], damage=m[13], elem=m[14], **fire_of(i)))
json.dump(dict(items=items, magics=mags), open(ROOT / 'pal-25d/data/attack-inventory.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for d in items: print('ITEM', d['object'], d['name'], d['kind'], d['magicName'], 'fire', d['fire'], 'summon' if d['summon'] else '')
print(len(mags), 'damage/summon magics')
