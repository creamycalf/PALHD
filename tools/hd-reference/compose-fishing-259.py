"""Build a QA candidate from immutable ImageGen actors and original MGO259 pixels."""
import argparse
from pathlib import Path
import hashlib
import json

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / 'resources/pal98-catalog'
HD = ROOT / 'resources/pal98-hd'
OUTPUT = HD / 'actors/stage1-fishing-259'
QA = ROOT / 'qa/pc-remaster-stage1/story-catalog'
SCALE = 4
SHADOW_COLORS = [(0, 16, 8), (20, 36, 40)]
FISH_COLORS = [
    (40, 28, 20), (52, 40, 28), (60, 40, 24), (64, 52, 36),
    (72, 52, 32), (72, 64, 44), (84, 76, 56), (88, 52, 28),
    (88, 68, 44), (100, 64, 36), (112, 52, 32), (112, 76, 48),
    (132, 64, 40), (120, 148, 156),
]

# (xmin, ymin, ymax) delimit the native person. The exact crossing strokes
# near the hand and knees are explicit spans indexed in the original bitmap.
BODY_BANDS = [
    (85, 39, 86), (83, 50, 87), (76, 55, 93), (81, 56, 96),
    (81, 56, 96), (81, 56, 96), (80, 56, 96), (75, 56, 96),
    (80, 56, 96),
] + [(80, 56, 96)] * 12 + [
    (76, 55, 93), (79, 50, 86), (81, 39, 86),
] + [(85, 36, 86)] * 3

# Inclusive x endpoints by row. Pixels are copied from the original atlas.
ROD_OVERLAPS = {
    0: {58: (85, 85), 59: (85, 85), 60: (85, 85), 61: (86, 86),
        62: (86, 86), 63: (86, 86), 64: (87, 87), 65: (87, 87)},
    1: {75: (84, 84), 76: (80, 84)},
    2: {77: (70, 83), 79: (81, 83), 80: (77, 80), 81: (70, 76)},
    3: {81: (83, 84), 82: (81, 84), 83: (79, 83), 84: (81, 82)},
    4: {81: (87, 88), 82: (84, 86), 83: (83, 84), 84: (81, 82),
        85: (79, 80), 86: (85, 85), 87: (84, 87), 88: (82, 83)},
    6: {77: (87, 87), 79: (78, 80), 88: (83, 84), 89: (80, 82)},
    7: {64: (70, 80), 65: (70, 77), 66: (78, 80), 67: (81, 83),
        68: (84, 85), 69: (86, 88), 70: (89, 90), 71: (91, 92),
        72: (70, 75), 74: (79, 87)},
    8: {79: (80, 80)},
    21: {55: (79, 79), 56: (80, 81), 57: (82, 82), 58: (83, 83),
         59: (84, 84)},
    22: {53: (79, 79), 54: (79, 79)},
    23: {39: (81, 81), 40: (81, 81), 41: (81, 81), 42: (81, 81),
         43: (81, 81)},
}
ROD_OVERLAPS[5] = ROD_OVERLAPS[4]
for index in range(9, 21):
    ROD_OVERLAPS[index] = {79: (79, 80)}

# Original rod endpoint to the person-side of every frame. Used in QA to
# reject an HD pose whose fist remains visibly detached from the endpoint.
GRIPS = [
    (87, 64), (85, 76), (84, 77), (85, 81), (88, 81), (88, 81),
    (81, 79), (76, 72), (81, 79),
] + [(81, 79)] * 12 + [(85, 59), (80, 54), (82, 43)] + [(90, 37)] * 3

SHEETS = [
    ('frames-0-2-body-v2', (0, 1), 3, None),
    ('frame-2-body-v3', (2,), 1, None),
    ('frames-3-5-body-v1', (3, 4, 5), 3, None),
    ('frames-6-8-body-v1', (6, 7, 8), 3, None),
    ('frames-9-18-body-v1', tuple(range(9, 19)), 1, 0),
    ('frames-19-20-body-v1', (19, 20), 2, None),
    ('frames-21-23-body-v1', (21, 22, 23), 3, None),
    ('frames-24-26-body-v1', (24, 25, 26), 3, 0),
]
# Match the original grip without changing the source sprite's coordinates,
# mask, feet baseline, or the full registered geometry.
DONOR_LEFT = {2: 78, 6: 79, 8: 79}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def palette_matches(frame, colors):
    result = np.zeros(frame.shape[:2], dtype=bool)
    for color in colors:
        result |= np.all(frame[:, :, :3] == color, axis=2)
    return result


