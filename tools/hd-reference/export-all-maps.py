"""Decode complete original map references; cached outputs are not rewritten."""
from pathlib import Path
import json
from extract import extract,OUT,ROOT
m=json.loads((ROOT/'resources/pal98-catalog/gop/manifest.json').read_text('utf8'))
failures=[]
for group in m['assets']:
    number=group['chunk']
    if (OUT/f'map-{number}.json').exists() and (OUT/f'map-{number}-composite-full.png').exists():continue
    try:extract(number)
    except Exception as error:failures.append({'map':number,'error':str(error)});print('FAILED',number,error,flush=True)
(OUT/'export-all-report.json').write_text(json.dumps({'expected':len(m['assets']),'decoded':len(list(OUT.glob('map-*-composite-full.png'))),'failures':failures},indent=2),'utf8')
if failures:raise SystemExit(1)
