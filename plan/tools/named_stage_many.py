"""Reuse isolated unit staging for one checkpoint covering several owned groups."""
from pathlib import Path
import sys
p=Path(__file__).with_name('named_stage.py');s=p.read_text(encoding='utf-8')
s=s.replace("seq,queue,uid,prefix=sys.argv[1:5]","seq,queue,uid,prefix=sys.argv[1:5]; uids=uid.split(','); prefix=tuple(prefix.split(','))")
s=s.replace("x['id']==uid","x['id']==u['id']").replace("u['id']==uid","u['id'] in uids")
s=s.replace("shared=mans+[qp,'plan/STATUS.md']", "shared=mans+[qp,'plan/STATUS.md','plan/exceptions.md']")
s=s.replace(' if p==qp:', " if p=='plan/exceptions.md':\n  lines=[x for x in live.splitlines() if x.startswith(('- C2-mgo99：第18条','- C2-mgo103：第18条'))];return b.rstrip()+'\\n'+''.join(x+'\\n' for x in lines if x not in b)\n if p==qp:")
exec(compile(s,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