def masks(frame, index):
    alpha = frame[:, :, 3] != 0
    yy, xx = np.indices(alpha.shape)
    shadow = alpha & palette_matches(frame, SHADOW_COLORS)
    xmin, ymin, ymax = BODY_BANDS[index]
    body = alpha & ~shadow & (xx >= xmin) & (yy >= ymin) & (yy <= ymax)
    for line, (start, end) in ROD_OVERLAPS.get(index, {}).items():
        body[line, start:end + 1] = False
    if index >= 24:
        # Vertical fishing line traverses the left sleeve. Below it, only
        # visible fish and droplets go in front of the HD character.
        body[36:52, 88] = False
        body[36, 91] = False
        fish = (yy >= 52) & (yy <= 76) & (xx >= 82) & (xx <= 103)
        fish &= (yy >= 55) | (xx <= 90)
        body[fish & palette_matches(frame, FISH_COLORS)] = False
        if index in (24, 26):
            # These five grey patches follow the fish tail. Frame 25 shows
            # the exposed trouser pixels at the same coordinates.
            for x, y in ((94, 69), (92, 70), (94, 73), (95, 73), (96, 73)):
                body[y, x] = False
        else:
            body[72, 85:88] = False  # The left-swept tail's grey trailing edge.
    gear = alpha & ~(body | shadow)
    assert np.array_equal(body | gear | shadow, alpha)
    return body, gear, shadow


def bbox(mask):
    ys, xs = np.where(mask)
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def render_native(frame, mask):
    layer = frame.copy()
    layer[~mask] = 0
    return Image.fromarray(layer).resize(
        (frame.shape[1] * SCALE, frame.shape[0] * SCALE), Image.Resampling.NEAREST
    )


def load_donors():
    donors = {}
    provenance = {}
    for name, frame_ids, columns, fixed_column in SHEETS:
        path = OUTPUT / (name + '.png')
        prompt = OUTPUT / (name + '.prompt.txt')
        image = Image.open(path).convert('RGBA')
        source_hash = sha(path)
        provenance[path.name] = {'sha256': source_hash, 'prompt': prompt.name,
                                 'promptSHA256': sha(prompt), 'frames': frame_ids}
        for position, frame_id in enumerate(frame_ids):
            col = position if fixed_column is None else fixed_column
            left = round(col * image.width / columns)
            right = round((col + 1) * image.width / columns)
            roi = image.crop((left, 0, right, image.height))
            x1, y1, x2, y2 = bbox(np.array(roi.getchannel('A')) > 96)
            crop = (max(0, x1 - 2), max(0, y1 - 2),
                    min(roi.width, x2 + 2), min(roi.height, y2 + 2))
            donors[frame_id] = (path.name, roi.crop(crop), source_hash,
                                (left + crop[0], crop[1], crop[2] - crop[0], crop[3] - crop[1]))
    return donors, provenance


