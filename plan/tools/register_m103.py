from check_m103 import R,E,HD,rd,wr,reports,segs
q=rd(R/'plan/queue/M1-maps.json');mf=rd(HD/'scenes/manifest.json')
for s,c in zip(segs,reports):
 u=next(u for u in q if u['id']==s['id'].rsplit('-v',1)[0]);v=int(s['id'].rsplit('-v',1)[1])
 u['attempts']=max(u['attempts'],v);u['outputs']=list(dict.fromkeys(u['outputs']+['resources/pal98-hd/'+s['image'],'plan/inventory/M1-03/new-review.jpg']))
 c['aiReview']='花草和多层树冠符合新方向，无人物动物；首稿栅栏/房屋存在布局偏移，不能作为重复纹理误报放行。' if c['verdict']=='fail' else '森林下缘与两侧草地保留、花草和树冠丰富；配准通过，整组接缝未通过。'
 c['seamReview']='nine-tile-seams.jpg可见块间亮度/草色不连续；不整组启用'
 u['checks']=c;u['status']='rework' if c['verdict']=='fail' else 'autochecked'
 if c['verdict']=='fail' and v>=3:u['status']='needs-human'
 u['notes']=f'本窗第{v}稿；配准{c["verdict"]} badTiles={c["badTiles"]},maxShift={c["maxShift"]}；整组接缝未过，active=false；原运行映射保持。'
 s['review']=u['status'];old=next((i for i,vv in enumerate(mf['segments']) if vv['id']==s['id']),None)
 if old is None:mf['segments'].append(s)
 else:mf['segments'][old]=s
parent=next(u for u in q if u['id']=='M1-character15-pre-1-nw-rework')
parent['outputs']=list(dict.fromkeys(parent['outputs']+['resources/pal98-hd/'+s['image'] for s in segs]))
parent['checks'].update(batch='plan/inventory/M1-03/new-checks.json',sheet='plan/inventory/M1-03/nine-tile-seams.jpg',partial=True)
parent['notes']='九块均有候选；r01-r05配准unknown保留；r06历史pass；r07本窗pass但整组接缝未过；r08/r09见本窗检查及返修状态。原误绘湖大块仍未替换，需配准和接缝核齐。'
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-M1-余杭-03 2026-12-04')
try:wr(HD/'scenes/manifest.json',mf)
finally:lock.unlink()
wr(R/'plan/queue/M1-maps.json',q)
print('Registered inactive candidates and queue')
