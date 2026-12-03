"""P0 queue authoring only. Reads original data; writes plan/ only; no images."""
from pathlib import Path
import json, struct, collections, hashlib
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
def read(p): return json.loads((ROOT / p).read_text(encoding='utf-8-sig'))
def write(p, v):
    p = ROOT / p; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(v, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

# firstScene is a zero-based SSS row, not the production scene number (row + 1).
CH = {1:'余杭—十里坡—仙灵岛（含梦境序幕，苏州前）',2:'苏州—林家堡—隐龙窟',
      3:'白河村—玉佛寺—黑水镇—将军冢—鬼阴山',4:'扬州—蛤蟆山—山野客栈',
      5:'京城—尚书府—蜘蛛森林',6:'蜀山—锁妖塔',7:'圣姑居—神木林—桃源',
      8:'大理—女娲神殿—试炼窟',9:'回梦仙游—十年前南诏与余杭',10:'南诏终局—结局'}
inv = read('plan/inventory/maps.json')
def chapter(s, m=None):
    if s is None: return None
    if m in [101,102,108,126]: return 4
    if s <= 20: return 1
    if s <= 47: return 2
    if s <= 78: return 3
    if s <= 99: return 4
    if s <= 143: return 5
    if s <= 171: return 6
    if s <= 200: return 7
    if s <= 243: return 8
    if s <= 271: return 9
    return 10

for r in inv['maps']:
    r['chapter'] = chapter(r['firstScene'],r['map'])
    r['productionScene'] = r['firstScene']+1 if r['firstScene'] is not None else None
    r['sceneIndexConvention'] = 'firstScene/scenes 为 SSS 零基行号；productionScene 为游戏一基场景号'
write('plan/inventory/maps.json',inv)
maps = {r['map']:r for r in inv['maps']}
write('plan/inventory/chapters.json', {'chapters':[{'chapter':c,'title':t,'maps':[r['map'] for r in inv['maps'] if r['chapter']==c]} for c,t in CH.items()],
 'method':'按首次使用场景和地域分组；地图复用只入队一次。第8–10章保留回梦、试炼与终局的原脚本执行顺序，回访复用地图不另复制，不按编号重排剧情。未使用地图 chapter=null。',
 'references':['resources/pal98-runtime/sss.mkf','https://pal.52pk.com/pal1/20060331/57065.html'],
 'referenceCaution':'外部 DOS 坐标表只辅助辨认地域，不直接套用其场景号；以本地98数据为准。'})

def unit(id, order, typ, target, ch, status='todo', refs=None, notes=''):
    return dict(id=id,order=order,type=typ,target=target,chapter=ch,refs=refs or [],spec='plan/美术规格-2.5D兼容.md',status=status,attempts=0,outputs=[],checks={},notes=notes)

q=[]
for r in inv['maps']:
    m=r['map']; st=r['status']; ref=f'resources/pal98-reference/map-{m}-composite-full.png'
    if st=='unused':continue
    reports=read(f'pal-25d/data/check/map{m}-regions.json')['regions'] if (ROOT/f'pal-25d/data/check/map{m}-regions.json').exists() else []
    bad=[x for x in reports if x['verdict'] in ['fail','warn']]
    notes='；'.join(f"{x['id']}={x['verdict']}，badTiles={x['badTiles']}，maxShift={x['maxShift']}，联系表 {x['sheet']}" for x in bad)
    checks={'registrationReport':f'pal-25d/data/check/map{m}-regions.json','flaggedRegions':bad,'verdictCounts':dict(collections.Counter(x['verdict'] for x in reports))} if reports else {}
    if st in ['lowres','integrated']:
        u=unit(f'M1-map{m}-'+('upscale' if st=='lowres' else 'registration'),r['order'],'map-upscale' if st=='lowres' else 'map-registration',{'map':m},r['chapter'], 'todo' if st=='lowres' else 'integrated',[ref],('超分评估，不重画。' if st=='lowres' else '配准检查；integrated 仅表示已接入，未获视觉验收。')+notes)
        u['checks']=checks;q.append(u);continue
    assert st=='todo',st
    # Reference canvas origin (16,32); content and target are world logical pixels.
    a=np.array(Image.open(ROOT/ref).convert('RGB').crop((16,32,2064,2080)))
    mask=np.max(a,axis=2)>6
    ys,xs=np.where(mask)
    if not len(xs):raise ValueError(f'map{m} has no content')
    bounds=[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)]
    n=0
    for y in range(bounds[1],bounds[3],496):
        for x in range(bounds[0],bounds[2],496):
            w=min(512,bounds[2]-x);h=min(512,bounds[3]-y)
            if not mask[y:y+h,x:x+w].any():continue
            n+=1
            u=unit(f'M1-map{m}-r{n:02}',r['order'],'map-region',dict(map=m,x=x,y=y,w=w,h=h,pixelsPerLogicalPixel=3,worldOriginInFull=[16,32],overlap=16,feather=16),r['chapter'],refs=[ref],notes=notes)
            u['suborder']=n;u['checks']=checks;q.append(u)
    # Verify every nonblack original pixel is covered.
    cov=np.zeros_like(mask)
    for u in q:
        t=u['target']
        if t.get('map')==m and u['type']=='map-region':cov[t['y']:t['y']+t['h'],t['x']:t['x']+t['w']]=True
    assert np.all(cov[mask])
