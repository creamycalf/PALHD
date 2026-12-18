"""Package approved input sheets unchanged and audit original NPC event links."""
import hashlib
import json
import struct
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
HD = ROOT / 'resources/pal98-hd'
EVIDENCE = ROOT / 'plan/inventory/立绘人物'
OUT = EVIDENCE / 'P20'
sys.path.insert(0, str(ROOT / 'pal-25d/tools'))
import check_candidate as candidate


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def package(n):
    base = HD / f'actors/named-2026-12-06/mgo{n}-rule19-v2.png'
    name = f'P20-mgo{n}-v2-baseline'
    tool = ROOT / 'pal-25d/tools/check_candidate.py'
    subprocess.run([sys.executable, str(tool), 'sheet', str(base), '--mgo', str(n),
                    '--grid', '3x4', '--name', name], check=True)
    check_dir = ROOT / 'pal-25d/data/candidate-check'
    report = read(check_dir / f'{name}.json')
    for ext in ('json', 'jpg'):
        (OUT / f'{name}.{ext}').write_bytes((check_dir / f'{name}.{ext}').read_bytes())
    atlas, originals = candidate.CS.load_orig('mgo')[n]
    sheet = Image.open(base).convert('RGBA')
    folder = OUT / f'mgo{n}-v2-baseline'
    folder.mkdir(exist_ok=True)
    frames = []
    for original in originals:
        i = original['frame']
        row, col = divmod(i, 3)
        cell = [round(col * sheet.width / 3), round(row * sheet.height / 4),
                round((col + 1) * sheet.width / 3), round((row + 1) * sheet.height / 4)]
        frame = sheet.crop(cell)
        path = folder / f'frame{i:02d}.png'
        frame.save(path)
        assert Image.open(path).tobytes() == sheet.crop(cell).tobytes()
        frames.append({'frame': i, 'image': path.relative_to(ROOT).as_posix(),
                       'sheetCell': cell, 'sha256': sha(path), 'originalAnchor': original['anchor'],
                       'originalLogicalSize': original['sourceSize']})
    assert len(frames) == report['frames'] == 12
    write(folder / 'baseline.json', {'source': base.relative_to(ROOT).as_posix(), 'sourceSHA256': sha(base),
                                     'originalAtlas': atlas, 'status': 'unrepaired baseline',
                                     'runtimeMapping': False, 'frames': frames,
                                     'gaitFlags': [int(i) for i, r in report['results'].items()
                                                   if '迈步' in r['flags']]})


def audit_events():
    original = ROOT / 'resources/pal98-runtime/sss.mkf'
    raw = original.read_bytes()

    def chunk(index):
        start, end = struct.unpack_from('<II', raw, 4 * index)
        return raw[start:end]

    events, scenes, _, messages, instructions = [chunk(i) for i in range(5)]
    code = list(struct.iter_unpack('<4H', instructions))
    links = defaultdict(list)
    for scene in range(len(scenes) // 8 - 1):
        map_number, _, _, first = struct.unpack_from('<4H', scenes, scene * 8)
        last = struct.unpack_from('<H', scenes, (scene + 1) * 8 + 6)[0]
        for event in range(first, last):
            record = struct.unpack_from('<16H', events, event * 32)
            for mode, entry in zip(('trigger', 'auto'), record[4:6]):
                if not entry or not record[8]:
                    continue
                for index, (opcode, portrait, _, _) in enumerate(code[entry:entry + 80], entry):
                    if opcode in (0, 1, 2, 3):
                        break
                    if opcode in (0x3c, 0x3d) and portrait:
                        links[portrait].append(dict(scene=scene + 1, map=map_number, event=event + 1,
                                                    mgo=record[8], scriptEntry=entry, portraitScript=index, mode=mode))
    labels = read(ROOT / 'plan/inventory/portrait-dialogue-evidence.json')
    queue = read(ROOT / 'plan/queue/C1-bible.json')
    skipped = {74, 85}
    rows = []
    for unit in sorted(queue, key=lambda u: u['order']):
        if unit['status'] != 'deferred':
            continue
        target = unit['target']
        rgm = target['rgm']
        row = dict(id=unit['id'], order=unit['order'], name=target['name'], rgm=rgm)
        if unit.get('category') == 'hero' or skipped.intersection(rgm):
            rows.append(dict(row, status='第23条主角跳过'))
            continue
        row.update(existingMgo=target.get('mgo', []),
                   portraitLabels={i: labels.get(str(i), []) for i in rgm},
                   originalEventLinks={i: links[i] for i in rgm},
                   status='立绘归属与事件对象线索已列，未据此认定mgo身份')
        rows.append(row)
    write(OUT / 'C1-deferred-event-audit.json', {'originalSHA256': sha(original),
          'scope': '直线事件片段，未追踪跳转；同事件内其他说话人不能归给事件对象', 'units': rows})
    print('C1:', sum('existingMgo' in r for r in rows), 'NPC evidence rows')


OUT.mkdir(exist_ok=True)
for group in (99, 526):
    package(group)
audit_events()
