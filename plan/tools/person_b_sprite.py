"""Run existing sprite pipeline with a single lock covering manifests and queue."""
from pathlib import Path
import sys
R=Path(__file__).resolve().parents[2]
p=R/'plan/tools/person_assets.py'
s=p.read_text(encoding='utf-8')
s=s.replace("with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-人物 2026-12-04')",'pass')
s=s.replace('finally:lock.unlink()','finally:pass')
# The main person window may update its helper to use person_shared.save_unit.
# We already hold its lock, so update the unit in the live queue directly here.
s=s.replace('save_unit(u)',"wr(R/'plan/queue/C2-sprites.json',q)")
lock=R/'plan/locks/manifest.lock'
queue_lock=R/'plan/locks/queue.lock'
held=[]
try:
 for item in [queue_lock,lock]:
  with item.open('x',encoding='utf-8') as f:f.write('仙剑98重制-人物B 2026-12-07')
  held.append(item)
 before=(R/'plan/queue/C2-sprites.json').read_bytes()
 # The lock is held before reading and until after queue serialization.
 sys.argv=[str(p),'sprite',*sys.argv[1:]]
 assert lock.exists()
 exec(compile(s,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
 assert lock.read_text(encoding='utf-8').startswith('仙剑98重制-人物B')
finally:
 for item in reversed(held):item.unlink()
