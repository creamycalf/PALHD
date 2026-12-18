"""Serialize a single owned queue-unit write with manifest writers; retain other units."""
from pathlib import Path
from datetime import datetime
import json,hashlib,time,uuid
R=Path(__file__).resolve().parents[2]
def save_unit(unit,queue='C2-sprites.json'):
 lock=R/'plan/locks/manifest.lock';owner='仙剑98重制-人物 '+datetime.now().strftime('%Y-%m-%d %H:%M:%S')+' '+uuid.uuid4().hex
 for retry in range(61):
  try:
   with lock.open('x',encoding='utf-8') as f:f.write(owner)
   break
  except FileExistsError:
   if retry==60:raise RuntimeError('共享锁忙，本单元队列未写入')
   time.sleep(1)
 try:
  p=R/'plan/queue'/queue;before=p.read_bytes();q=json.loads(before.decode('utf-8-sig'));i=next(i for i,u in enumerate(q) if u['id']==unit['id']);q[i]=unit
  expected=(json.dumps(q,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
  if hashlib.sha256(p.read_bytes()).digest()!=hashlib.sha256(before).digest():raise RuntimeError('队列写前变化，取消写入')
  if lock.read_text(encoding='utf-8')!=owner:raise RuntimeError('共享锁归属变化，取消写入')
  tmp=p.with_name(p.name+'.人物-'+uuid.uuid4().hex+'.tmp');tmp.write_bytes(expected);tmp.replace(p)
  if p.read_bytes()!=expected:raise RuntimeError('队列写后变化，需要重新读取')
 finally:
  if lock.exists() and lock.read_text(encoding='utf-8')==owner:lock.unlink()
