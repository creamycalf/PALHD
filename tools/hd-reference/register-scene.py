"""Register generated map art unchanged against original map coordinates."""
from pathlib import Path
from PIL import Image
import argparse,hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[2]
HD=ROOT/'resources/pal98-hd'
def register(source,map_id,scene_id,destination,box,prompt=None,active=True,feather=0):
    x,y,w,h=box
    if w<=0 or h<=0:raise ValueError('world box dimensions must be positive')
    with Image.open(source) as image:width,height=image.size
    if active and (width<w or height<h):raise ValueError('active HD art must not be below original resolution; use --inactive for a draft')
    target=(HD/destination).resolve()
    if not target.is_relative_to(HD.resolve()):raise ValueError('invalid destination')
    if target.exists() and target.read_bytes()!=source.read_bytes():raise ValueError('use a versioned filename')
    target.parent.mkdir(parents=True,exist_ok=True)
    if source.resolve()!=target:shutil.copyfile(source,target)
    meta=json.loads((ROOT/f'resources/pal98-reference/map-{map_id}.json').read_text('utf8'))
    path=HD/'scenes/manifest.json'
    registry=json.loads(path.read_text('utf8')) if path.exists() else {'version':1,'segments':[]}
    entry=dict(map=map_id,id=scene_id,image=destination,x=x,y=y,width=w,height=h,active=active,feather=feather,
        generatedSize=[width,height],pixelsPerLogicalPixel=[width/w,height/h],
        tool='builtin image_gen',sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
        sourceMapChunkSHA256=meta['sourceMapChunkSHA256'],prompt=prompt,
        review='pending-full-scene-walkthrough',geometryPolicy='original world coordinates, original collision untouched')
    registry['segments']=[s for s in registry['segments'] if s['id']!=scene_id]+[entry]
    temp=path.with_suffix('.json.tmp');temp.write_text(json.dumps(registry,ensure_ascii=False,indent=2),'utf8');temp.replace(path)
    print(scene_id,entry['generatedSize'],'active',active)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('map',type=int);p.add_argument('id');p.add_argument('destination')
    p.add_argument('--box',nargs=4,type=int,required=True,metavar=('X','Y','WIDTH','HEIGHT'));p.add_argument('--prompt',type=Path);p.add_argument('--inactive',action='store_true');p.add_argument('--feather',type=int,default=0)
    a=p.parse_args();register(a.source,a.map,a.id,a.destination,a.box,a.prompt.read_text('utf8') if a.prompt else None,not a.inactive,a.feather)
