"""按规则挑选要提交的文件并暂存（git add），不自己提交。默认只预览，加 --stage 才真正暂存。

为什么需要它：
  .gitignore 整体忽略了 resources/，已有高清图当初是强制加入的，新画的图直接 git add 看不到；
  同时工作区里有大量不该提交的文件（qa 截图、原版提取音频、参考图、废弃候选、引擎构建产物）。
  这个脚本只挑出“该提交的”，并拦住越界改动。

挑选规则：
  1. 已跟踪文件的改动/删除：
     - 禁改区（resources/pal98-reference/ 碰撞与原版数据、resources/pal98-runtime.zip、tests/）有改动 → 报错退出，什么都不暂存；
     - Claude 区（app/、engine/、pal-25d/ 中除 data/lights、data/regions 以外）→ 跳过，由 Claude 自己提交；
     - 其余（resources/pal98-hd/、plan/、qa/、根目录文档、tools/ 等）→ 暂存。
  2. 未跟踪的新文件，只收：
     - plan/ 下全部（plan/locks/、plan/scratch/ 除外）；
     - pal-25d/data/lights/、pal-25d/data/regions/；
     - resources/pal98-hd/ 下被任一 manifest 的 image/file 字段引用的文件（原版提取音频 audio/original-* 不收）。
     其余未跟踪文件（qa 截图、未登记的候选图、参考图、引擎产物等）一律不收，只报数量。
  3. --baseline（只在 P0 基线提交时用一次）：另收 pal-25d/ 全部（不含可再生输出 data/check、data/sprites、data/batch）。
  拦截：单个文件 > 50MB 报错；本次新增合计 > 800MB 报错（GitHub LFS 额度有限，需用户确认后加 --big）。

用法：
  py -3.11 pal-25d/tools/git_stage.py                 # 预览
  py -3.11 pal-25d/tools/git_stage.py --stage         # 暂存，之后按执行计划第 7c 节 git commit
  py -3.11 pal-25d/tools/git_stage.py --stage --baseline
退出码：0 正常；2 有禁改区改动或超限，未暂存任何文件。
"""
from pathlib import Path
import argparse, json, subprocess, sys

ROOT = Path(__file__).resolve().parents[2]
HD = ROOT / 'resources/pal98-hd'
FORBIDDEN = ('resources/pal98-reference/', 'resources/pal98-runtime.zip', 'tests/')
CLAUDE = ('app/', 'engine/', 'pal-25d/')
CODEX_IN_CLAUDE = ('pal-25d/data/lights/', 'pal-25d/data/regions/')
PLAN_SKIP = ('plan/locks/', 'plan/scratch/')
REGEN = ('pal-25d/data/check/', 'pal-25d/data/sprites/', 'pal-25d/data/batch/')
MAX_FILE, MAX_TOTAL = 50 * 2**20, 800 * 2**20


def git(*args, inp=None):
    r = subprocess.run(['git', '-C', str(ROOT), *args], input=inp, capture_output=True)
    if r.returncode: raise SystemExit(f'git {" ".join(args[:3])} 失败：{r.stderr.decode("utf-8", "replace")[-400:]}')
    return r.stdout


def zlist(b):
    return [p for p in b.decode('utf-8').split('\0') if p]


def tracked_changes():
    out = []
    for e in zlist(git('-c', 'core.quotepath=false', 'status', '--porcelain=v1', '-z', '--untracked-files=no')):
        st, p = e[:2], e[3:]
        if not p or '->' in p: continue
        out.append((st.strip(), p))
    return out


def lfs_unchanged(paths):
    """去掉 LFS 规则后，原来以 LFS 指针提交的文件会全部显示为已修改。内容哈希与指针 oid 相同的，其实没有改动。"""
    if not paths: return set()
    sizes = {}
    for line in git('-c', 'core.quotepath=false', 'ls-tree', '-r', '-l', '-z', 'HEAD', '--', *[]).decode('utf-8').split('\0'):
        if '\t' not in line: continue
        meta, p = line.split('\t', 1); parts = meta.split()
        if len(parts) >= 4 and parts[3].isdigit(): sizes[p] = int(parts[3])
    cand = [p for p in paths if sizes.get(p, 10**9) < 300 and (ROOT / p).is_file()]
    if not cand: return set()
    out = git('cat-file', '--batch', inp=''.join(f'HEAD:{p}\n' for p in cand).encode('utf-8'))
    same, pos = set(), 0
    import hashlib
    for p in cand:
        nl = out.index(b'\n', pos); hdr = out[pos:nl].split(); pos = nl + 1
        if len(hdr) < 3: continue
        n = int(hdr[2]); body = out[pos:pos + n].decode('utf-8', 'replace'); pos += n + 1
        if not body.startswith('version https://git-lfs'): continue
        oid = next((l.split(':', 1)[1].strip() for l in body.splitlines() if l.startswith('oid sha256:')), None)
        h = hashlib.sha256()
        with open(ROOT / p, 'rb') as f:
            for chunk in iter(lambda: f.read(1 << 20), b''): h.update(chunk)
        if oid and h.hexdigest() == oid: same.add(p)
    return same


