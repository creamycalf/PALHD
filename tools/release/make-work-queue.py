from pathlib import Path
import json
root=Path.cwd();hd=root/'resources/pal98-hd';coverage=json.loads((hd/'coverage.json').read_text('utf8'))
queue=[]
for category in ['mgo','abc','fire','data','fbp']:
 groups={}
 for key in coverage['categories'][category]['remaining']:
  group=':'.join(key.split(':')[:2]);groups.setdefault(group,[]).append(key)
 for group,frames in groups.items():queue.append({'group':group,'missingFrames':frames,'status':'pending','acceptance':['same original frame IDs, logical bounds and anchor','review alpha, palette and animation in running engine','no script, collision or battle-rule changes']})
(root/'qa/remaster-work-queue.json').write_text(json.dumps({'source':'resources/pal98-hd/coverage.json','tasks':queue,'mapTotal':223,'mapsFullyWalked':0},ensure_ascii=False,indent=2),'utf8')
print('queued groups',len(queue),'missing frames',sum(len(t['missingFrames']) for t in queue))
