"""Export a lossless region of original MAP/GOP pixels, never generated art."""
from pathlib import Path
import argparse
import hashlib
import json
from PIL import Image
from extract import OUT, SRC, chunk


def export(map_id, name, box):
    if Path(name).name != name:
        raise ValueError('name must be a filename stem')
    metadata = json.loads((OUT / f'map-{map_id}.json').read_text('utf8'))
    raw = chunk((SRC / 'map.mkf').read_bytes(), map_id)
    if hashlib.sha256(raw).hexdigest() != metadata['sourceMapChunkSHA256']:
        raise ValueError('reference belongs to a different source map')
    x, y, width, height = box
    ox, oy = metadata['worldOriginInFull']
    bounds = [x + ox, y + oy, x + ox + width, y + oy + height]
    size = metadata['fullSize']
    if width <= 0 or height <= 0 or not (0 <= bounds[0] < bounds[2] <= size[0] and 0 <= bounds[1] < bounds[3] <= size[1]):
        raise ValueError('region is outside original full map')
    files = {}
    for layer in ('base', 'foreground', 'composite'):
        source = OUT / f'map-{map_id}-{layer}-full.png'
        target = OUT / f'{name}-{layer}.png'
        with Image.open(source) as image:
            if list(image.size) != size:
                raise ValueError('unexpected reference dimensions')
            region = image.crop(bounds)
            region.save(target)
        files[layer] = {'file': target.name, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()}
    record = dict(map=map_id, worldBox=list(box), fullImageBox=bounds,
                  losslessOriginalPixels=True, resized=False,
                  sourceMapChunkSHA256=metadata['sourceMapChunkSHA256'], files=files)
    (OUT / f'{name}.json').write_text(json.dumps(record, indent=2), 'utf8')
    print(json.dumps(record))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('map', type=int)
    parser.add_argument('name')
    parser.add_argument('--box', nargs=4, type=int, required=True)
    args = parser.parse_args()
    export(args.map, args.name, args.box)