def compose(smooth_gear, qa_dir):
    version = 'v3' if smooth_gear else 'v2'
    asset = f'mgo-259-compose-{version}.png'
    catalog = json.loads((CATALOG / 'mgo/manifest.json').read_text(encoding='utf-8'))
    group = next(item for item in catalog['assets'] if item['chunk'] == 259)
    original = Image.open(CATALOG / group['atlas']).convert('RGBA')
    donors, provenance = load_donors()
    rendered = Image.new('RGBA', (9 * 107 * SCALE, 3 * 144 * SCALE))
    board = Image.new('RGB', (1350, 1728), '#353b42')
    draw = ImageDraw.Draw(board)
    detail = Image.new('RGBA', (1080, 1520), '#353b42')
    label = ImageDraw.Draw(detail)
    detail_frames = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 19, 20, 21, 22, 23, 24, 25, 26)
    entries = {}
    evidence = {}
    native = []
    body_masks = []
    gear_masks = []
    for rec in group['frames']:
        index = rec['frame']
        x, y, width, height = rec['rect']
        art = original.crop((x, y, x + width, y + height))
        frame = np.array(art)
        body, gear, shadow = masks(frame, index)
        native.append(frame)
        body_masks.append(body)
        gear_masks.append(gear)
        placement = bbox(body)
        left, top, right, bottom = placement
        left = DONOR_LEFT.get(index, left)
        donor_name, donor, donor_hash, donor_rect = donors[index]
        layer = donor.resize(((right - left) * SCALE, (bottom - top) * SCALE),
                             Image.Resampling.LANCZOS)
        tile = render_native(frame, shadow)
        tile.alpha_composite(layer, (left * SCALE, top * SCALE))
        gear_layer = render_native(frame, gear)
        if smooth_gear:
            # Filter only the existing props in premultiplied alpha. Keep
            # part of the nearest sample so a one-pixel line keeps its core.
            native_gear = frame.copy()
            native_gear[~gear] = 0
            smooth = Image.fromarray(native_gear).convert('RGBa').resize(
                gear_layer.size, Image.Resampling.BILINEAR)
            gear_layer = Image.blend(gear_layer.convert('RGBa'), smooth, 0.6).convert('RGBA')
        tile.alpha_composite(gear_layer)
        if not smooth_gear:
            actual = np.asarray(tile)
            for yy in range(SCALE):
                for xx in range(SCALE):
                    assert np.array_equal(actual[yy::SCALE, xx::SCALE][gear], frame[gear])
        cx, cy = index % 9 * width * SCALE, index // 9 * height * SCALE
        rendered.alpha_composite(tile, (cx, cy))
        lx, ly, rx, ry = bbox(frame[:, :, 3] != 0)
        entries[rec['id']] = {
            'image': 'actors/stage1-fishing-259/' + asset,
            'sourceRect': [cx + lx * SCALE, cy + ly * SCALE, (rx - lx) * SCALE, (ry - ly) * SCALE],
            'logicalSize': rec['sourceSize'], 'anchor': rec['anchor'],
            'spriteBounds': [lx, ly, rx - lx, ry - ly],
        }
        # Radius uses original pixel units and is only a QA guide; final
        # grip and occlusion are checked visually in the frame comparison.
        actor_alpha = np.array(layer.getchannel('A')) > 96
        ys, xs = np.where(actor_alpha)
        handx, handy = GRIPS[index]
        dist = np.sqrt((xs / SCALE + left - handx) ** 2 +
                       (ys / SCALE + top - handy) ** 2).min()
        evidence[rec['id']] = {
            'donor': donor_name, 'donorSHA256': donor_hash, 'donorSourceRect': donor_rect,
            'nativeBodyBox': placement, 'bodyDrawBox': [left, top, right, bottom],
            'nativeGrip': GRIPS[index],
            'gripDistanceToHDAlpha': round(float(dist), 3),
            ('nativeGearPixels' if smooth_gear else 'gearPixelsCopiedWithoutRGBAChange'): int(gear.sum()),
            'shadowPixels': int(shadow.sum()),
            'gearPixelsSHA256': hashlib.sha256(frame[gear].tobytes()).hexdigest(),
        }
        col, row = index % 3 * 450, index // 3 * 192
        draw.text((col + 8, row + 4), f'Frame {index}   original / composite', fill='white')
        for j, im in enumerate((art, tile)):
            preview = im.resize((128, 172), Image.Resampling.NEAREST if j == 0 else Image.Resampling.LANCZOS)
            board.paste(preview, (col + j * 156 + 12, row + 18), preview)
        if index in detail_frames:
            j = detail_frames.index(index)
            dx, dy = j % 3 * 360, j // 3 * 250
            crop = (69, max(top - 5, 0), width, min(bottom + 3, height))
            crop4 = tuple(v * SCALE for v in crop)
            reference = art.crop(crop).resize((crop4[2] - crop4[0], crop4[3] - crop4[1]),
                                               Image.Resampling.NEAREST)
            label.text((dx + 8, dy + 5), f'{index} native / composite {version}', fill='white')
            detail.alpha_composite(reference, (dx + 4, dy + 28))
            detail.alpha_composite(tile.crop(crop4), (dx + 166, dy + 28))
    # Prove body reuse for the waiting pose and the visible unoccluded
    # parts of the final stance. Fish tails can occlude alternate positions.
    for index in range(10, 19):
        assert np.array_equal(body_masks[9], body_masks[index])
        assert np.array_equal(native[9][body_masks[9]], native[index][body_masks[index]])
    for index in (25, 26):
        common = body_masks[24] & body_masks[index]
        assert np.array_equal(native[24][common], native[index][common])
        # Verify body coverage too, including locations where a fish fragment
        # lies over pixels that are transparent in one version.
        changed = np.any(native[24] != native[index], axis=2)
        allowed = gear_masks[24] | gear_masks[index]
        assert not np.any(changed[36:87, 82:] & ~allowed[36:87, 82:])
    path = OUTPUT / asset
    rendered.save(path)
    board.save(qa_dir / '259-full-composite-review.png')
    detail.convert('RGB').save(qa_dir / f'259-grip-occlusion-review-{version}.png')
    result = {
        'assetSHA256': sha(path), 'sourceChunkSHA256': group['sourceSHA256'],
        'originalAtlas': group['atlas'], 'scale': SCALE, 'donors': provenance,
        'evidence': evidence, 'assets': entries,
        'provenance': {'actors/stage1-fishing-259/' + asset: {
            'tool': 'ImageGen figure-only artwork composited with original native pixels',
            'sha256': sha(path), 'size': list(rendered.size), 'reference': group['atlas'],
            'sourceChunkSHA256': group['sourceSHA256'],
            'geometryPolicy': 'Original sprite dimensions, bounds, anchors and gear placement retained. Generated pose layer uses alpha and source-space hand alignment.',
            'evidence': f'resources/pal98-hd/actors/stage1-fishing-259/composite-{version}-candidate.json',
        }},
        'gearSampling': '40% nearest, 60% premultiplied bilinear' if smooth_gear else 'nearest',
        'status': 'candidate, pending native scene playback',
    }
    (OUTPUT / f'composite-{version}-candidate.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'
    )
    print(f'Composited 27 frames ({version}). Review grip and overlap before registration.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--smooth-gear', action='store_true')
    parser.add_argument('--qa-dir', type=Path, default=QA)
    args = parser.parse_args()
    compose(args.smooth_gear, args.qa_dir)
