"""Read original enemy identities, frame counts and teams before art production."""
from pathlib import Path
import hashlib
import json
import struct
from extract import SRC, chunk

ROOT=Path(__file__).resolve().parents[2]
objects=chunk((SRC/'sss.mkf').read_bytes(),2)
data=(SRC/'data.mkf').read_bytes();enemies=chunk(data,1);teams=chunk(data,2)
words=(SRC/'word.dat').read_bytes()
# Win98 OBJECT has seven WORDs; ENEMY has 35 WORDs; each team has five IDs.
assert len(objects)%14==0 and len(enemies)%70==0 and len(teams)%10==0
team_records=[list(struct.unpack_from('<5H',teams,i)) for i in range(0,len(teams),10)]
used={v for t in team_records for v in t if 0<v<65535}
catalog=json.loads((ROOT/'resources/pal98-catalog/abc/manifest.json').read_text('utf8'))
records=[]
for g in catalog['assets']:
    n=g['chunk'];ids=[i for i in sorted(used) if i*14<len(objects) and struct.unpack_from('<H',objects,i*14)[0]==n]
    fields=struct.unpack_from('<35H',enemies,n*70)
    records.append(dict(abc=n,objects=[dict(id=i,name=words[i*10:i*10+10].decode('gb18030').strip('\x00 ')) for i in ids],
        idleFrames=fields[0],magicFrames=fields[1],attackFrames=fields[2],idleSpeed=fields[3],
        catalogFrames=len(g['frames']),teams=[dict(team=i,objects=t) for i,t in enumerate(team_records) if any(v in ids for v in t)]))
report=dict(source='Original SSS2 OBJECT, DATA1 ENEMY, DATA2 ENEMYTEAM, WORD.DAT; read only',
            sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [SRC/'sss.mkf',SRC/'data.mkf',SRC/'word.dat']},enemies=records)
(ROOT/'resources/pal98-hd/enemy-battle/native-context.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print(json.dumps([r for r in records if 57<=r['abc']<=64],ensure_ascii=True))
