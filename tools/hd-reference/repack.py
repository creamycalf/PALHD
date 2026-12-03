"""Losslessly repack original frame rectangles for image-model reference.
No resize, filter, interpolation, recoloring or generated pixels are used.
"""
from pathlib import Path
from PIL import Image
import argparse,json,hashlib
ROOT=Path(__file__).resolve().parents[2]
def repack(archive,chunk,columns=3,out=None,frame_numbers=None):
 m=json.loads((ROOT/f'resources/pal98-catalog/{archive}/manifest.json').read_text('utf8'));g=next(a for a in m['assets'] if a['chunk']==chunk);src=Image.open(ROOT/'resources/pal98-catalog'/g['atlas']).convert('RGBA');frames=g['frames'] if frame_numbers is None else [g['frames'][i] for i in frame_numbers];cw=max(f['sourceSize'][0]for f in frames)+16;ch=max(f['sourceSize'][1]for f in frames)+16;rows=(len(frames)+columns-1)//columns;sheet=Image.new('RGBA',(cw*columns,ch*rows));entries=[]
 for i,f in enumerate(frames):
  x,y,w,h=f['rect'];frame=src.crop((x,y,x+w,y+h));dx=i%columns*cw+(cw-w)//2;dy=i//columns*ch+ch-8-h;sheet.paste(frame,(dx,dy));assert sheet.crop((dx,dy,dx+w,dy+h)).tobytes()==frame.tobytes();entries.append({'id':f['id'],'rect':[dx,dy,w,h],'anchor':[dx+w//2,dy+h],'rgbaSHA256':hashlib.sha256(frame.tobytes()).hexdigest()})
 out=Path(out or ROOT/f'resources/pal98-hd/actors/npc/references/{archive}-{chunk:04d}.png');out.parent.mkdir(parents=True,exist_ok=True);sheet.save(out);meta={'referenceOnly':True,'losslessRepack':True,'source':g['atlas'],'sourceChunkSHA256':g['sourceSHA256'],'size':list(sheet.size),'columns':columns,'rows':rows,'cellSize':[cw,ch],'frames':entries};out.with_suffix('.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),'utf8');print(out);return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('chunk',type=int);p.add_argument('--columns',type=int,default=3);p.add_argument('--out');p.add_argument('--frames');a=p.parse_args();repack(a.archive,a.chunk,a.columns,a.out,[int(i) for i in a.frames.split(',')] if a.frames else None)
