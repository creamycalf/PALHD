"""Enumerate every HD file consumed by the shipped main entry; preserve provenance JSON/licenses."""
from pathlib import Path
import json,re

def runtime_files(hd):
    files={'manifest.json','palettes.json','night-palette.json','scenes/manifest.json'}
    manifest=json.loads((hd/'manifest.json').read_text('utf8'))
    assets=dict(manifest['assets'])
    for pack in manifest.get('packs',[]):
        files.add(pack);assets.update(json.loads((hd/pack).read_text('utf8'))['assets'])
    files.update(a['image'] for a in assets.values())
    scenes=json.loads((hd/'scenes/manifest.json').read_text('utf8'))
    files.update(s['image'] for s in scenes['segments'] if s['active'])
    # CSS and menu shells also reference art directly, outside the manifests.
    app=hd.resolve().parents[1]/'app'
    for source in app.rglob('*'):
        if source.is_file() and source.suffix in ['.mjs','.js','.css','.html']:
            for name in re.findall(r'/resources/pal98-hd/([^\s\x22\x27\x60)<>]+)',source.read_text('utf8')):
                if '${' not in name and (hd/name).is_file():files.add(name)
    for name,key in [('music-manifest.json','tracks'),('sfx-manifest.json','sounds')]:
        files.add('audio/'+name)
        data=json.loads((hd/'audio'/name).read_text('utf8'))
        files.update('audio/'+entry['file'] for entry in data[key])
    # Small provenance and license files travel with the exact original pixels.
    files.update(p.relative_to(hd).as_posix() for p in hd.rglob('*') if p.is_file() and
                 (p.suffix.lower() in ['.json','.txt'] or 'LICENSE' in p.name or p.parent==hd/'fonts'))
    for name in files:
        p=(hd/name).resolve()
        if not p.is_relative_to(hd.resolve()) or not p.is_file():raise ValueError('Invalid or missing HD runtime file: '+name)
    return sorted(files)

if __name__=='__main__':
    hd=Path(__file__).resolve().parents[2]/'resources/pal98-hd'
    files=runtime_files(hd)
    print(json.dumps({'files':len(files),'runtimeBytes':sum((hd/p).stat().st_size for p in files),'workspaceBytes':sum(p.stat().st_size for p in hd.rglob('*') if p.is_file())},indent=2))
