"""Read-only map archive and actor coverage audit. Outputs only counts, IDs and test evidence."""
import collections
import json
import re
import zipfile

import ext_import as ext
import hero_book as book


def maps(z):
    ids={m['map'] for m in ext.load(ext.ROOT/'plan/inventory/maps.json')['maps']}
    index=collections.defaultdict(lambda:collections.defaultdict(set))
    for name in z.namelist():
        m=re.fullmatch(r'hd2d_pack/map/(\d{4})/(g/)?(\d+_\d+)\.(avif|webp|a\.png)',name)
        if not m:
            continue
        n=int(m[1])
        kind=(m[2] or '')+m[4]
        if m[3] in index[n][kind]:
            raise ValueError('duplicate '+name)
        index[n][kind].add(m[3])
    if set(index)!=ids:
        raise ValueError('different map IDs')
    rows=[]
    for n,d in sorted(index.items()):
        tiles=d['avif']
        if not tiles or d['g/webp']-tiles or d['a.png']-tiles:
            raise ValueError(f'incomplete pairs {n}')
        if f'hd2d_pack/map/{n:04d}/lights.txt' not in z.NameToInfo:
            raise ValueError(f'missing lights {n}')
        rows.append(dict(map=n,tiles=len(tiles),alpha=len(d['a.png']),missingDepth=len(tiles-d['g/webp'])))
    return dict(count=len(rows),tiles=sum(r['tiles'] for r in rows),alpha=sum(r['alpha'] for r in rows),
                over64MiB4x=sum(r['tiles']>64 for r in rows),
                over64MiB3x=sum(r['tiles']*384**2*4>64*1024**2 for r in rows),
                missingDepth={r['map']:r['missingDepth'] for r in rows if r['missingDepth']},rows=rows)


def sprites():
    original=ext.check_sprites.load_orig()
    active=ext.check_sprites.load_assets()
    queue=ext.load(ext.ROOT/'plan/queue/C2-sprites.json')
    plain={u['target']['mgo'] for u in queue if u.get('category')=='npc-plain'}
    missing,partial=[],[]
    for n,(_,frames) in original.items():
        entries=[active.get(f['id'],{}) for f in frames]
        live=[a for a in entries if a.get('image') and not a.get('disabled') and (ext.HD/a['image']).is_file()]
        if not live:
            missing.append(n)
        elif len(live)<len(frames):
            partial.append(n)
    return dict(catalog=len(original),plain=len(plain),missing=missing,partial=partial,
                missingPlain=sorted(plain.intersection(missing)),partialPlain=sorted(plain.intersection(partial)),
                outsideCatalog=sorted(plain.difference(original)))


def frames():
    archive=(ext.extract.SRC/'mgo.mkf').read_bytes()
    people,_=book.sources()
    originals=ext.check_sprites.load_orig()
    counts={}
    for n in people:
        raw=ext.extract.yj2(ext.extract.chunk(archive,n))
        count=ext.extract.u16(raw)-1
        if [f['frame'] for f in originals[n][1]]!=list(range(count)):
            raise ValueError(f'catalog mismatch {n}')
        counts[n]=count
    return dict(groups=len(counts),frames=sum(counts.values()),
                identityOrUsePending=sorted(n for n,v in people.items() if v=='待核'),
                priorityFrames=sum(counts[n] for n in [208,228,361,3]))


if __name__=='__main__':
    with zipfile.ZipFile(ext.PACK) as z:
        report=dict(maps=maps(z),actors=sprites(),book=frames())
    print(json.dumps(report,ensure_ascii=False,indent=2))
