"""原版仙剑98脚本翻译工具（只读）。设计见 pal-25d/docs/DESIGN_原版脚本翻译工具_2026-12-10.md
用法：python pal_script_dump.py [数据目录] [输出目录]
默认数据目录 resources/pal98-runtime，输出 pal-25d/qa/script-dump。导出文字来自原版游戏，仅本地使用，不提交。"""
import re, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'resources/pal98-runtime'
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'pal-25d/qa/script-dump'
SCRIPT_C = ROOT / 'engine/sdlpal/script.c'

# 哪些操作数是脚本地址（由 script.c 中 wScriptEntry/脚本入口赋值归纳）
JUMPS = {0x02: [0], 0x03: [0], 0x04: [0], 0x06: [1], 0x07: [1, 2], 0x0A: [0], 0x1E: [1], 0x20: [2],
         0x24: [1], 0x25: [1], 0x2E: [2], 0x33: [0], 0x34: [0], 0x38: [0], 0x3A: [0], 0x58: [2],
         0x5D: [1], 0x5E: [1], 0x61: [0], 0x64: [1], 0x68: [0], 0x6D: [1, 2], 0x74: [0], 0x79: [1],
         0x81: [2], 0x83: [2], 0x84: [2], 0x86: [2], 0x90: [1], 0x91: [0], 0x94: [2], 0x95: [1],
         0x9C: [1], 0x9E: [2]}
STOP = {0x00, 0x01, 0x02, 0x03}          # 顺序执行到此不再往下
OBJ_OPS = {0x18: 0, 0x1F: 0, 0x20: 0, 0x55: 0, 0x56: 0, 0x58: 0, 0x86: 0, 0x90: 0}  # 操作数是对象号（物品/法术）


def mkf(path):
    b = path.read_bytes()
    n = struct.unpack_from('<I', b, 0)[0] // 4 - 1
    offs = struct.unpack_from('<%dI' % (n + 1), b, 0)
    return [b[offs[i]:offs[i + 1]] for i in range(n)]


def opnames():
    names, cur = {}, []
    lines = SCRIPT_C.read_text(encoding='utf-8', errors='replace').split('\n')
    for i, l in enumerate(lines):
        m = re.match(r'\s*case (0x[0-9A-Fa-f]+):', l)
        if not m:
            continue
        op = int(m.group(1), 16)
        for j in range(i + 1, min(i + 5, len(lines))):
            c = lines[j].strip()
            if c.startswith('//') and c.strip('/ ').strip():
                names.setdefault(op, c.strip('/ ').strip())
                break
    names[0xFFFF] = 'Print dialog text'
    return names