def referenced_hd():
    refs = set()
    def walk(o, key=None):
        if isinstance(o, dict):
            for k, v in o.items(): walk(v, k)
        elif isinstance(o, list):
            for v in o: walk(v, key)
        elif isinstance(o, str) and key in ('image', 'file') and not o.startswith(('C:', 'F:', '/', '..')):
            refs.add(o)
    for mf in HD.rglob('*manifest*.json'):
        try: walk(json.loads(mf.read_text(encoding='utf-8')))
        except Exception as e: print(f'  ! 读取 {mf.relative_to(ROOT)} 失败：{e}')
    files = set()
    for r in refs:
        for base in (HD, ):
            p = (base / r).resolve()
            if p.is_file() and str(p).startswith(str(HD.resolve())):
                rel = p.relative_to(ROOT.resolve()).as_posix()
                if '/audio/original-' not in rel: files.add(rel)
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', action='store_true'); ap.add_argument('--baseline', action='store_true'); ap.add_argument('--big', action='store_true')
    a = ap.parse_args()

    forbidden, claude_skip, upd = [], [], []
    changes = tracked_changes()
    same = lfs_unchanged([p for st, p in changes if st == 'M'])
    for st, p in changes:
        if p in same: continue
        if p.startswith(FORBIDDEN): forbidden.append((st, p))
        elif p.startswith(CLAUDE) and not p.startswith(CODEX_IN_CLAUDE) and not a.baseline: claude_skip.append(p)
        else: upd.append((st, p))

    tracked = set(zlist(git('-c', 'core.quotepath=false', 'ls-files', '-z')))
    untracked = zlist(git('-c', 'core.quotepath=false', 'ls-files', '-z', '--others', '--exclude-standard'))
    new, other = [], 0
    for p in untracked:
        ok = (p.startswith('plan/') and not p.startswith(PLAN_SKIP)) or p.startswith(CODEX_IN_CLAUDE) \
            or (a.baseline and p.startswith('pal-25d/') and not p.startswith(REGEN) and '__pycache__' not in p)
        if ok: new.append(p)
        else: other += 1
    forced = sorted(f for f in referenced_hd() if f not in tracked)   # 被 .gitignore 忽略、但已登记启用的高清图

    sizes = {p: (ROOT / p).stat().st_size for p in new + forced if (ROOT / p).is_file()}
    big = [p for p, s in sizes.items() if s > MAX_FILE]
    total = sum(sizes.values())
    dels = [p for st, p in upd if 'D' in st]

    print(f'已跟踪文件改动：暂存 {len(upd)} 个（其中删除 {len(dels)} 个）；Claude 区跳过 {len(claude_skip)} 个；'
          f'LFS 规则移除造成的“假改动”（内容哈希不变）忽略 {len(same)} 个')
    print(f'未跟踪新文件：收 {len(new)} 个（plan/ 等）＋ 已登记高清图 {len(forced)} 个；合计新增 {total / 2**20:.1f} MB')
    print(f'不收的未跟踪文件 {other} 个（qa 截图、未登记候选、参考图、引擎产物等，正常）')
    for p in dels[:10]: print(f'  删除：{p}')
    for p in claude_skip[:5]: print(f'  Claude 区跳过：{p}')
    bad = False
    if forbidden:
        bad = True; print('\n✖ 禁改区有改动（碰撞/原版数据/测试），不暂存任何文件。请停下来问用户：')
        for st, p in forbidden[:20]: print(f'  {st} {p}')
    if big:
        bad = True; print('\n✖ 单个文件超过 50MB：'); [print('  ' + p) for p in big[:10]]
    if total > MAX_TOTAL and not a.big:
        bad = True; print(f'\n✖ 本次新增 {total / 2**20:.0f}MB 超过 800MB 上限，需要用户确认后加 --big')
    if bad: sys.exit(2)
    if not a.stage:
        print('\n（预览模式，未暂存。确认无误后加 --stage）'); return

    def add(paths, *flags):
        for i in range(0, len(paths), 400):
            git('add', *flags, '--pathspec-from-file=-', '--pathspec-file-nul', inp='\0'.join(paths[i:i + 400]).encode('utf-8'))
    add([p for _, p in upd], '-A')
    add(new)
    add(forced, '-f')
    n = len(zlist(git('diff', '--cached', '--name-only', '-z')))
    print(f'\n已暂存 {n} 个文件。下一步：git commit -m "<窗口名>：<一句话摘要>"（格式见执行计划第 7c 节）')


if __name__ == '__main__':
    main()