u=unit('M1-character15-pre-1-nw-rework',maps[1]['order'],'map-region',dict(map=1,region='character15-pre-1-nw'),1,'rework',
 ['plan/STATUS.md','resources/pal98-reference/map-1-composite-full.png','pal-25d/data/batch/map1-p1.jpg'],
 '已确认内容错误：原版树林被画成湖。等G0地图金样后返修；原区域大于512，执行时先拆为≤512逻辑像素、重叠16的小块，不整块重画；不能因配准pass放行。')
q.append(u);q.sort(key=lambda u:(u['order'],u.get('suborder',0),u['id']));write('plan/queue/M1-maps.json',q)

# Original portrait usage evidence, rather than trusting old generated image labels.
b=(ROOT/'resources/pal98-runtime/sss.mkf').read_bytes()
def chunk(n):a,z=struct.unpack_from('<II',b,n*4);return b[a:z]
script=chunk(4);sc=chunk(1);ev=chunk(0);offsets=chunk(3);msg=(ROOT/'resources/pal98-runtime/m.msg').read_bytes()
ops=[struct.unpack_from('<4H',script,i) for i in range(0,len(script),8)]
portrait=0; usage=collections.defaultdict(list)
for i,(op,a,bb,c) in enumerate(ops):
    if op in (0x3b,0x3e):portrait=0
    if op in (0x3c,0x3d):portrait=a
    if op==0xffff and portrait and a*4+8<=len(offsets):
        x,y=struct.unpack_from('<II',offsets,a*4);t=msg[x:y].decode('gb18030',errors='replace').strip()
        if t.endswith('：') and len(t)<18:usage[portrait].append({'script':i,'label':t[:-1]})
write('plan/inventory/portrait-dialogue-evidence.json',dict(usage))

