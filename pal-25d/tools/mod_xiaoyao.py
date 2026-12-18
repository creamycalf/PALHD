"""逍遥神剑新招（用户 2026-12-06 明确要求改数据）：复用原版没用到的“心剑合一”空位（对象 347 / 法术第 20 条）。
设计见 pal-25d/docs/DESIGN_逍遥神剑新招数据_2026-12-06.md。

  py -3.11 pal-25d/tools/mod_xiaoyao.py apply     从 resources/pal98-runtime/ 原版文件生成改后的 resources/pal98-runtime.zip（首次先备份原 zip）
  py -3.11 pal-25d/tools/mod_xiaoyao.py restore   用备份还原原 zip
  py -3.11 pal-25d/tools/mod_xiaoyao.py check     核对当前 zip 里三处改动和其余字节

改动：word.dat 第 347 条名字；data.mkf 法术表第 20 条改成逍遥神剑、表尾加第 104 条（原第 20 条的天剑巨剑动画）、天剑第 21 条改借 104；升级表第 9 行李逍遥一栏。
resources/pal98-runtime/ 下原版文件不动。
"""
from pathlib import Path
import sys, json, struct, zipfile, hashlib, shutil, time

ROOT = Path(__file__).resolve().parents[2]
RT = ROOT / 'resources/pal98-runtime'
ZIP = ROOT / 'resources/pal98-runtime.zip'
BAK = ROOT / 'resources/pal98-runtime.orig.zip'
LOG = ROOT / 'plan/inventory/mods/xiaoyao.json'

OBJ, MAGIC, LV_ROW, LEVEL = 347, 20, 9, 40
NAME = '逍遥神剑'
COST, DAMAGE = 72, 520
SPEED, TIMES = 9, 1


def u32(b, p): return struct.unpack_from('<I', b, p)[0]
def chunk_off(b, n): return u32(b, n * 4), u32(b, n * 4 + 4)
def sha(b): return hashlib.sha256(b).hexdigest()


def rebuild_mkf(b, n, new_chunk):
    """MKF：开头是 u32 偏移表（块数+1 个），重写第 n 块后重算后面所有偏移。"""
    cnt = u32(b, 0) // 4 - 1
    chunks = [b[u32(b, i * 4):u32(b, i * 4 + 4)] for i in range(cnt)]
    chunks[n] = new_chunk
    out = bytearray(); off = (cnt + 1) * 4
    for c in chunks: out += struct.pack('<I', off); off += len(c)
    out += struct.pack('<I', off)
    for c in chunks: out += c
    return bytes(out)


def patched():
    """召唤类法术的“特效”字段指向另一条法术记录、借它的动画：天剑(21) → 第 20 条（fire 14）。
    所以：第 20 条原样复制到表尾新第 104 条，天剑改指 104；第 20 条改成逍遥神剑（直接打全体、fire 14，不召唤）。"""
    data = (RT / 'data.mkf').read_bytes(); word = bytearray((RT / 'word.dat').read_bytes())
    m0, m1 = chunk_off(data, 4); mag = bytearray(data[m0:m1])
    anim = len(mag) // 32                                                   # 104
    old20 = bytes(mag[MAGIC * 32:MAGIC * 32 + 32]); mag += old20            # 第 104 条 = 原第 20 条（天剑巨剑动画）
    sky = list(struct.unpack_from('<16h', mag, 21 * 32))
    if sky[0] != MAGIC: raise SystemExit(f'天剑动画记录不是 {MAGIC}：{sky}')
    sky[0] = anim; struct.pack_into('<16h', mag, 21 * 32, *sky)            # 天剑改借 104，画面和原来完全相同
    # 逍遥神剑（用户 2026-12-06 二改：不要剑圣）：直接打全体，用天剑巨剑动画 fire 14；速度 9（每帧 140ms）、重复 1 次 → 16 帧约 2.2 秒，
    # 给“剑神式万剑齐飞”留时间；三把巨剑和第二段掉血在动画之后（引擎补丁 pal_split_damage）
    new = list(struct.unpack('<16h', old20)); new[5] = SPEED; new[8] = TIMES; new[12] = COST; new[13] = DAMAGE; new[15] = 304
    struct.pack_into('<16h', mag, MAGIC * 32, *new)
    data = bytearray(rebuild_mkf(data, 4, bytes(mag)))
    l0, l1 = chunk_off(data, 6)
    row = list(struct.unpack_from('<10H', data, l0 + LV_ROW * 20))
    if row[0] or row[1]: raise SystemExit(f'升级表第 {LV_ROW} 行李逍遥一栏不是空的：{row}')
    row[0], row[1] = LEVEL, OBJ
    struct.pack_into('<10H', data, l0 + LV_ROW * 20, *row)
    old_name = bytes(word[OBJ * 10:OBJ * 10 + 10])
    nm = NAME.encode('gb18030'); word[OBJ * 10:OBJ * 10 + 10] = nm + b' ' * (10 - len(nm))
    return bytes(data), bytes(word), dict(animRecord=anim, oldMagic20=struct.unpack('<16h', old20), newMagic20=new, tianjian21=sky,
                                          levelRow=row, oldName=old_name.decode('gb18030', 'replace').strip(), newName=NAME)


