"""原版 MIDI 换乐器（2026-12-16，Claude）。用户："你先把战斗的曲子做了，我听听"。
只改 Program Change（音色号）和可选的音量，不动任何音符、节奏、时长——旋律完全是原版。
用法：
  python tools/audio/midi_remap.py info <mid>                      列出每个声道的音色、音符数、音域
  python tools/audio/midi_remap.py remap <in.mid> <out.mid> 0=110,2=107,...   把声道 0 换成 110 号音色……（GM 编号，从 0 起）
自己写的小解析器（不依赖第三方库）：处理 running status、meta、sysex。"""
import sys, struct

def vlq(b, i):
    v = 0
    while True:
        c = b[i]; i += 1; v = (v << 7) | (c & 0x7F)
        if not c & 0x80: return v, i

def parse(data):
    assert data[:4] == b'MThd'
    hl = struct.unpack('>I', data[4:8])[0]; fmt, ntr, div = struct.unpack('>HHH', data[8:14])
    pos = 8 + hl; tracks = []
    for _ in range(ntr):
        assert data[pos:pos+4] == b'MTrk'; ln = struct.unpack('>I', data[pos+4:pos+8])[0]
        tracks.append((pos + 8, pos + 8 + ln)); pos += 8 + ln
    return fmt, div, tracks

def walk(data, start, end, cb):
    """逐事件回调 cb(kind, ch, offset_of_first_data_byte, data_bytes)"""
    i = start; run = None
    while i < end:
        _, i = vlq(data, i)
        s = data[i]
        if s == 0xFF:
            ln, j = vlq(data, i + 2); i = j + ln; continue
        if s in (0xF0, 0xF7):
            ln, j = vlq(data, i + 1); i = j + ln; continue
        if s & 0x80: run = s; i += 1
        st = run; hi = st & 0xF0; ch = st & 0x0F; n = 1 if hi in (0xC0, 0xD0) else 2
        cb(hi, ch, i, data[i:i+n]); i += n

def info(path):
    d = open(path, 'rb').read(); fmt, div, trs = parse(d); stat = {}
    def cb(hi, ch, off, b):
        s = stat.setdefault(ch, {'prog': [], 'notes': 0, 'lo': 127, 'hi': 0, 'vel': 0, 'vol': None})
        if hi == 0xC0: s['prog'].append(b[0])
        elif hi == 0x90 and b[1] > 0: s['notes'] += 1; s['lo'] = min(s['lo'], b[0]); s['hi'] = max(s['hi'], b[0]); s['vel'] += b[1]
        elif hi == 0xB0 and b[0] == 7: s['vol'] = b[1]
    for a, z in trs: walk(d, a, z, cb)
    for ch in sorted(stat):
        s = stat[ch]; avg = s['vel'] // s['notes'] if s['notes'] else 0
        print(f"ch{ch:2d} prog={s['prog']} notes={s['notes']:4d} range={s['lo']}-{s['hi']} avgVel={avg} vol={s['vol']}")

def remap(src, dst, mapping, volmap=None):
    d = bytearray(open(src, 'rb').read()); fmt, div, trs = parse(bytes(d)); hits = []
    def cb(hi, ch, off, b):
        if hi == 0xC0 and ch in mapping: d[off] = mapping[ch]; hits.append(ch)
        if volmap and hi == 0xB0 and b[0] == 7 and ch in volmap: d[off + 1] = max(0, min(127, round(b[1] * volmap[ch])))
    for a, z in trs: walk(bytes(d), a, z, cb)
    open(dst, 'wb').write(d); return hits

if __name__ == '__main__':
    if sys.argv[1] == 'info': info(sys.argv[2])
    else:
        m = {int(k): int(v) for k, v in (x.split('=') for x in sys.argv[4].split(','))}
        print('changed', remap(sys.argv[2], sys.argv[3], m))