# Named rows merge expression variants. Unnamed original portraits remain explicit
# inventory entries, never invented identities. Numeric MGO evidence may be unknown.
people=[('李逍遥',list(range(1,11)),1,[2]),('赵灵儿',list(range(11,20))+[88,89,90,91],1,[3]),('林月如',list(range(21,27)),2,[7]),('阿奴',list(range(27,33)),7,[5]),
('秀兰',[33,34,35],1,[]),('唐钰',[36],8,[]),('酒剑仙',[37],1,[]),('江少云',[38],3,[]),('张四',[39],1,[]),('刘晋元',[40],2,[]),('姬三娘（女飞贼）',[41,42],4,[]),('天鬼皇',[43],6,[]),('盖罗娇',[44],4,[26]),('白苗族长',[45],8,[]),('阿桃',[46],7,[]),('姜婉儿',[47],6,[]),('彩依',[48,49],5,[]),('韩梦慈',[50,51],3,[]),('香兰',[52],1,[]),('毒娘子',[53],5,[]),('李大娘',[54,55],1,[]),('莺莺夫人',[56],5,[]),('蛇妖男',[57],2,[]),('蜀山前辈遗灵',[58],6,[]),('苗人首领',[59],1,[]),('石长老',[60],3,[]),('判官',[61],6,[]),('扬州太守',[62],4,[]),('剑圣',[63],4,[]),('林天南',[64],2,[]),('韩医仙',[65],3,[]),('骆员外',[66],3,[]),('刘夫人（云姨）',[67],5,[]),('RGM68未具名NPC',[68],5,[]),('书中仙',[69],6,[]),('巫王',[70,71],8,[]),('灵月宫主',[72],9,[]),('巫后（林青儿）',[73],9,[525]),('幼年赵灵儿',[74],9,[]),('回梦妇人（身份待核）',[75],9,[]),('婢女阿香',[76],5,[]),('姥姥',[77],1,[]),('拜月教主',[80,81],10,[]),('圣姑',[82],7,[]),('金蟾鬼母',[83,84],4,[]),('幼年李逍遥',[85],9,[]),('小石头（智泽）',[86],3,[]),('王小虎',[87],1,[32])]
catalog=read('resources/pal98-catalog/rgm/manifest.json')
present={x['chunk'] for x in catalog['assets']}
covered={r for _,rs,_,_ in people for r in rs}
assert present<=covered, present-covered
# MGO candidates from same straight-line event script, stop at control transfers.
candidates=collections.defaultdict(set)
sprite_ch=collections.defaultdict(set)
for si in range(len(sc)//8-1):
    m,a,bb,start=struct.unpack_from('<4H',sc,si*8);end=struct.unpack_from('<H',sc,(si+1)*8+6)[0]
    for e in range(start,end):
        row=struct.unpack_from('<16H',ev,e*32);mg=row[8]
        if mg:sprite_ch[mg].add(chapter(si,m))
        for entry in row[4:6]:
            if not entry or not mg:continue
            for op,x,y,z in ops[entry:entry+80]:
                if op in (0,1,2,3):break
                if op in (0x3c,0x3d) and x:candidates[x].add(mg)
bible=[]
for i,(name,rs,ch,mgo) in enumerate(people):
    evidence=sorted({m for r in rs for m in candidates[r]})
    u=unit(f'C1-person-{i+1:02}',(i+1)*10,'character-bible',dict(name=name,mgo=mgo,rgm=[r for r in rs if r in present],mgoCandidates=evidence),ch,
      refs=['resources/pal98-catalog/mgo/manifest.json','resources/pal98-catalog/rgm/manifest.json','plan/inventory/portrait-dialogue-evidence.json'],
      notes='mgo为已知编号；mgoCandidates仅同事件脚本关联线索，可能是对话对象，不作为身份定论；空mgo待C1按原事件/联系表核对。冻结素材不改。')
    bible.append(u)
# Bosses from the original enemy context, with exact ABC IDs (not fabricated MGO).
enemies=read('resources/pal98-hd/enemy-battle/native-context.json')['enemies']
bosses=[('林月如',2),('苗人头领',1),('蛇妖男',2),('狐妖女',2),('智修',3),('鬼将军',3),('赤鬼王',3),('石长老',3),('女飞贼',4),('金蟾鬼母',4),('金蟾',4),('林天南',5),('毒娘子',5),('天鬼皇',6),('镇狱明王',6),('天鬼王',6),('金龙',6),('木龙',6),('水龙',6),('火龙',6),('土龙',6),('风龙',6),('雷龙',6),('凤凰',7),('木道人',7),('麒麟',8),('水魔兽',8),('树妖',8),('盖罗娇',8),('拜月教主',8),('拜月',8)]
boss_evidence=[]
for name,ch in bosses:
    matches=[e for e in enemies if any(name == x['name'] or (name in ['林月如','石长老','盖罗娇'] and x['name'].startswith(name)) for x in e['objects'])]
    if not matches:continue
    for e in matches:
        if e['abc'] in [x['abc'] for x in boss_evidence]:continue
        boss_evidence.append({'abc':e['abc'],'names':[x['name'] for x in e['objects']],'chapter':ch})
        same=next((u for u in bible if name in u['target']['name'] or (name=='苗人头领' and u['target']['name']=='苗人首领')),None)
        if same:
            same['target'].setdefault('abc',[]).append(e['abc']);same['target'].setdefault('bossChapters',[]).append(ch)
        else:
            bible.append(unit(f'C1-boss-abc{e["abc"]}',1000+e['abc'],'character-bible',dict(name=' / '.join(x['name'] for x in e['objects']),mgo=[],rgm=[],abc=[e['abc']]),ch,refs=['resources/pal98-hd/enemy-battle/native-context.json'],notes='原版战斗Boss；无已证实mgo/rgm编号，不臆造；地图身份后续核对。战斗非Q，冻结五帧不改。'))
# Original internal names differ from story names; include exact resource IDs.
extra_bosses={65:('树妖',7),72:('狐妖女',2),75:('鬼将军',3),77:('木道人',7),87:('苗人首领',1),88:('蛇妖男',2),96:('剑圣',6),99:('毒娘子',5),121:('镇狱明王',6),135:('黑凤凰',7),141:('毒神龙',6),142:('金神龙',6),143:('土神龙',6),144:('火神龙',6),145:('冰神龙',6),146:('风神龙',6),147:('雷神龙',6),150:('水魔兽',8)}
for abc,(name,ch) in extra_bosses.items():
    if any(x['abc']==abc for x in boss_evidence):continue
    e=next(e for e in enemies if e['abc']==abc)
    boss_evidence.append({'abc':abc,'names':[x['name'] for x in e['objects']],'storyName':name,'chapter':ch})
    same=next((u for u in bible if u['target']['name']==name),None)
    if same:same['target'].setdefault('abc',[]).append(abc)
    else:bible.append(unit(f'C1-boss-abc{abc}',1000+abc,'character-bible',dict(name=name,mgo=[],rgm=[],abc=[abc],originalNames=[x['name'] for x in e['objects']]),ch,refs=['resources/pal98-hd/enemy-battle/native-context.json'],notes='剧情名与原战斗内部名分别保留；无已证实mgo/rgm编号，不臆造。战斗非Q；冻结素材不改。'))
write('plan/inventory/boss-evidence.json',boss_evidence)
bible.sort(key=lambda u:u['order']);write('plan/queue/C1-bible.json',bible)

sprites=[]
for row in read('pal-25d/data/sprites/summary.json'):
    if not (row['kinds'].get('height') or row['kinds'].get('foot')):continue
    n=row['chunk'];report=read(f'pal-25d/data/sprites/mgo-{n}.json')
    bad=[{'frame':f['frame'],'types':[t for t in f['flags'] if t in ['height','foot']]} for f in report['flagged'] if any(t in f['flags'] for t in ['height','foot'])]
    chs=sorted(c for c in sprite_ch[n] if c)
    ch=chs[0] if chs else 8
    if n==2:ch=1
    u=unit(f'C2-mgo{n}',0 if n==2 else n*10,'sprite-set',dict(mgo=n,chapters=chs,chapterBasis='原版事件首用；无事件引用暂列第8章全局收口'),ch,refs=[f'pal-25d/data/sprites/mgo-{n}.json',row['sheet']],
      notes=('李逍遥 mgo:2 第 3–11 帧比 0–2 帧矮约 18%，两套来源图混用；等金样确认后处理。' if n==2 else '')+'；'.join(f"帧{x['frame']}:{'/'.join(x['types'])}" for x in bad))
    u['checks']={'anomalies':bad,'kinds':row['kinds'],'sheet':row['sheet']};sprites.append(u)
sprites.sort(key=lambda u:u['order']);write('plan/queue/C2-sprites.json',sprites)

gold=[]
for i,(m,kind,label) in enumerate([(1,'城镇','余杭镇'),(10,'室内','云来客栈大厅'),(4,'野外','十里坡'),(6,'迷宫','仙灵岛莲池机关')]):
    r=maps[m];assert r['chapter']==1
    gold.append(unit(f'G0-map{m}',(i+1)*10,'map-region',dict(map=m,category=kind,name=label,pixelsPerLogicalPixel=3,planningOnly=True),1,
       refs=[f'resources/pal98-reference/map-{m}-composite-full.png','plan/queue/M1-maps.json'],notes=f"代表性整图定标单元，现状{r['status']}、可见密度P10={r['densityVisibleP10']}；开工时选≤512逻辑像素代表块，现有低密度先超分评估，不整图重画；用户确认前停review。"))
for j,name in enumerate(['李逍遥','赵灵儿','林月如','阿奴','李大娘','姥姥']):
    src=next(u for u in bible if u['target']['name']==name)
    u=unit(f'G0-person-{j+1}',50+j*10,'character-bible',src['target'],1,refs=[f"plan/queue/C1-bible.json#{src['id']}"]+src['refs'],notes='G0第1章样板风格定标；月如/阿奴为后续章节主角，提前定标，不代表第1章出场。用户确认前停review；冻结素材不改。')
    u['storyChapter']=src['chapter'];gold.append(u)
write('plan/queue/G0-golden.json',gold)
(ROOT/'plan/exceptions.md').write_text('# 例外清单\n\n| id | 章节 | 问题 | 联系表路径 |\n|---|---|---|---|\n',encoding='utf-8')
summary={'queues':{k:len(read(f'plan/queue/{k}.json')) for k in ['M1-maps','C1-bible','C2-sprites','G0-golden']},'M1types':dict(collections.Counter(u['type'] for u in q)),
 'chapters':{str(c):{'title':t,'maps':sum(r['chapter']==c for r in inv['maps']),'M1':sum(u['chapter']==c for u in q),'C1':sum(u['chapter']==c for u in bible),'C2':sum(u['chapter']==c for u in sprites)} for c,t in CH.items()}}
write('plan/inventory/P0-queue-summary.json',summary);print(json.dumps(summary,ensure_ascii=False))