def apply():
    if not BAK.exists(): shutil.copy2(ZIP, BAK)
    data, word, info = patched()
    src = zipfile.ZipFile(BAK); tmp = ZIP.with_suffix('.tmp')
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as out:
        for i in src.infolist():
            base = i.filename.split('/')[-1].lower()
            b = data if base == 'data.mkf' else word if base == 'word.dat' else src.read(i)
            out.writestr(i, b)
    src.close(); tmp.replace(ZIP)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(json.dumps(dict(appliedAt=time.strftime('%Y-%m-%d %H:%M'), object=OBJ, magic=MAGIC, level=LEVEL, cost=COST, damage=DAMAGE, **info,
                                   origDataSHA256=sha((RT / 'data.mkf').read_bytes()), newDataSHA256=sha(data),
                                   origWordSHA256=sha((RT / 'word.dat').read_bytes()), newWordSHA256=sha(word),
                                   origZipSHA256=sha(BAK.read_bytes()), newZipSHA256=sha(ZIP.read_bytes()), backup=BAK.relative_to(ROOT).as_posix()),
                              ensure_ascii=False, indent=1), encoding='utf-8')
    check()


def check():
    z = zipfile.ZipFile(ZIP); names = {i.filename.split('/')[-1].lower(): i.filename for i in z.infolist()}
    data, word = z.read(names['data.mkf']), z.read(names['word.dat'])
    od, ow = (RT / 'data.mkf').read_bytes(), (RT / 'word.dat').read_bytes()
    cnt = u32(od, 0) // 4 - 1
    diff = [n for n in range(cnt) if od[u32(od, n * 4):u32(od, n * 4 + 4)] != data[u32(data, n * 4):u32(data, n * 4 + 4)]]
    m0, m1 = chunk_off(data, 4); l0, _ = chunk_off(data, 6); om0, om1 = chunk_off(od, 4)
    magdiff = [i for i in range((om1 - om0) // 32) if od[om0 + i * 32:om0 + i * 32 + 32] != data[m0 + i * 32:m0 + i * 32 + 32]]
    dw = [i for i in range(len(ow)) if ow[i] != word[i]]
    print(json.dumps(dict(name=word[OBJ * 10:OBJ * 10 + 10].decode('gb18030', 'replace').strip(), magic20=struct.unpack_from('<16h', data, m0 + MAGIC * 32),
                          magic21=struct.unpack_from('<16h', data, m0 + 21 * 32), magic104=struct.unpack_from('<16h', data, m0 + 104 * 32) if m1 - m0 >= 105 * 32 else None,
                          levelRow=struct.unpack_from('<10H', data, l0 + LV_ROW * 20), chunksChanged=diff, magicRecordsChanged=magdiff,
                          magicCount=(m1 - m0) // 32, wordBytesChanged=len(dw), wordOnly347=all(OBJ * 10 <= i < OBJ * 10 + 10 for i in dw)), ensure_ascii=False))


def restore():
    if not BAK.exists(): raise SystemExit('没有备份')
    shutil.copy2(BAK, ZIP); print('已还原原版 zip')


if __name__ == '__main__':
    dict(apply=apply, check=check, restore=restore)[sys.argv[1] if len(sys.argv) > 1 else 'check']()
