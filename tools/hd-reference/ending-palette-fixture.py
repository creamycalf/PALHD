"""Read-only native palette and FBP data for ending presentation review."""
import json
from extract import ROOT,SRC,chunk,yj2
pal=(SRC/'pat.mkf').read_bytes()
palettes=[]
for n in range(9):
    colors=chunk(pal,n)
    palettes.append([v for i in range(256) for v in [colors[i*3]<<2,colors[i*3+1]<<2,colors[i*3+2]<<2,255]])
fbp=(SRC/'fbp.mkf').read_bytes()
out={'source':'original PAL98 FBP and PAT chunks; no gameplay data writes','palettes':palettes,
     'pictures':{str(n):list(yj2(chunk(fbp,n))) for n in [62,64,71]}}
(ROOT/'qa/ending-palette-fixture.json').write_text(json.dumps(out),'utf8')
