"""Check registered PNG frames against their reference catalog without modifying either."""

import argparse
import json
from pathlib import Path

from PIL import Image, ImageChops


ROOT = Path(__file__).resolve().parents[2]
ALPHA_THRESHOLD = 96


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def manifest_assets(path, asset_root):
    manifest = read_json(path)
    assets = dict(manifest["assets"])
    for pack in manifest.get("packs", []):
        assets.update(read_json(asset_root / pack)["assets"])
    return assets


def reference_frames(catalog, ids):
    frames = {}
    for archive in sorted({key.split(":")[0] for key in ids}):
        path = catalog / archive / "manifest.json"
        if not path.is_file():
            continue
        manifest = read_json(path)
        for group in manifest["assets"]:
            for frame in group["frames"]:
                if frame["id"] in ids:
                    frames[frame["id"]] = (catalog / group["atlas"], frame)
    return frames


def load_crop(path, rect):
    x, y, width, height = rect
    if not all(type(v) is int for v in rect) or min(x, y) < 0 or min(width, height) < 1:
        raise ValueError(f"invalid rectangle {rect}")
    with Image.open(path) as image:
        if x + width > image.width or y + height > image.height:
            raise ValueError(f"rectangle {rect} outside {path.name} ({image.width}x{image.height})")
        alpha = "A" in image.getbands() or "transparency" in image.info
        return image.crop((x, y, x + width, y + height)).convert("RGBA"), alpha


def alpha_mask(image):
    return image.getchannel("A").point(lambda value: 255 if value > ALPHA_THRESHOLD else 0)


def place_crop(crop, size, bounds=None, scale=1, resample=Image.Resampling.LANCZOS):
    canvas = Image.new("RGBA", (size[0] * scale, size[1] * scale))
    x, y, width, height = bounds if bounds is not None else (0, 0, *size)
    if min(x, y) < 0 or min(width, height) < 1 or x + width > size[0] or y + height > size[1]:
        raise ValueError(f"invalid logical bounds {bounds} for {size}")
    scaled = crop.resize((width * scale, height * scale), resample)
    canvas.paste(scaled, (x * scale, y * scale))
    return canvas


def overlap_score(reference, candidate):
    a, b = alpha_mask(reference), alpha_mask(candidate)
    intersection = ImageChops.darker(a, b).histogram()[255]
    union = ImageChops.lighter(a, b).histogram()[255]
    return intersection / union if union else 0.0


def edge_alpha_share(image):
    mask = alpha_mask(image)
    width, height = mask.size
    edges = [
        mask.crop((0, 0, width, 1)),
        mask.crop((0, height - 1, width, height)),
        mask.crop((0, 0, 1, height)),
        mask.crop((width - 1, 0, width, height)),
    ]
    return sum(edge.histogram()[255] for edge in edges) / (2 * (width + height))


def median_color(image):
    mask = alpha_mask(image)
    result = []
    for band in image.convert("RGB").split():
        histogram = band.histogram(mask=mask)
        midpoint = sum(histogram) / 2
        total = 0
        for value, count in enumerate(histogram):
            total += count
            if total >= midpoint:
                result.append(value)
                break
    return result


