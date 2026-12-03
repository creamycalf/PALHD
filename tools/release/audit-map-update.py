"""Verify original game/source invariants and HD map file provenance."""
from pathlib import Path
import hashlib
import json
from PIL import Image

root=Path(__file__).resolve().parents[2]
sha=lambda p: hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
source=json.loads((root/'engine/source-manifest.json').read_text('utf8'))
changed=[name for name,digest in source['files'].items() if sha(root/'engine/sdlpal'/name)!=digest]
assert not changed,changed
runtime=sha(root/'resources/pal98-runtime.zip')
assert runtime=='95855d5c5471ef32389c0e9bd2427b19bfa909af8d17f0ca28a80470196be1ff'
segments=json.loads((root/'resources/pal98-hd/scenes/manifest.json').read_text('utf8'))['segments']
active=[s for s in segments if s['active']]
for s in active:
    path=root/'resources/pal98-hd'/s['image']
    assert sha(path)==s['sha256'],s['id']
    with Image.open(path) as image:
        assert list(image.size)==s['generatedSize'],s['id']
        assert image.width>=s['width'] and image.height>=s['height'],s['id']
    reference=json.loads((root/f"resources/pal98-reference/map-{s['map']}.json").read_text('utf8'))
    assert reference['sourceMapChunkSHA256']==s['sourceMapChunkSHA256'],s['id']
report=dict(upstreamFilesChecked=len(source['files']),changedUpstreamFiles=changed,
            runtimeDataSHA256=runtime,activeRegions=len(active),
            mapsWithActiveRegions=sorted({s['map'] for s in active}),
            allActiveImagesAtLeastNativeResolution=True,activeImageHashesMatch=True,
            note='Registration and these invariants do not certify whole-map visual alignment or a complete playthrough.')
(root/'qa/map-update-invariants.json').write_text(json.dumps(report,indent=2),'utf8')
print(json.dumps(report,indent=2))
