"""Build the palace scene's presentation atlases from reviewed component crops.

Source atlases and model PNGs are inputs only. The output is a derived atlas
whose unselected pixels are identical to the native sprite at nearest-neighbor
4×. Coordinates in each recipe are half-open native-frame rectangles.
"""
from pathlib import Path
from hashlib import sha256
import json

from PIL import Image, ImageDraw, ImageFont
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
HD = ROOT / "resources/pal98-hd"
NATIVE = ROOT / "resources/pal98-catalog"
FOLDER = Path("actors/stage1-palace-candidate")
QA = ROOT / "qa/pc-remaster-stage1/story-catalog"
SCALE = 4

# Each explicit pair maps an actor or safely coupled group to its native
# silhouette bounds. The leading entries use the measured connected regions.
# The few handwritten overrides handle shared body and staff bounding boxes.
RECIPES = {
    630: [
        [(0, 0), (1, 1), (2, 2), (3, 3)],
        [(0, 0), (1, 1), (2, 2), (3, 3)],
        [(0, 0), (1, 1), (2, 2)],
        [(0, 0), (1, 1), (2, 2)],
    ],
    631: [
        [(0, 0), (1, 1)],  # Preserve coupled Baiyue/Ling'er and held staff.
        [(0, 0), (2, 2)],  # Preserve the original release and staff outline.
        [(0, 0), (2, 2)],  # Candidate loses the antagonist's extended arm.
        [(0, 0), (2, 2), (3, 3)],  # Leave airborne Ling'er and original staff.
        [(0, 0), ((58, 50, 108, 115), (60, 50, 107, 114)), (3, 2)],
        [(0, 0), (2, 2), (3, 3)],
        [(0, 0), (2, 1), (3, 3)],
    ],
    632: [
        [(0, (43, 58, 107, 119)), (2, 3)],
        [(0, 0), (2, 2)],
        [((53, 74, 95, 119), (52, 72, 105, 119)), (2, 2)],
        [((54, 74, 95, 119), (56, 74, 108, 119)), (2, 3)],
        [(1, 1), (3, 3)],
        [(1, 1), (3, 3)],
        [(1, 1)],  # Keep beast, both staffs, branches, and transformation exact.
    ],
}

# Restore the overlapping shaft tip in frame 631:4 and native wand strokes in
# the two adjacent frames where their source alpha approaches the party.
PROPS = {
    (631, 4): [[(56, 36), (73, 36), (89, 51), (84, 57), (56, 51)]],
    (632, 0): [[(57, 37), (67, 36), (99, 58), (99, 64), (89, 64), (56, 46)]],
    (632, 2): [[(35, 72), (47, 72), (64, 104), (52, 111), (45, 100)]],
    (632, 3): [[(28, 91), (43, 90), (62, 108), (60, 114), (29, 109)]],
}

# Keep the source art crop while excluding artifacts in its transparent
# margin. Coordinates refer to the normalized model's logical reference.
SOURCE_EXCLUSIONS = {
    (631, 3, 2): [(117, 44), (121, 44), (121, 57), (117, 57)],
    (632, 0, 0): [(67, 57), (106, 57), (106, 64), (67, 64)],
}

# Checker colors sampled directly from the original floor-shadow pixels. Black
# and dark blue actor outfit colors are deliberately excluded.
SHADOW_COLORS = {(20, 36, 40), (0, 16, 8), (48, 28, 16), (28, 20, 12), (24, 36, 8)}


def read_json(path):
    return json.loads(path.read_text("utf8"))


def shape(template, box):
    return template[box][:4] if isinstance(box, int) else list(box)


def draw_native_details(original, regions, transform, item):
    w, h = original.size
    colors = np.asarray(original)
    protect = Image.new("L", (w, h))
    brush = ImageDraw.Draw(protect)
    for polygon in PROPS.get(item, []):
        brush.polygon(polygon, fill=255)
    mask = np.asarray(protect).copy() > 0
    shadow = np.zeros((h, w), dtype=bool)
    for rgb in SHADOW_COLORS:
        shadow |= np.all(colors[:, :, :3] == rgb, axis=2)
    # Native single-pixel fringe can overlap the effect, so restore only
    # already opaque original pixels inside confirmed protected regions.
    preserve = (mask | shadow) & (colors[:, :, 3] > 0)
    px = transform(Image.fromarray(preserve.astype(np.uint8) * 255))
    regions.paste(transform(original), (0, 0), px)
    return preserve


def compare_frame(board, index, chunk, original, rebuilt):
    w, h = original.size
    x, y = index % 2 * 650, index // 2 * 260
    label = ImageDraw.Draw(board)
    label.text((x + 6, y + 6), f"MGO{chunk}:{index}    ORIGINAL / ANCHORED",
               font=ImageFont.load_default(size=15), fill="white")
    dims = (round(w * 1.6), round(h * 1.6))
    board.alpha_composite(original.resize(dims, Image.Resampling.NEAREST), (x, y + 30))
    board.alpha_composite(rebuilt.resize(dims, Image.Resampling.LANCZOS), (x + 325, y + 30))


