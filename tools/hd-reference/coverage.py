"""Honest resource coverage audit; reference exports never count as HD art."""
from pathlib import Path
import json
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];HD=ROOT/'resources/pal98-hd';CAT=ROOT/'resources/pal98-catalog'
main=json.loads((HD/'manifest.json').read_text('utf8'));assets=dict(main['assets'])
for pack in main.get('packs',[]):
    path=HD/pack
    if path.exists():assets.update(json.loads(path.read_text('utf8')).get('assets',{}))
vector={f'data:9:{i}' for i in range(71) if i not in range(48,53)}|{f'data:12:{i}' for i in range(3)}|{'fbp:0:0','fbp:1:0'}
categories={}
for archive in ['mgo','rgm','ball','abc','f','fire','data','fbp']:
    original=json.loads((CAT/archive/'manifest.json').read_text('utf8'));ids=[f['id'] for g in original['assets'] for f in g['frames']]
    empty=[]
    for group in original['assets']:
        with Image.open(CAT/group['atlas']) as image:
            alpha=image.convert('RGBA').getchannel('A')
            for frame in group['frames']:
                x,y,w,h=frame['rect']
                if alpha.crop((x,y,x+w,y+h)).getbbox() is None:empty.append(frame['id'])
    empty_set=set(empty);visible=[i for i in ids if i not in empty_set]
    generated=[i for i in visible if i in assets];drawn=[i for i in visible if i in vector];missing=[i for i in visible if i not in assets and i not in vector]
    categories[archive]={'originalFrames':len(ids),'visibleFrames':len(visible),'emptyFrames':len(empty),'empty':empty,'generatedFrames':len(generated),'vectorFrames':len(drawn),'remainingFrames':len(missing),'remaining':missing}
scenes=json.loads((HD/'scenes/manifest.json').read_text('utf8'))['segments']
report={'categories':categories,'maps':{'totalOriginalMaps':223,'mapsWithActiveRegions':sorted({s['map'] for s in scenes if s['active']}),'activeRegions':len([s for s in scenes if s['active']]),'fullMapWalkthroughsCompleted':0},
    'limitations':['Active region does not mean complete map coverage or approved collision/occlusion alignment.','Generated frames still require in-game animation review; registration is not acceptance.','RNG/AVI cinematics and private-use font glyphs are not counted in these frame catalogs.','No end-to-end whole-game playthrough completed.']}
(HD/'coverage.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print(json.dumps({k:{key:value for key,value in v.items() if key not in ['remaining','empty']} for k,v in categories.items()},indent=2));print(report['maps'])
