"""Copy generated atlas unchanged and register logical original-frame geometry.

Alpha bounds are measured for runtime sampling only. No image pixels are edited.
"""
from pathlib import Path
from PIL import Image
import argparse, hashlib, json, shutil
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def register(source, archive, chunk, destination, columns, prompt=None, manifest_path='manifest.json', frame_numbers=None, alpha_threshold=96, column_breaks=None, row_breaks=None, fit=None, review_evidence=None):
    root=ROOT/'resources/pal98-hd'
    target=(root/destination).resolve()
    if not target.is_relative_to(root.resolve()): raise ValueError('invalid destination')
    if target.exists() and target.read_bytes()!=source.read_bytes():
        raise ValueError('use a new versioned filename')
    target.parent.mkdir(parents=True,exist_ok=True)
    if source.resolve()!=target: shutil.copyfile(source,target)
    original=json.loads((ROOT/f'resources/pal98-catalog/{archive}/manifest.json').read_text('utf8'))
    group=next(a for a in original['assets'] if a['chunk']==chunk)
    original_atlas=Image.open(ROOT/'resources/pal98-catalog'/group['atlas']).convert('RGBA')
    pixels=np.array(Image.open(target).convert('RGBA'))
    frames=group['frames'] if frame_numbers is None else [group['frames'][i] if i is not None else None for i in frame_numbers]
    if columns<1:raise ValueError('columns must be positive')
    count=len(frames); rows=(count+columns-1)//columns
    height,width=pixels.shape[:2]
    if column_breaks is not None:
        if len(column_breaks)!=columns+1 or column_breaks[0]!=0 or column_breaks[-1]!=width or any(a>=b for a,b in zip(column_breaks,column_breaks[1:])):
            raise ValueError('column breaks must increase from 0 to image width, with columns+1 entries')
    if row_breaks is not None:
        if len(row_breaks)!=rows+1 or row_breaks[0]!=0 or row_breaks[-1]!=height or any(a>=b for a,b in zip(row_breaks,row_breaks[1:])):
            raise ValueError('row breaks must increase from 0 to image height, with rows+1 entries')
    registry=(root/manifest_path).resolve()
    if not registry.is_relative_to(root.resolve()): raise ValueError('invalid manifest path')
    registry.parent.mkdir(parents=True,exist_ok=True)
    manifest=json.loads(registry.read_text('utf8')) if registry.exists() else {'version':1,'assets':{}}
    for i,frame in enumerate(frames):
        if frame is None: continue
        col,row=i%columns,i//columns
        x,y=(column_breaks[col] if column_breaks else round(col*width/columns)),(row_breaks[row] if row_breaks else round(row*height/rows))
        cw,ch=(column_breaks[col+1] if column_breaks else round((col+1)*width/columns))-x,(row_breaks[row+1] if row_breaks else round((row+1)*height/rows))-y
        yy,xx=np.where(pixels[y:y+ch,x:x+cw,3]>alpha_threshold)
        if not len(xx): raise ValueError(f'empty frame {i}')
        l,t=max(0,int(xx.min())-3),max(0,int(yy.min())-3)
        r,b=min(cw,int(xx.max())+4),min(ch,int(yy.max())+4)
        ox,oy,ow,oh=frame['rect']
        bounds=original_atlas.crop((ox,oy,ox+ow,oy+oh)).getchannel('A').getbbox()
        bounds=[bounds[0],bounds[1],bounds[2]-bounds[0],bounds[3]-bounds[1]] if bounds else [0,0,ow,oh]
        manifest['assets'][frame['id']]={'image':destination,'sourceRect':[x+l,y+t,r-l,b-t],
            'logicalSize':frame['sourceSize'],'spriteBounds':bounds,'anchor':frame['anchor'],'review':'pending-in-engine'}
        if fit is not None:
            manifest['assets'][frame['id']]['fit']=fit
        if review_evidence is not None:
            manifest['assets'][frame['id']]['reviewEvidence']=review_evidence
    provenance=manifest.setdefault('provenance',{})
    provenance[destination]={'tool':'builtin image_gen','sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
        'size':[width,height],'reference':group['atlas'],'sourceChunkSHA256':group['sourceSHA256'],
        'alphaCoverage':float(np.mean(pixels[:,:,3]>alpha_threshold)),'registrationAlphaThreshold':alpha_threshold,
        'atlasColumns':columns,'atlasRows':rows,'columnBreaks':column_breaks,'rowBreaks':row_breaks,
        'prompt':prompt,'geometryPolicy':'uniform scale; bottom-center in unchanged original sprite bounds' if fit=='contain' else 'source rectangle normalized to unchanged original dimensions'}
    temporary=registry.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),'utf8')
    temporary.replace(registry)
    print('registered',sum(frame is not None for frame in frames),'frames',destination)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path);p.add_argument('archive');p.add_argument('chunk',type=int)
    p.add_argument('destination');p.add_argument('--columns',type=int,default=1)
    p.add_argument('--prompt',type=Path)
    p.add_argument('--manifest',default='manifest.json')
    p.add_argument('--frames',help='Comma-separated source frame indices for a partial atlas; use - to skip an atlas cell')
    p.add_argument('--alpha-threshold',type=int,default=96,choices=range(256),metavar='0..255')
    p.add_argument('--column-breaks',help='Comma-separated pixel boundaries for unequal columns; metadata only, original PNG unchanged')
    p.add_argument('--row-breaks',help='Comma-separated pixel boundaries for unequal rows; metadata only, original PNG unchanged')
    p.add_argument('--fit',choices=['contain'],help='Fit proportionally and align to the original sprite bounds at bottom center')
    p.add_argument('--review-evidence',help='Workspace-relative visual review or evidence path')
    a=p.parse_args()
    register(a.source,a.archive,a.chunk,a.destination,a.columns,a.prompt.read_text('utf8') if a.prompt else None,a.manifest,[None if i=='-' else int(i) for i in a.frames.split(',')] if a.frames else None,a.alpha_threshold,[int(i) for i in a.column_breaks.split(',')] if a.column_breaks else None,[int(i) for i in a.row_breaks.split(',')] if a.row_breaks else None,a.fit,a.review_evidence)
