"""Preview or stage only named source and planning files. No LFS or generated assets."""
import argparse
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def git(*args, data=None):
    return subprocess.run(['git', *args], cwd=ROOT, input=data, check=True,
                          stdout=subprocess.PIPE).stdout


def check(path, content):
    p = Path(path)
    allowed = {
        'app/': {'.html', '.css', '.mjs'},
        'engine/bridge/': {'.c', '.h', '.py', '.pss'},
        'tools/': {'.py', '.mjs'},
        'pal-25d/docs/': {'.md'},
        'pal-25d/tools/': {'.py', '.cjs', '.mjs'},
        'pal-25d/proto/': {'.html', '.mjs', '.json'},
        'pal-25d/review/': {'.html', '.mjs'},
        'plan/': {'.md', '.json', '.txt', '.py'},
    }
    if path not in {'.gitignore', 'index.html', 'AGENTS.md'} and not any(
            path.startswith(prefix) and p.suffix in exts for prefix, exts in allowed.items()):
        raise ValueError(path)
    if (ROOT / p).is_symlink() or b'\0' in content or len(content) > 50 * 1024**2:
        raise ValueError(path)
    if content.decode('utf-8').startswith('version https://git-lfs.github.com/spec/v1'):
        raise ValueError(path)
    if re.search(rb';base64,[a-zA-Z0-9+/]{256}', content):
        raise ValueError(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths', nargs='+', help='explicit file paths relative to repository root')
    parser.add_argument('--stage', action='store_true')
    args = parser.parse_args()
    if git('diff', '--cached', '--name-only', '-z'):
        raise SystemExit('已有暂存文件，保留原状')
    paths = sorted(set(args.paths))
    total = 0
    for path in paths:
        p = ROOT / path
        if p.resolve().relative_to(ROOT).as_posix() != path:
            raise ValueError(path)
        data = p.read_bytes()
        check(path, data)
        total += len(data)
        print(path)
    print(f'{len(paths)} files, {total} bytes')
    if total > 800 * 1024**2:
        raise SystemExit('超过 800 MB')
    if args.stage:
        git('--literal-pathspecs', 'add', '--pathspec-from-file=-',
            '--pathspec-file-nul', data='\0'.join(paths).encode())
        staged = git('diff', '--cached', '--name-only', '-z').decode().split('\0')[:-1]
        if sorted(staged) != paths:
            raise SystemExit('暂存清单不符')
        blobs = git('cat-file', '--batch', data=''.join(f':{p}\n' for p in staged).encode())
        offset = 0
        for path in staged:
            end = blobs.index(b'\n', offset)
            _, kind, size = blobs[offset:end].split()
            if kind != b'blob':
                raise ValueError(path)
            offset = end + 1
            check(path, blobs[offset:offset+int(size)])
            offset += int(size) + 1


if __name__ == '__main__':
    main()
