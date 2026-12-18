"""Local-only PAL98 HD importer. Export and verification never change live mappings."""
import argparse
import hashlib
import io
import json
import re
import sys
import zipfile
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'pal-25d/tools'))
sys.path.insert(0, str(ROOT / 'tools/hd-reference'))
import check_region
import check_sprites
import extract

HD = ROOT / 'resources/pal98-hd'
EXT = HD / 'ext'
PACK = Path('D:/Game/app/仙剑98高清资源包.pal98pak')
FP = ROOT / 'pal-25d/qa/external/pal98hd-eval-2026-12-14/指纹对照表.json'
LOCK = ROOT / 'plan/locks/manifest.lock'
SIZE = 128
ORIGIN = (16, 32)


def load(path):
    return json.loads(path.read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    if path.exists() and path.read_bytes() == data:
        return
    with path.open('xb') as f:
        f.write(data)


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, default=lambda v: v.item()) + '\n').encode()


@contextmanager
def locked(path, window):
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    with LOCK.open('x', encoding='utf8') as f:
        f.write(window + datetime.now().strftime(' %Y-%m-%d %H:%M:%S'))
    try:
        old = path.read_bytes()
        manifest = json.loads(old)
        yield manifest
        if manifest != json.loads(old):
            write(EXT / 'history' / (sha(old)+'.json'), old)
            tmp = path.with_suffix('.a1.tmp')
            write(tmp, encode(manifest))
            if old != path.read_bytes():
                raise RuntimeError('manifest changed')
            tmp.replace(path)
    finally:
        LOCK.unlink()


def member(z, name):
    info = z.getinfo(name)
    if not 0 < info.file_size <= 8*1024**2:
        raise ValueError(name)
    return z.read(info)


def unpack(z, n, directory):
    prefix = f'hd2d_pack/map/{n:04d}/'
    names = [k[len(prefix):] for k in z.namelist() if k.startswith(prefix)]
    files = {}
    for name in names:
        if not re.fullmatch(r'(?:\d+_\d+\.(?:avif|a\.png)|g/\d+_\d+\.webp|lights\.txt)', name):
            continue
        if name in files:
            raise ValueError('duplicate '+name)
        data = member(z, prefix+name)
        if name != 'lights.txt':
            size = 128 if name.endswith('webp') else 512
            with Image.open(io.BytesIO(data)) as im:
                if im.size != (size, size) or (name.endswith('.png') and im.mode!='L'):
                    raise ValueError(name)
                im.load()
        write(directory/name, data)
        files[name] = sha(data)
    tiles = {k[:-5] for k in files if k.endswith('.avif')}
    if not tiles or 'lights.txt' not in files:
        raise ValueError('incomplete map')
    if any(f'g/{k}.webp' not in files for k in tiles):
        fallback_depth(n)
    for name in list(files):
        if name.endswith('.a.png'):
            k=name[:-6]
            if k not in tiles:
                raise ValueError('orphan alpha plane')
            with Image.open(directory/(k+'.avif')) as base, Image.open(directory/name) as alpha:
                rgba=base.convert('RGBA')
                rgba.putalpha(alpha)
                buf=io.BytesIO()
                rgba.save(buf,'PNG')
                write(directory/(k+'.png'),buf.getvalue())
                files[k+'.png']=sha(buf.getvalue())
    return files, sorted(tiles)


def fallback_depth(n):
    path=ROOT/f'pal-25d/data/map{n}-depth.png'
    meta=load(path.with_suffix('.json'))
    raw=extract.chunk((extract.SRC/'map.mkf').read_bytes(),n)
    if (meta['map']!=n or meta['size']!=[2048,2048] or
            sha(raw)!=meta['sourceMapChunkSHA256'] or sha(path.read_bytes())!=meta['outputSHA256']):
        raise ValueError('invalid fallback depth')
    return path.relative_to(ROOT).as_posix()


def position(stem, layout):
    a, b = map(int, stem.split('_'))
    x, y = (a,b) if layout['axis']=='xy' else (b,a)
    dx, dy = layout['offset']
    return x*SIZE+dx, y*SIZE+dy