# ---------- 2026-12-16 第二步：叠加声部（用户：还不如原版饱满，最好加入各个乐器的混声，战斗曲偏热血）----------
# 保留原版全部声部，把某个声道的音符复制到一个空声道，换成另一种乐器、另一个音量；还能把鼓的某几个音（底鼓）复制成太鼓。
def _events(data, start, end):
    """读成 [(绝对时间, 原始字节)]，channel 事件展开 running status"""
    out = []; i = start; t = 0; run = None
    while i < end:
        dt, i = vlq(data, i); t += dt; s = data[i]
        if s == 0xFF:
            ln, j = vlq(data, i + 2); out.append((t, bytes(data[i:j + ln]))); i = j + ln; continue
        if s in (0xF0, 0xF7):
            ln, j = vlq(data, i + 1); out.append((t, bytes(data[i:j + ln]))); i = j + ln; continue
        if s & 0x80: run = s; i += 1
        hi = run & 0xF0; n = 1 if hi in (0xC0, 0xD0) else 2
        out.append((t, bytes([run]) + bytes(data[i:i + n]))); i += n
    return out

def _vlq_enc(v):
    b = [v & 0x7F]; v >>= 7
    while v: b.append((v & 0x7F) | 0x80); v >>= 7
    return bytes(reversed(b))

def layer(src, dst, layers, remap_prog=None, drum_layers=()):
    """layers: [(源声道, 新声道, 音色, 音量0-127, 移调半音, 力度倍数)]；drum_layers: [(鼓音符集合, 新声道, 音色, 固定音高, 音量)]"""
    d = open(src, 'rb').read(); fmt, div, trs = parse(d)
    head = d[:trs[0][0] - 8]; body = b''
    for a, z in trs:
        ev = _events(d, a, z); add = []
        for (sc, nc, prog, vol, tr, vk) in layers:
            add.append((0, bytes([0xC0 | nc, prog]))); add.append((0, bytes([0xB0 | nc, 7, vol]))); add.append((0, bytes([0xB0 | nc, 10, 64])))
        for (notes, nc, prog, pitch, vol) in drum_layers:
            add.append((0, bytes([0xC0 | nc, prog]))); add.append((0, bytes([0xB0 | nc, 7, vol])))
        for t, b in ev:
            if b[0] < 0x80 or b[0] >= 0xF0: continue
            hi, ch = b[0] & 0xF0, b[0] & 0x0F
            for (sc, nc, prog, vol, tr, vk) in layers:
                if ch != sc: continue
                if hi in (0x80, 0x90): add.append((t, bytes([hi | nc, max(0, min(127, b[1] + tr)), max(0, min(127, round(b[2] * vk))) if hi == 0x90 and b[2] else b[2]])))
                elif hi == 0xE0: add.append((t, bytes([hi | nc]) + b[1:]))
                elif hi == 0xB0 and b[1] in (1, 11, 64): add.append((t, bytes([hi | nc]) + b[1:]))
            if ch == 9 and hi in (0x80, 0x90):
                for (notes, nc, prog, pitch, vol) in drum_layers:
                    if b[1] in notes: add.append((t, bytes([hi | nc, pitch, b[2]])))
        if remap_prog:
            ev = [(t, bytes([b[0], remap_prog[b[0] & 15]]) if 0xC0 <= b[0] < 0xD0 and (b[0] & 15) in remap_prog else b) for t, b in ev]
        allev = sorted(ev + add, key=lambda x: x[0])
        # 结尾的 End of Track 放最后
        eot = [e for e in allev if e[1][:2] == b'\xff\x2f']; allev = [e for e in allev if e[1][:2] != b'\xff\x2f']
        last = allev[-1][0] if allev else 0; allev += [(max(last, eot[0][0] if eot else last), b'\xff\x2f\x00')]
        out = b''; prev = 0
        for t, b in allev: out += _vlq_enc(t - prev) + b; prev = t
        body += b'MTrk' + struct.pack('>I', len(out)) + out
    open(dst, 'wb').write(head + body)
