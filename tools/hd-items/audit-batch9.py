"""Audit ABC65-72 original geometry, raw image bytes, and matching native playback."""
from pathlib import Path
import hashlib
import json
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
HD = ROOT / 'resources/pal98-hd'
CAT = ROOT / 'resources/pal98-catalog'
PACK = HD / 'enemy-battle'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
m = json.loads((PACK / 'manifest.json').read_text('utf8'))
raw_files = json.loads((PACK / 'batch9-raw-sources.json').read_text('utf8'))
catalog = json.loads((CAT / 'abc/manifest.json').read_text('utf8'))
images, frames, native = {}, [], []
geometry_keys = ['image', 'sourceRect', 'logicalSize', 'spriteBounds', 'anchor']
for g in catalog['assets']:
    if not 65 <= g['chunk'] <= 72:
        continue
    source = Image.open(CAT / g['atlas']).convert('RGBA')
    report_path = ROOT / f"qa/abc-{g['chunk']}-native-report.json"
    report = json.loads(report_path.read_text('utf8'))
    assert not report['missing'] and not report['errors']
    assert report['invariance']['mismatches'] == 0 and report['invariance']['checked'] > 20
    assert report['presentation']['stats']['overflows'] == 0
    native.append({**{k: report[k] for k in ['abc', 'team', 'expectedActiveFrames', 'observed', 'invariance']},
                   'reportSHA256': sha(report_path)})
    for f in g['frames']:
        a = m['assets'][f['id']]
        x, y, w, h = f['rect']
        original = source.crop((x, y, x+w, y+h))
        bounds = original.getchannel('A').getbbox()
        assert a['logicalSize'] == f['sourceSize'] and a['anchor'] == f['anchor']
        assert a['spriteBounds'] == [bounds[0], bounds[1], bounds[2]-bounds[0], bounds[3]-bounds[1]]
        assert report['art']['registration'][f['id']] == {k: a[k] for k in geometry_keys}
        image = HD / a['image']
        provenance = m['provenance'][a['image']]
        digest = sha(image)
        assert digest == provenance['sha256'] == report['art']['images'][a['image']]
        assert provenance['sourceChunkSHA256'] == g['sourceSHA256']
        assert image.with_suffix('.prompt.txt').read_text('utf8') == provenance['prompt']
        raw = Path(raw_files[image.name])
        assert sha(raw) == digest
        with Image.open(image) as im:
            assert im.mode == 'RGBA' and im.getchannel('A').getextrema()[0] == 0
            sx, sy, sw, sh = a['sourceRect']
            assert sx >= 0 and sy >= 0 and sw > 0 and sh > 0
            assert sx+sw <= im.width and sy+sh <= im.height
            assert im.crop((sx, sy, sx+sw, sy+sh)).getchannel('A').getbbox()
        assert f['frame'] in report['observed']
        images[a['image']] = {'sha256': digest, 'rawSource': str(raw), 'rawBytesMatch': True}
        a['review'] = 'canvas-reviewed; matching native art/playback in verification-batch9.json; normal-story encounter pending'
        frames.append({'id': f['id'], 'logicalSize': a['logicalSize'], 'anchor': a['anchor'],
                       'sourceRGBA_SHA256': hashlib.sha256(original.tobytes()).hexdigest(), 'observedInNativeBattle': True})
assert len(frames) == 23 and len(images) == 8
hashes = {f['id']: f['sourceRGBA_SHA256'] for f in frames}
for target, source in [(4, 1), (5, 2), (6, 3)]:
    a, b = f'abc:67:{target}', f'abc:67:{source}'
    assert hashes[a] == hashes[b] and m['assets'][a] == m['assets'][b]
report = dict(frames=frames, images=images, nativeBattles=native, registeredSlots=23,
              distinctOriginalPoses=20, originalSizesAnchorsAndBoundsUnchanged=True,
              nativeReportsMatchCurrentArt=True,
              notes=['All 23 native slots played, including three exact Phoenix duplicate slots.',
                     'Original battle rules, enemies and AI unchanged; high-HP isolated QA does not accept normal-story encounters or balance.'])
(PACK / 'verification-batch9.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), 'utf8')
(PACK / 'manifest.json').write_text(json.dumps(m, ensure_ascii=False, indent=2), 'utf8')
print(json.dumps({'registeredSlots':23, 'distinctOriginalPoses':20, 'rawImagesVerified':8,
                  'nativeBattles':8, 'nativeFrameChecks':sum(r['invariance']['checked'] for r in native)}, indent=2))
