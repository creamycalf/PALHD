"""Split a generated multi-group batch; rearrange cells without painting sprites."""
from pathlib import Path
from PIL import Image
import sys,json,hashlib,shutil
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/人物B'
source=Path(sys.argv[1]);nums=[int(n) for n in sys.argv[2].split(',')];version=sys.argv[3]
im=Image.open(source).convert('RGBA');im.load()
count=int(sys.argv[4]) if len(sys.argv)>4 else 4
cols=4 if count==4 else 3
rowsPerGroup=1 if count==4 else (count+2)//3
import math
cw,ch=math.ceil(im.width/cols),math.ceil(im.height/(len(nums)*rowsPerGroup))
bands=None
if '--alpha-bands' in sys.argv:
 import numpy as np
 alpha=np.array(im)[:,:,3]
 hits=np.count_nonzero(alpha>96,axis=1)>8
 edges=np.diff(np.r_[False,hits,False].astype(int))
 runs=list(zip(np.where(edges==1)[0].tolist(),np.where(edges==-1)[0].tolist()))
 bands=[]
 for lo,hi in runs:
  if bands and lo-bands[-1][1]<=8:bands[-1][1]=hi
  else:bands.append([lo,hi])
 assert len(bands)==len(nums)*rowsPerGroup,bands
 bands=[[max(0,lo-2),min(im.height,hi+2)] for lo,hi in bands]
 ch=max(hi-lo for lo,hi in bands)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
raw=E/('batch-'+sys.argv[2].replace(',','-')+'-'+version+'.png');assert not raw.exists();shutil.copy2(source,raw)
result={'image':raw.relative_to(R).as_posix(),'sha256':sha(raw),'generatorArtifactPath':str(source),'groups':nums,'postprocess':'equal-cell crops and rearrangement only; no pose synthesis','cells':[]}
for row,n in enumerate(nums):
 out=Image.new('RGBA',(cw*3,ch*((count+2)//3)),(0,0,0,0))
 for frame in range(count):
  column=frame%cols;line=row*rowsPerGroup+frame//cols
  lo,hi=bands[line] if bands else (round(line*im.height/(len(nums)*rowsPerGroup)),round((line+1)*im.height/(len(nums)*rowsPerGroup)))
  box=(round(column*im.width/cols),lo,round((column+1)*im.width/cols),hi);crop=im.crop(box)
  out.paste(crop,((frame%3)*cw,(frame//3)*ch))
  result['cells'].append({'mgo':n,'frame':frame,'sourceRect':list(box)})
 dst=E/f'mgo{n}-{version}-reflow.png';assert not dst.exists();out.save(dst);print(dst)
(E/('batch-'+sys.argv[2].replace(',','-')+'-'+version+'-generation.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
