from pathlib import Path
import json,hashlib
from PIL import Image
R=Path.cwd();D=R/'resources/pal98-hd/actors/hero-samples-2026-12-07';out=[]
for p in D.glob('*.png'):
 im=Image.open(p);out.append({'file':str(p.relative_to(R)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'size':im.size,'mode':im.mode,'tool':'builtin image_gen','enabled':False})
(D/'generation-records.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
