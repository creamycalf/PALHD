"""审图导图：按编号把原版、高清版、新稿、在用图排成四行（同一放大倍数），交给审图 skill 的 compare.py。只读素材。
用法：python -B pal-25d/tools/review_frames.py abc:82 mgo:15 --out <输出目录> [--audit 新稿audit.json ...] [--frames 0-4]
高清版：--pack <资源包> 或环境变量 PAL98_HD_PACK；没给就不出这一行。含高清版的图只留本机，不提交。"""
import argparse, io, json, os, subprocess, sys, zipfile
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import check_sprites as CS

COMPARE = CS.ROOT / '.agents/skills/sprite-art-review/scripts/compare.py'
INDEX = CS.ROOT / 'pal-25d/qa/external/pal98hd-eval-2026-12-14/指纹对照表.json'


def drafts(paths):
    """后给的 audit 覆盖先给的。"""
    d = {}
    for p in paths:
        j = json.loads(Path(p).read_text(encoding='utf-8')); d.update({k: v for k, v in j.get('assets', {}).items() if 'sourceRect' in v})
        for s in j.get('sheets', {}).values(): d.update({v['role']: v for v in s if v.get('role') and v.get('spriteBounds')})
    return d


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('role', nargs='+'); p.add_argument('--out', type=Path, required=True); p.add_argument('--audit', nargs='*', default=[]); p.add_argument('--frames'); p.add_argument('--scale', type=int, default=4)
    p.add_argument('--pack', default=os.environ.get('PAL98_HD_PACK')); a = p.parse_args()
    use, new = CS.load_assets(), drafts(a.audit); live = CS.HD / 'battle-party/manifest.json'
    if live.exists(): use = {**json.loads(live.read_text(encoding='utf-8'))['assets'], **use}
    Z = zipfile.ZipFile(a.pack) if a.pack else None
    T = {(r['arc'], r['chunk'], r['frame']): r.get('hd') for r in json.loads(INDEX.read_text(encoding='utf-8'))} if Z else {}
    span = None
    if a.frames: s, _, e = a.frames.partition('-'); span = range(int(s), int(e or s) + 1)
    for role in a.role:
        kind, n = role.split(':'); n = int(n); atlas, fr = CS.load_orig(kind)[n]; d = a.out / f'{kind}-{n}'; d.mkdir(parents=True, exist_ok=True); rows = {}
        for q in fr:
            i = q['frame']
            if span and i not in span: continue
            x, y, w, h = q['rect']
            def put(label, im, size, pixel=False):
                f = f'{label}-{i}.png'; im.save(d / f); rows.setdefault(label, []).append(dict(image=f, name=str(i), size=list(size), pixel=pixel))
            put('原版', CS.image(CS.CAT / atlas).crop((x, y, x + w, y + h)), (w, h), True)
            hd = T.get((kind, n, i))
            if hd: put('高清版', Image.open(io.BytesIO(Z.read(hd))).convert('RGBA'), (w, h))
            for label, src in (('新稿', new), ('在用', use)):
                v = src.get(f'{kind}:{n}:{i}')
                if v: put(label, CS.hd_frame(v), v['logicalSize'])
        spec = d / 'spec.json'; spec.write_text(json.dumps(dict(title=role, mode='canvas', scale=a.scale, rows=[dict(label=k, items=v) for k, v in rows.items()]), ensure_ascii=False, indent=1), encoding='utf-8')
        subprocess.run([sys.executable, '-B', str(COMPARE), 'sheet', str(spec), str(a.out / f'{kind}-{n}.jpg')], check=True)
