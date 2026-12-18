"""Attach actual concept/original/batch source hashes to owned generation logs."""
from pathlib import Path
import json,hashlib,sys
R=Path(__file__).resolve().parents[2]
n=int(sys.argv[1]);v=sys.argv[2];refs=sys.argv[3:]
p=R/f'plan/inventory/人物/mgo{n}-{v}-generation.json';d=json.loads(p.read_text(encoding='utf-8-sig'))
d['sourceReferences']=refs
for ref in refs:d.setdefault('sourceSHA256',{})[ref]=hashlib.sha256((R/ref).read_bytes()).hexdigest()
d['owner']='仙剑98重制-人物B'
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