def main():
    sss = mkf(DATA / 'sss.mkf')
    msgraw = (DATA / 'm.msg').read_bytes()
    moffs = struct.unpack('<%dI' % (len(sss[3]) // 4), sss[3])
    msgs = [msgraw[moffs[i]:moffs[i + 1]].decode('gbk', 'replace') for i in range(len(moffs) - 1)]
    wraw = (DATA / 'word.dat').read_bytes()
    words = [wraw[i:i + 10].decode('gbk', 'replace').rstrip(' \x00').rstrip('1') for i in range(0, len(wraw), 10)]
    scripts = [struct.unpack_from('<4H', sss[4], i) for i in range(0, len(sss[4]), 8)]
    scenes = [struct.unpack_from('<4H', sss[1], i) for i in range(0, len(sss[1]), 8)]
    evo = [struct.unpack_from('<16H', sss[0], i) for i in range(0, len(sss[0]), 32)]
    names = opnames()
    word = lambda i: words[i] if 0 < i < len(words) else ''

    def fmt(a):
        op, *o = scripts[a]
        s = '%05X  %04X %-44s %04X %04X %04X' % (a, op, names.get(op, '?')[:44], *o)
        if op == 0xFFFF and o[0] < len(msgs):
            s += '  「%s」' % msgs[o[0]]
        if op in OBJ_OPS and word(o[OBJ_OPS[op]]):
            s += '  〈%s〉' % word(o[OBJ_OPS[op]])
        if op in (0x3B, 0x3C, 0x3D):
            s += '  [对话框 头像=%d]' % (o[0] if op != 0x3B else 0)
        return s

    targets = {}
    for a, (op, *o) in enumerate(scripts):
        for k in JUMPS.get(op, []):
            if o[k]:
                targets.setdefault(o[k], set()).add(a)
    for i, sc in enumerate(scenes):
        for t in sc[1:3]:
            if t: targets.setdefault(t, set()).add('scene%d' % (i + 1))
    for i, e in enumerate(evo):
        for t in (e[4], e[5]):
            if t: targets.setdefault(t, set()).add('obj%d' % (i + 1))

    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / 'scripts.txt', 'w', encoding='utf-8') as f:
        f.write('# 原版脚本全量翻译：地址 指令码 指令名 操作数×3。仅本地使用。\n')
        for a in range(len(scripts)):
            if a in targets:
                src = sorted(map(str, targets[a]))
                f.write('\nL_%05X:   ← %s%s\n' % (a, ', '.join(src[:8]), ' …' if len(src) > 8 else ''))
            f.write(fmt(a) + '\n')

    def walk(entry, seen, out, depth=0):
        stack = [entry]
        while stack:
            a = stack.pop()
            while 0 < a < len(scripts) and a not in seen:
                seen.add(a)
                op, *o = scripts[a]
                if op == 0xFFFF and o[0] < len(msgs):
                    out.append('  %05X 「%s」' % (a, msgs[o[0]]))
                elif op in (0x1F, 0x20, 0x55, 0x56) and word(o[0]):
                    out.append('  %05X  ‹%s %s›' % (a, {0x1F: '得到', 0x20: '失去', 0x55: '学会', 0x56: '失去法术'}[op], word(o[0])))
                elif op == 0x07:
                    out.append('  %05X  ‹战斗 敌队=%d›' % (a, o[0]))
                elif op == 0x59:
                    out.append('  %05X  ‹切换到场景 %d›' % (a, o[0]))
                for k in JUMPS.get(op, []):
                    if o[k] and op not in (0x24, 0x25, 0x6D, 0x90):
                        stack.append(o[k])
                if op in STOP:
                    break
                a += 1

    with open(OUT / 'scenes.txt', 'w', encoding='utf-8') as f, open(OUT / 'story.txt', 'w', encoding='utf-8') as g:
        f.write('# 场景表：场景号 地图号 进场脚本 离场脚本；事件对象：编号 坐标 层 触发脚本 自动脚本 状态 触发方式 小人\n')
        g.write('# 按场景摘出可达对话（各分支都列出，条件请对照 scripts.txt）。仅本地使用。\n')
        for i, (mp, en, tp, ev) in enumerate(scenes):
            if i + 1 >= len(scenes):
                break
            last = scenes[i + 1][3]
            f.write('\n== 场景 %d  地图 %d  进场 %05X  离场 %05X  对象 %d–%d\n' % (i + 1, mp, en, tp, ev + 1, last))
            seen, lines = set(), []
            for tag, t in (('进场', en), ('离场', tp)):
                if t:
                    out = []; walk(t, seen, out)
                    if out: lines += [' [%s @%05X]' % (tag, t)] + out
            for k in range(ev, last):
                e = evo[k]
                f.write('  对象%-5d (%4d,%4d) 层%-3d 触发%05X 自动%05X 状态%d 方式%d 小人%d\n' % (k + 1, e[1], e[2], e[3] if e[3] < 0x8000 else e[3] - 0x10000, e[4], e[5], e[6], e[7], e[8]))
                for tag, t in (('对象%d 触发' % (k + 1), e[4]), ('对象%d 自动' % (k + 1), e[5])):
                    if t:
                        out = []; walk(t, seen, out)
                        if out: lines += [' [%s @%05X 小人%d]' % (tag, t, e[8])] + out
            if lines:
                g.write('\n== 场景 %d（地图 %d）\n' % (i + 1, mp) + '\n'.join(lines) + '\n')
    print('脚本 %d 条，对话 %d 条，词条 %d，场景 %d，事件对象 %d → %s' % (len(scripts), len(msgs), len(words), len(scenes), len(evo), OUT))


if __name__ == '__main__':
    main()
