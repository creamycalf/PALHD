"""Check the Li Xiaoyao registration and distinguish it from playback evidence."""

import hashlib
import json
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
HD = ROOT / 'resources/pal98-hd'
CATALOG = ROOT / 'resources/pal98-catalog'
QA = ROOT / 'qa/pc-remaster-stage1'


def load(path):
    return json.loads(path.read_text('utf8'))


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def relevant_frames(archive):
    return {f['id']: (group, f) for group in load(CATALOG / archive / 'manifest.json')['assets']
            for f in group['frames']}


def check_frame(key, entry, provenance, original):
    group, frame = original
    path = HD / entry['image']
    if entry['image'] not in provenance_cache:
        with Image.open(path) as image:
            provenance_cache[entry['image']] = image.size, sha(path)
    (width, height), png_sha = provenance_cache[entry['image']]
    assert entry['logicalSize'] == frame['sourceSize'], key
    assert entry['anchor'] == frame['anchor'], key
    x, y, w, h = entry['sourceRect']
    assert 0 <= x < x + w <= width and 0 <= y < y + h <= height, key
    asset_provenance = provenance[entry['image']]
    assert asset_provenance['sha256'] == png_sha, key
    if 'tint' in entry:
        assert entry['baseImageSHA256'] == png_sha, key
        assert root['tints'][entry['tint']], key
    else:
        assert asset_provenance['sourceChunkSHA256'] == group['sourceSHA256'], key
    if 'rawImageGenReferences' in asset_provenance:
        for donor_path, donor in asset_provenance['rawImageGenReferences'].items():
            assert donor['prompt'] and sha(HD / donor_path) == donor['sha256'], donor_path
    elif 'evidence' in asset_provenance and 'prompt' not in asset_provenance:
        source = ROOT / asset_provenance['evidence']
        for donor_path, donor in load(source)['donors'].items():
            assert sha(source.parent / donor_path) == donor['sha256'], donor_path
            assert sha(source.parent / donor['prompt']) == donor['promptSHA256'], donor_path
    else:
        assert asset_provenance['prompt'], key


def matching_tested_frames(manifest, run_dir):
    tested_path = run_dir / 'tested-manifest.json'
    if not tested_path.exists():
        return set(), 0
    tested = load(tested_path)['assets']
    run = load(run_dir / 'runtime.json')
    assert sha(tested_path) == run['manifestSHA256']
    assert run['mismatch'] == 0 and not run['errors']
    observed = {f"mgo:{d['chunk']}:{d['frame']}" for row in run['rows'] for d in row['draws']}
    fields = ('image', 'sourceRect', 'logicalSize', 'spriteBounds', 'anchor')
    matches = {key for key in observed if key in manifest and key in tested
               and all(manifest[key].get(field) == tested[key].get(field) for field in fields)}
    return matches, run['checks']


provenance_cache = {}
root = load(HD / 'manifest.json')
source_catalog = relevant_frames('mgo')
classification = load(QA / 'hero-role-classification.json')
scene_groups = [{**description, 'chunk': int(group)} for group, description in classification.items()
                if description['scope'].startswith('hero-')]
observed, opening_checks = matching_tested_frames(root['assets'], QA / 'verified-stage1-expanded')
route = load(QA / 'hero-native-route-replay/route.json')
assert route['state']['scene'] == 5 and route['state']['map'] == 1
assert route['state']['saveSlot'] == 0 and not route['errors']
assert route['measured']['mismatch'] == 0
route_draws = route['measured']['replacements']
tray_frames = [f'mgo:208:{frame}' for frame in range(16)]
for key in tray_frames:
    assert route_draws[key]['successes'] > 0, key
    assert route_draws[key]['image'] == root['assets'][key]['image'], key
injury = load(QA / 'injury-scene/runtime.json')
assert injury['entered']['scene'] == 175 and injury['trace']['mismatches'] == 0
assert not injury['errors']
for info in scene_groups:
    target = [key for key in source_catalog if key.startswith(f"mgo:{info['chunk']}:")]
    registered = [key for key in target if key in root['assets']]
    for key in registered:
        check_frame(key, root['assets'][key], root['provenance'], source_catalog[key])
    info['registered'] = registered
    blanks = {f'mgo:607:{frame}' for frame in range(4, 12)}
    info['originalEmpty'] = [key for key in target if key in blanks]
    assert all(key not in registered for key in info['originalEmpty'])
    info['originalFallback'] = [key for key in target if key not in root['assets'] and key not in blanks]
    info['observedNormalOpening'] = [key for key in target if key in observed]

battle = load(HD / 'battle-party/manifest.json')
battle_candidate_path = HD / 'battle-party/stage1-f0/candidate-registration.json'
battle_candidate = load(battle_candidate_path)
battle_runtime = load(QA / 'battle-f0/runtime.json')
assert battle_runtime['candidateSHA256'] == sha(battle_candidate_path)
assert not battle_runtime['missing']
assert all(result['mismatch'] == 0 and not result['errors'] for result in battle_runtime['results'])
for key, original in relevant_frames('f').items():
    if key.startswith('f:0:'):
        entry = battle['assets'][key]
        check_frame(key, entry, battle['provenance'], original)
        assert all(entry[field] == value for field, value in battle_candidate['assets'][key].items()
                   if field != 'review'), key

source = load(ROOT / 'engine/source-manifest.json')
assert all(sha(ROOT / 'engine/sdlpal' / path) == digest for path, digest in source['files'].items())
runtime_sha = sha(ROOT / 'resources/pal98-runtime.zip')
assert runtime_sha == '95855d5c5471ef32389c0e9bd2427b19bfa909af8d17f0ca28a80470196be1ff'
summary = {
    'sceneGroups': scene_groups,
    'registeredSceneFrames': sum(len(info['registered']) for info in scene_groups),
    'fallbackSceneFrames': sum(len(info['originalFallback']) for info in scene_groups),
    'emptyOriginalSceneFrames': sum(len(info['originalEmpty']) for info in scene_groups),
    'normalOpeningNewArtFrames': sorted(observed & {key for info in scene_groups for key in info['registered']}),
    'normalOpeningBufferChecks': opening_checks,
    'normalRouteToYuhang': {
        'observedTrayFrames': tray_frames,
        'checks': route['measured']['checks'],
        'evidence': 'hero-native-route-replay/route.json',
    },
    'isolatedInjuryChapter': {
        'observedFrames': sorted(int(frame.rsplit(':', 1)[-1]) for frame in injury['trace']['frames']),
        'checks': injury['trace']['checks'],
        'evidence': 'injury-scene/runtime.json',
    },
    'isolatedBattleObservedFrames': battle_runtime['observed'],
    'isolatedBattleBufferChecks': sum(result['checks'] for result in battle_runtime['results']),
    'sourceFiles': len(source['files']),
    'runtimeZipSHA256': runtime_sha,
    'rootManifestSHA256': sha(HD / 'manifest.json'),
}
(QA / 'hero-stage1-audit.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), 'utf8')
print(json.dumps({k: v for k, v in summary.items() if k != 'sceneGroups'}, ensure_ascii=False))
