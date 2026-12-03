"""Create a same-anchor reference and candidate contact sheet at 1× and 4×."""

import argparse
from importlib import import_module
from itertools import product
import sys

from PIL import Image, ImageDraw, ImageFont

# The two public CLI names use hyphens. Import the sibling without creating cache artifacts.
sys.dont_write_bytecode = True
l1 = import_module("l1-check")

LIMIT = 1600
GUTTER = 10
PAD = 7
LINE = 17
THEMES = [("Light", "#e6e8ed", "#18222e"), ("Dark", "#263141", "#f2f5fa")]
SCALES = (1, 4)


def gather_frames(args):
    assets = l1.manifest_assets(args.manifest, args.asset_root)
    catalog = l1.reference_frames(args.catalog_root, args.ids)
    pairs = []
    for key in args.ids:
        if key not in catalog or key not in assets:
            raise ValueError(f"{key}: missing reference catalog frame or candidate registration")
        source_path, frame = catalog[key]
        asset = assets[key]
        candidate_path = args.asset_root / asset["image"]
        if args.output.resolve() in {source_path.resolve(), candidate_path.resolve()}:
            raise ValueError(f"{key}: output overlaps an input image")
        source, _ = l1.load_crop(source_path, frame["rect"])
        candidate, _ = l1.load_crop(candidate_path, asset["sourceRect"])
        pairs.append((
            key,
            (source, frame["sourceSize"], frame["anchor"], None),
            (candidate, asset["logicalSize"], asset["anchor"], asset.get("spriteBounds")),
        ))
    return pairs


def shared_extents(pairs):
    sprites = [sprite for _, source, candidate in pairs for sprite in (source, candidate)]
    left = max([0] + [anchor[0] for _, _, anchor, _ in sprites])
    top = max([0] + [anchor[1] for _, _, anchor, _ in sprites])
    right = max([0] + [size[0] - anchor[0] for _, size, anchor, _ in sprites])
    bottom = max([0] + [size[1] - anchor[1] for _, size, anchor, _ in sprites])
    return left, top, left + right, top + bottom


def layout(count, width, height, font):
    cell_width = max(2 * PAD + 4 * width, int(font.getlength("Candidate")) + 2 * PAD)
    card_width = 2 * cell_width + 3 * GUTTER
    card_height = 2 * LINE + 2 * sum(LINE + 2 * PAD + scale * height for scale in SCALES)
    fits = []
    for columns in range(1, count + 1):
        rows = (count + columns - 1) // columns
        sheet_width = GUTTER + columns * (card_width + GUTTER)
        sheet_height = 2 * GUTTER + LINE + rows * (card_height + GUTTER)
        if max(sheet_width, sheet_height) <= LIMIT:
            fits.append((max(sheet_width, sheet_height), sheet_width * sheet_height,
                         columns, sheet_width, sheet_height))
    if not fits:
        raise ValueError("batch cannot fit in a single 1600px sheet at exact 1× and 4×; submit fewer frames or a smaller reference")
    _, _, columns, sheet_width, sheet_height = min(fits)
    return columns, sheet_width, sheet_height, cell_width, card_width, card_height


def draw_frame(sheet, draw, sprite, x, y, scale, extents, visible, resample):
    crop, size, anchor, bounds = sprite
    left, top, _, _ = extents
    anchor_x, anchor_y = x + left * scale, y + top * scale
    pixels = l1.place_crop(crop, size, bounds, scale, resample)
    sheet.alpha_composite(pixels, (anchor_x - anchor[0] * scale, anchor_y - anchor[1] * scale))
    draw.line((anchor_x - 4, anchor_y, anchor_x + 4, anchor_y), fill=visible)
    draw.line((anchor_x, anchor_y - 2, anchor_x, anchor_y + 3), fill=visible)


def render(pairs):
    font = ImageFont.load_default(size=13)
    extents = shared_extents(pairs)
    _, _, width, height = extents
    columns, sheet_width, sheet_height, cell_width, card_width, card_height = layout(
        len(pairs), width, height, font
    )
    sheet = Image.new("RGBA", (sheet_width, sheet_height), "#111924")
    draw = ImageDraw.Draw(sheet)
    title = "#edf2f8"
    draw.text((GUTTER, GUTTER), "Reference / Candidate    + anchor", fill=title, font=font)
    for index, (key, source, candidate) in enumerate(pairs):
        row, column = divmod(index, columns)
        x = GUTTER + column * (card_width + GUTTER)
        y = 2 * GUTTER + LINE + row * (card_height + GUTTER)
        draw.rectangle((x, y, x + card_width - 1, y + card_height - 1), fill="#192434")
        draw.text((x + GUTTER, y + 2), key, fill=title, font=font)
        x_left = x + GUTTER
        x_right = x_left + cell_width + GUTTER
        draw.text((x_left, y + LINE), "Reference", fill=title, font=font)
        draw.text((x_right, y + LINE), "Candidate", fill=title, font=font)
        y += 2 * LINE
        for scale, (theme, background, foreground) in product(SCALES, THEMES):
            draw.text((x_left, y), f"{scale}x  {theme}", fill=title, font=font)
            y += LINE
            band_height = 2 * PAD + height * scale
            for cell_x, sprite, resample in (
                (x_left, source, Image.Resampling.NEAREST),
                (x_right, candidate, Image.Resampling.LANCZOS),
            ):
                draw.rectangle((cell_x, y, cell_x + cell_width - 1, y + band_height - 1), fill=background)
                inset = (cell_width - width * scale) // 2
                draw_frame(sheet, draw, sprite, cell_x + inset, y + PAD, scale, extents, foreground, resample)
            y += band_height
    return sheet.convert("RGB")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    l1.add_frame_arguments(parser)
    args = parser.parse_args()
    l1.parse_frame_args(args, parser)
    if args.output.suffix.lower() != ".png":
        parser.error("output must be a PNG")
    try:
        sheet = render(gather_frames(args))
    except (KeyError, OSError, TypeError, ValueError) as error:
        parser.error(str(error))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.output)
    print(f"{sheet.width}x{sheet.height} -> {args.output}")


if __name__ == "__main__":
    main()
