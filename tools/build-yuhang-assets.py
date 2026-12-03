"""Rebuild the scene's local New PAL artwork from the user's extracted archives."""
import importlib, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
maps=importlib.import_module('decode-maps')
sprites=importlib.import_module('decode-newpal')
out=maps.ROOT/'resources/yuhang';out.mkdir(exist_ok=True)
raw=(maps.ROOT/'resources/newpal/huge.lmf').read_bytes();directory=maps.map_entries(raw)
manifest=[]
for index in range(15):
    offset,size,number=directory[index]
    im=maps.background(raw[offset:offset+size])
    im.save(out/f'map-{index}.webp',quality=92)
    manifest.append(dict(index=index,number=number,width=im.width,height=im.height,archive='huge.lmf',offset=offset,size=size))
    if index==11:
        # MSF3 repeats the three 1200-high animation frames vertically.
        for frame in range(3):
            im.crop((0,frame*1200,1920,(frame+1)*1200)).save(out/f'harbor-{frame}.webp',quality=92)
raw=(maps.ROOT/'resources/newpal/all_char.tsw').read_bytes();directory={e['index']:e for e in sprites.entries(raw)}
for index in [0,330,407,408,409,410,411,427,596,797]:
    e=directory[index]
    sprites.frame(raw[e['offset']:e['offset']+e['size']]).save(out/f'npc-{index}.png')
(out/'scene-assets.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('Built 15 maps, 3 harbor animation frames and 10 local NPC sprites.')