def choose_layout(tiles, directory, ref):
    # Compare each hypothesis over the same world extent. Ignore the padded exterior.
    if len(tiles) != 289:
        raise ValueError('unexpected map 1 grid')
    ref = np.array(ref.crop((16,32,2064,2080)).convert('L'), float)
    candidates = []
    for axis in ('xy','yx'):
        world = Image.new('L', (2176,2176))
        for k in tiles:
            with Image.open(directory/(k+'.avif')) as im:
                world.paste(im.convert('L').resize((128,128)), position(k, dict(axis=axis, offset=(0,0))))
        for dx,dy in [(0,0),(-16,-32),(-16,0),(0,-32),(-16,-8),(-32,-32)]:
            x,y = -dx,-dy
            t = np.array(world.crop((x,y,x+2048,y+2048)),float)
            corr = check_region.ncc(ref, t)
            edges = check_region.ncc(np.hypot(*np.gradient(ref)), np.hypot(*np.gradient(t)))
            candidates.append(dict(axis=axis, offset=[dx,dy], gray=corr, edge=edges, score=corr+edges))
    candidates.sort(key=lambda t:t['score'], reverse=True)
    if candidates[0]['score'] - candidates[1]['score'] < .03:
        raise ValueError('ambiguous map coordinates')
    return candidates


def verify(n, directory, tiles, ref, layout, files):
    # Keep the original checker's 2x evaluation resolution. No 1x intermediate or warping.
    world = Image.new('RGB', (4096,4096))
    for k in tiles:
        x,y = position(k, layout)
        name=k+'.png' if k+'.png' in files else k+'.avif'
        with Image.open(directory/name) as im:
            tile=im.resize((256,256),Image.Resampling.LANCZOS)
            world.paste(tile,(2*x,2*y),tile if tile.mode=='RGBA' else None)
    dest = directory/'check-2x.png'
    buf = io.BytesIO()
    world.save(buf, 'PNG', compress_level=1)
    write(dest, buf.getvalue())
    region = dict(id=f'ext-map{n}', image=dest.as_posix(), x=0,y=0,width=2048,height=2048)
    result, sheet = check_region.check(region,ref,np.ones((2048,2048),bool))
    sheet.thumbnail((1600,1600))
    buf = io.BytesIO()
    sheet.save(buf,'JPEG',quality=92)
    write(directory/'overlay.jpg',buf.getvalue())
    return result


def calibrate(z, n):
    directory = EXT / f'map/{n:04d}'
    if n != 1:
        proof = load(EXT/'map/0001/registration.json')
        if proof['check']['verdict'] != 'pass' or proof['pack'] != signature(z):
            raise ValueError('map 1 has not passed registration for this pack')
    files, tiles = unpack(z,n,directory)
    ref = Image.open(check_region.REF/f'map-{n}-composite-full.png').convert('RGB')
    choices = choose_layout(tiles,directory,ref) if n==1 else [proof['layouts'][0]]
    layout = choices[0]
    result = verify(n,directory,tiles,ref,layout,files)
    raw = extract.chunk((extract.SRC/'map.mkf').read_bytes(),n)
    records = []
    for k in tiles:
        x,y = position(k,layout)
        name=k+'.png' if k+'.png' in files else k+'.avif'
        image = f'ext/map/{n:04d}/{name}'
        prompt = (directory/(k+'.prompt.txt'))
        write(prompt, f'外部原图，未生图或改绘。来源 hd2d_pack/map/{n:04d}/{k}.avif\n参考 map-{n}-composite-full.png\n'.encode())
        records.append(dict(id=f'ext-map{n}-{k}',map=n,image=image,x=x,y=y,width=128,height=128,
                            source='pal98hd',active=False,feather=0,pixelsPerLogicalPixel=[4,4],
                            generatedSize=[512,512],sha256=files[name],sourceMapChunkSHA256=sha(raw),
                            depth=f'ext/map/{n:04d}/g/{k}.webp' if f'g/{k}.webp' in files else None,
                            promptFile=prompt.relative_to(HD).as_posix()))
    report = dict(map=n,pack=signature(z),worldOriginInFull=ORIGIN,layouts=choices,
                  files=files,check=result,decodedBytes=len(records)*512**2*4,segments=records)
    if any(not r['depth'] for r in records):
        report['fallbackWorldDepth']=fallback_depth(n)
        for r in records:
            if not r['depth']:
                r['fallbackWorldDepth']=report['fallbackWorldDepth']
    write(directory/'registration.json',encode(report))
    return report


def signature(z):
    return sha(encode([(k.filename,k.CRC,k.file_size) for k in z.infolist() if k.filename.startswith('hd2d_pack/map/')]))