def check_frame(key, catalog_entry, asset, asset_root, args):
    source_path, frame = catalog_entry
    native, _ = load_crop(source_path, frame["rect"])
    candidate, has_alpha = load_crop(asset_root / asset["image"], asset["sourceRect"])
    logical_size = frame["sourceSize"]
    reference = place_crop(native, logical_size)
    source_mask = alpha_mask(reference)
    source_box = source_mask.getbbox()
    candidate_box = alpha_mask(candidate).getbbox()
    if source_box is None or candidate_box is None:
        raise ValueError("reference or candidate has no visible pixels")
    x0, y0, x1, y1 = reference.getchannel("A").getbbox()
    expected_bounds = [x0, y0, x1 - x0, y1 - y0]
    actual_bounds = asset.get("spriteBounds", [0, 0, *asset["logicalSize"]])
    fitted = place_crop(candidate, logical_size, actual_bounds)
    a0, b0, a1, b1 = candidate_box
    expected_ratio = expected_bounds[2] / expected_bounds[3]
    candidate_ratio = (a1 - a0) / (b1 - b0)
    aspect_error = abs(candidate_ratio / expected_ratio - 1)
    outline = overlap_score(reference, fitted)
    reference_edge = edge_alpha_share(native.crop(alpha_mask(native).getbbox()))
    candidate_edge = edge_alpha_share(candidate)
    expects_transparency = source_mask.getextrema()[0] == 0
    has_transparency = candidate.getchannel("A").getextrema()[0] <= ALPHA_THRESHOLD
    checks = {
        "logicalSize": asset["logicalSize"] == logical_size,
        "anchor": asset["anchor"] == frame["anchor"],
        "spriteBounds": actual_bounds == expected_bounds,
        "aspectRatio": aspect_error <= args.max_aspect_error,
        "transparentEdges": (
            not expects_transparency
            or (has_alpha and has_transparency and candidate_edge <= min(1.0, reference_edge + 0.25))
        ),
        "outline": outline >= args.min_outline_iou,
    }
    return {
        "id": key,
        "status": "PASS" if all(checks.values()) else "FAIL",
        "image": asset["image"],
        "sourceRect": asset["sourceRect"],
        "logicalSize": {"reference": logical_size, "candidate": asset["logicalSize"]},
        "anchor": {"reference": frame["anchor"], "candidate": asset["anchor"]},
        "spriteBounds": {"reference": expected_bounds, "candidate": actual_bounds},
        "checks": checks,
        "aspectRelativeError": round(aspect_error, 4),
        "edgeOpaqueShare": {"reference": round(reference_edge, 4), "candidate": round(candidate_edge, 4)},
        "outlineIoU": round(outline, 4),
        "medianRGB": {"reference": median_color(reference), "candidate": median_color(fitted)},
    }


def add_frame_arguments(parser):
    parser.add_argument("ids", nargs="+", metavar="ARCHIVE:CHUNK:FRAME")
    parser.add_argument("--catalog-root", type=Path, default=ROOT / "resources/pal98-catalog")
    parser.add_argument("--manifest", type=Path, default=ROOT / "resources/pal98-hd/manifest.json")
    parser.add_argument("--asset-root", type=Path, help="Defaults to the candidate manifest directory.")
    parser.add_argument("--output", required=True, type=Path)


def parse_frame_args(args, parser):
    for key in args.ids:
        fields = key.split(":")
        if len(fields) != 3 or not fields[0].isascii() or not fields[0].isalnum() or not all(
            number.isascii() and number.isdecimal() for number in fields[1:]
        ):
            parser.error(f"invalid frame ID: {key}")
    if len(set(args.ids)) != len(args.ids):
        parser.error("frame IDs must be unique")
    args.asset_root = args.asset_root or args.manifest.parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_frame_arguments(parser)
    parser.add_argument("--max-aspect-error", type=float, default=0.20)
    parser.add_argument("--min-outline-iou", type=float, default=0.45)
    args = parser.parse_args()
    parse_frame_args(args, parser)
    if not 0 <= args.max_aspect_error <= 1 or not 0 <= args.min_outline_iou <= 1:
        parser.error("comparison tolerances must be between 0 and 1")
    assets = manifest_assets(args.manifest, args.asset_root)
    catalog = reference_frames(args.catalog_root, args.ids)
    results = []
    for key in args.ids:
        try:
            if key not in catalog:
                raise ValueError("frame ID absent from reference catalog")
            if key not in assets:
                raise ValueError("frame ID absent from candidate manifest")
            results.append(check_frame(key, catalog[key], assets[key], args.asset_root, args))
        except (TypeError, ValueError, KeyError, OSError) as error:
            results.append({"id": key, "status": "FAIL", "error": str(error)})
    failed = sum(result["status"] == "FAIL" for result in results)
    report = {
        "status": "FAIL" if failed else "PASS",
        "passed": len(results) - failed,
        "failed": failed,
        "thresholds": {
            "alpha": ALPHA_THRESHOLD,
            "maxAspectRelativeError": args.max_aspect_error,
            "minOutlineIoU": args.min_outline_iou,
            "maxAdditionalOpaqueEdgeShare": 0.25,
        },
        "frames": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f'{report["status"]}: {report["passed"]} passed, {failed} failed -> {args.output}')
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