def build():
    catalog = read_json(NATIVE / "mgo/manifest.json")
    groups = {g["chunk"]: g for g in catalog["assets"] if g["chunk"] in RECIPES}
    candidates = read_json(HD / FOLDER / "candidate-registration.json")
    locations = read_json(QA / "630-632-component-regions.json")
    final = {"version": 1, "assets": {}, "provenance": {}}
    evidence = {}
    for chunk, items in RECIPES.items():
        original_atlas = Image.open(NATIVE / groups[chunk]["atlas"]).convert("RGBA")
        wmax = max(f["sourceSize"][0] for f in groups[chunk]["frames"])
        hmax = max(f["sourceSize"][1] for f in groups[chunk]["frames"])
        stride_x, stride_y = (wmax + 2) * SCALE, (hmax + 2) * SCALE
        output = Image.new("RGBA", (stride_x * 3, stride_y * ((len(items) + 2) // 3)))
        board = Image.new("RGBA", (1300, 260 * ((len(items) + 1) // 2)), "#363b44")
        target_path = FOLDER / f"mgo-{chunk}-anchored-v1.png"
        sources = set()
        for i, replacements in enumerate(items):
            key = f"mgo:{chunk}:{i}"
            record = groups[chunk]["frames"][i]
            x, y, w, h = record["rect"]
            original = original_atlas.crop((x, y, x + w, y + h))
            transform = lambda im: im.resize((w * SCALE, h * SCALE), Image.Resampling.NEAREST)
            rebuilt = transform(original)
            entry = candidates["assets"][key]
            src = HD / entry["image"]
            model = Image.open(src).convert("RGBA")
            sources.add(entry["image"])
            lx, ly, lw, lh = entry["sourceRect"]
            bx, by, bw, bh = entry["spriteBounds"]
            assert original.getchannel("A").getbbox() == (bx, by, bx + bw, by + bh)
            allowed = Image.new("L", rebuilt.size)
            allowed_brush = ImageDraw.Draw(allowed)
            placement = []
            for layer, (old_region, new_region) in enumerate(replacements):
                x0, y0, x1, y1 = shape(locations[key]["originalConnectedRegions"], old_region)
                tx0, ty0, tx1, ty1 = shape(locations[key]["newConnectedRegions"], new_region)
                source_box = (
                    round(lx + (tx0 - bx) * lw / bw),
                    round(ly + (ty0 - by) * lh / bh),
                    round(lx + (tx1 - bx) * lw / bw),
                    round(ly + (ty1 - by) * lh / bh),
                )
                region = model.crop(source_box)
                excluded = SOURCE_EXCLUSIONS.get((chunk, i, layer))
                if excluded:
                    alpha = region.getchannel("A")
                    polygon = [
                        (round((px - tx0) * region.width / (tx1 - tx0)),
                         round((py - ty0) * region.height / (ty1 - ty0)))
                        for px, py in excluded
                    ]
                    ImageDraw.Draw(alpha).polygon(polygon, fill=0)
                    region.putalpha(alpha)
                dest = tuple(v * SCALE for v in (x0, y0, x1, y1))
                resized = region.resize((dest[2] - dest[0], dest[3] - dest[1]), Image.Resampling.LANCZOS)
                rebuilt.paste(resized, dest[:2])
                allowed_brush.rectangle((dest[0], dest[1], dest[2] - 1, dest[3] - 1), fill=255)
                placement.append({"nativeRect": [x0, y0, x1, y1], "modelCrop": source_box})
            protected = draw_native_details(original, rebuilt, transform, (chunk, i))
            mismatch = np.any(np.asarray(rebuilt) != np.asarray(transform(original)), axis=2)
            protected4 = np.asarray(transform(Image.fromarray(protected.astype(np.uint8)))) > 0
            assert not np.any(mismatch & (np.asarray(allowed) == 0)), key
            assert not np.any(mismatch & protected4), key
            assert not np.any(mismatch[:, :bx * SCALE]), key
            assert not np.any(mismatch[:, (bx + bw) * SCALE:]), key
            assert not np.any(mismatch[:by * SCALE, :]), key
            assert not np.any(mismatch[(by + bh) * SCALE:, :]), key
            assert np.any(mismatch), key
            compare_frame(board, i, chunk, original, rebuilt)
            out_x, out_y = (i % 3) * stride_x + SCALE, (i // 3) * stride_y + SCALE
            output.paste(rebuilt, (out_x, out_y))
            final["assets"][key] = {
                "image": target_path.as_posix(),
                "sourceRect": [(out_x + bx * SCALE), (out_y + by * SCALE), (bw * SCALE), (bh * SCALE)],
                "logicalSize": entry["logicalSize"],
                "spriteBounds": entry["spriteBounds"],
                "anchor": entry["anchor"],
                "review": "anchored-composite-awaiting-chapter-playback",
                "reviewEvidence": f"qa/pc-remaster-stage1/story-catalog/{chunk}-anchored-comparison.png",
            }
            evidence[key] = {"regions": placement, "unchangedEffectPixelsAt4x": int(protected4.sum()),
                             "outsideRegionMismatch": 0, "effectMismatch": 0}
        output.save(HD / target_path)
        board.convert("RGB").save(QA / f"{chunk}-anchored-comparison.png")
        bytes_ = (HD / target_path).read_bytes()
        final["provenance"][target_path.as_posix()] = {
            "tool": "compose-palace.py, from builtin image_gen and untouched original sprite",
            "sha256": sha256(bytes_).hexdigest(),
            "size": list(output.size),
            "reference": groups[chunk]["atlas"],
            "sourceChunkSHA256": groups[chunk]["sourceSHA256"],
            "rawImageGenReferences": {s: candidates["provenance"][s] for s in sorted(sources)},
            "geometryPolicy": "Independent reviewed character regions normalized to original pixel rectangles; exact original pixels and effect masks retained outside those regions",
        }
    (HD / FOLDER / "anchored-registration.json").write_text(json.dumps(final, indent=2, ensure_ascii=False), "utf8")
    (QA / "630-632-composition-proof.json").write_text(json.dumps(evidence, indent=2, ensure_ascii=False), "utf8")


if __name__ == "__main__":
    build()