def update_map(report, manifest, activate=False, reviewed=False):
    n, rows = report['map'], report['segments']
    if report['check']['verdict']!='pass' or not rows:
        raise ValueError('failed or unknown registration')
    if activate and (not reviewed or 4*512**2*len(rows)>64*1024**2):
        raise ValueError('visual review or memory budget unsatisfied')
    old = {s['id']:s for s in manifest['segments']}
    for row in rows:
        prev = old.get(row['id'])
        if prev and dict(prev, active=False)!=row:
            raise ValueError('conflicting map segment')
        if activate and not prev:
            raise ValueError('register all tiles first')
    if activate:
        ids = {s['id'] for s in rows}
        for s in manifest['segments']:
            if s['map']==n:
                s['active']=s['id'] in ids
    else:
        manifest['segments'].extend(s.copy() for s in rows if s['id'] not in old)


def sprite(z,n):
    originals = check_sprites.load_orig()[n][1]
    rows = {r['frame']:r for r in load(FP) if r['arc']=='mgo' and r['chunk']==n}
    assets = {}
    for frame in originals:
        i = frame['frame']
        row = rows[i]
        source = row['hd']
        if not source or not re.fullmatch(r'hd2d_pack/[0-9a-f]{16}\.webp',source) or source!=f"hd2d_pack/{row['key']}.webp":
            raise ValueError(f'missing fingerprint {n}:{i}')
        data = member(z,source)
        with Image.open(io.BytesIO(data)) as im:
            im.load()
            w,h = im.size
        lw,lh = frame['sourceSize']
        if [lw,lh]!=[row['w'],row['h']]:
            raise ValueError('original size mismatch')
        image = f'ext/sprite/{n:04d}/{i:03d}.webp'
        write(HD/image,data)
        write((HD/image).with_suffix('.prompt.txt'),f'外部原图，未改绘。来源 {source}，原版 mgo:{n}:{i}\n'.encode())
        assets[f'mgo:{n}:{i}'] = dict(image=image,source='pal98hd',role='npc-temp',original=source,
            sha256=sha(data),sourceRect=[0,0,w,h],logicalSize=[lw,lh],spriteBounds=[0,0,lw,lh],anchor=frame['anchor'])
    if not assets:
        raise ValueError('empty sprite')
    write(EXT/f'sprite/{n:04d}/candidate.json',encode(assets))
    return assets


def allow_npc(n, queue, existing, reviewed):
    if n in (100,129) or not reviewed or not any(
            r['target'].get('mgo')==n and r.get('category')=='npc-plain' for r in queue):
        raise ValueError('unverified identity or protected character')
    if any(k.startswith(f'mgo:{n}:') for k in existing):
        raise ValueError('existing HD set')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['map','register','activate','sprite','enable-npc'])
    p.add_argument('number',type=int)
    p.add_argument('--pack',type=Path,default=PACK)
    p.add_argument('--reviewed',action='store_true',help='Identity or map contents visually verified')
    p.add_argument('--window',default='仙剑98重制-A1-配套工具-01')
    a=p.parse_args()
    n=a.number
    with zipfile.ZipFile(a.pack) as z:
        if a.mode in ('sprite','enable-npc'):
            if a.mode=='enable-npc':
                queue=load(ROOT/'plan/queue/C2-sprites.json')
                allow_npc(n,queue,check_sprites.load_assets(),a.reviewed)
            assets=sprite(z,n)
            if a.mode=='enable-npc':
                with locked(HD/'actors/npc/manifest.json',a.window) as manifest:
                    allow_npc(n,queue,check_sprites.load_assets(),a.reviewed)
                    manifest['assets'].update(assets)
            print(n,len(assets),'frames')
            return
        if n not in {m['map'] for m in load(ROOT/'plan/inventory/maps.json')['maps']}:
            p.error('map number')
        report=calibrate(z,n)
        print(report['layouts'][0],len(report['segments']),report['decodedBytes'])
        print({k:v for k,v in report['check'].items() if k!='bad'})
        if report['check']['verdict']!='pass':
            raise SystemExit(2)
        if a.mode!='map':
            with locked(HD/'scenes/manifest.json',a.window) as manifest:
                update_map(report,manifest,a.mode=='activate',a.reviewed)


if __name__=='__main__':
    main()
