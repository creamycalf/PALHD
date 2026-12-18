"""Idempotent queue metadata migration; unresolved identity/tone stays explicit."""
from pathlib import Path
import json, collections, hashlib
R=Path(__file__).resolve().parents[2]
E=R/'plan/inventory/G0-03'
def read(p):return json.loads((R/p).read_text(encoding='utf-8'))
def write(p,d):(R/p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
heroes={'李逍遥','赵灵儿','林月如','阿奴'}
c1=read('plan/queue/C1-bible.json')
known={}
for u in c1:
    for n in u['target'].get('mgo',[]):known[n]=u
pending=[];stats={};removed=[];portrait_outputs=[]
for fn in ['C1-bible','C2-sprites','C3-battle-sprites','G0-golden']:
    q=read(f'plan/queue/{fn}.json');out=[]
    for u in q:
        if fn=='G0-golden' and u['type']!='character-bible':out.append(u);continue
        t=u['target'];name=t.get('name','');source=u
        if isinstance(t.get('mgo'),int):source=known.get(t['mgo'],u)
        st=source['target'];name=st.get('name',name)
        kind=t.get('kind')
        if name in heroes or kind=='f' or st.get('f'):cat='hero'
        elif kind=='abc' or st.get('abc'):cat='enemy'
        elif st.get('rgm'):cat='npc-portrait'
        else:cat='npc-plain'
        u['category']=cat
        u['style']='creature' if cat=='enemy' else 'chibi'
        u['styleByContext']={'story':'chibi','battle':'creature'} if cat=='enemy' else {'story':'chibi','battle':'chibi'}
        u['categoryEvidence']={'basis':'explicit known C1 IDs only; mgoCandidates not treated as identities','source':source['id']}
        if source is u and fn=='C2-sprites' and not name:
            u['categoryEvidence']['verified']=False
            u['categoryEvidence']['note']='暂按无立绘剧情组登记；尚未目检原版以排除妖怪/物件，制作前必须核对'
            pending.append({'id':u['id'],'reason':'未具名MGO不能仅由无rgm推断是路人；需原版造型复核','mgo':t.get('mgo')})
        if fn=='C1-bible' and cat=='npc-plain':removed.append(u);continue
        if name!='林月如' and any('/portraits/' in '/'+p for p in u.get('outputs',[])):
            u['status']='needs-human';u['notes']+='；越界立绘输出需用户核查；现有对话立绘不改。';portrait_outputs.append(u['id'])
        if u['type']=='character-bible':
            refs=[]
            for n in st.get('rgm',[]):
                ps=sorted((R/'resources/pal98-hd/portraits').glob(f'rgm-{n:04}-*.png'))
                if ps:refs.append(ps[0].relative_to(R).as_posix())
            if name=='林月如':refs=['resources/pal98-hd/characters/bible/林月如-portrait-golden-v1.png']
            u['sourceReferences']=list(dict.fromkeys(u.get('sourceReferences',[])+refs))
            u['checks']['hdPortraitDetailReview']='pending visual review; references added, not verification'
        out.append(u)
    write(f'plan/queue/{fn}.json',out);stats[fn]=dict(collections.Counter(x.get('category') for x in out if x.get('category')))
write('plan/inventory/G0-03/removed-npc-plain-bibles.json',removed)
# Bible metadata source references are documentation only; never touch runtime portrait manifests.
for p in (R/'resources/pal98-hd/characters/bible').glob('*.json'):
    if p.name=='manifest.json':continue
    d=json.loads(p.read_text(encoding='utf-8'));name=d.get('name');u=next((u for u in read('plan/queue/C1-bible.json') if u['target'].get('name')==name),None)
    if not u:continue
    refs=u.get('sourceReferences',[])
    d['sourceReferences']=list(dict.fromkeys(d.get('sourceReferences',[])+refs))
    d['sourceSHA256']={**d.get('sourceSHA256',{}),**{p:hashlib.sha256((R/p).read_bytes()).hexdigest() for p in refs}}
    d['hdPortraitDetailReview']='阿奴眼睛、耳环、分层项链不符高清rgm27，转rework' if name=='阿奴' else 'pending'
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for fn in ['C1-bible','G0-golden']:
    q=read(f'plan/queue/{fn}.json')
    for u in q:
        if u['target'].get('name')=='阿奴':
            u['status']='rework';u['notes']+='；高清RGM27复核：需金色圆环耳环、红白与绿色分层珠链、蓝灰眼睛；战斗三姿势统一裙装，原设定不作金样。'
    write(f'plan/queue/{fn}.json',q)
segments=read('resources/pal98-hd/scenes/manifest.json')['segments']
maps=read('plan/inventory/maps.json')['maps'];tones={}
rules=[('horror',['blackwater','黑水','将军冢','鬼阴山','锁妖塔','mass grave','ghost mountain','demon tower']),('sacred',['temple','寺','女娲','蜀山','shushan']),('serene',['仙灵','仙島','fairy island','shenm','神木','圣姑']),('gloomy',['cave','洞','蜘蛛','spider','dungeon','labyrinth']),('bright',['余杭','yuhang','suzhou','苏州','扬州','京城','shilipo','十里坡'])]
for m in maps:
    n=m['map'];text=' '.join(str(x.get('prompt','')) for x in segments if x['map']==n).lower();tone=None;basis=None
    for k,words in rules:
        if any(w.lower() in text for w in words):tone=k;basis='existing scene prompt locality keyword (not original-script confirmation)';break
    if n in [1,4,10,12]:tone='bright';basis='G0 known Yuhang/Shilipo locality'
    if n in [6]:tone='serene';basis='G0 known Fairy Island lotus mechanism'
    if not tone:tone='gloomy' if m['place']=='indoor' and m.get('chapter') not in [1,2,4,5] else 'bright';basis='provisional neutral tone, locality not yet verified'
    tones[str(n)]={'map':n,'tone':tone,'basis':basis,'originalPlotVerified':False,'chapter':m.get('chapter'),'sceneIndices':m['scenes'],
       'variants':{'base':{'tone':tone,'verification':'pending'},'night-if-scripted':{'tone':'gloomy','enabled':False,'note':'仅登记条件，不创建原作不存在的夜晚状态'}}}
write('plan/inventory/tone.json',{'date':'2026-12-04','status':'draft-pending-original-plot-verification','maps':tones,'note':'tone字段已补齐；不得把关键词/章节推断写成原剧情已核对。恐怖地域批量前须先做样板确认。'})
q=read('plan/queue/M1-maps.json')
for u in q:u['tone']=tones[str(u['target']['map'])]['tone'];u['toneVerified']=False
write('plan/queue/M1-maps.json',q)
write('plan/inventory/G0-03/metadata-supplement.json',{'categories':stats,'removedNpcPlain':len(removed),'portraitOutputsNeedsHuman':portrait_outputs,'unresolvedMgo':pending,'toneCounts':dict(collections.Counter(v['tone'] for v in tones.values())),'tonePlotReview':'pending','C3ExistingUnits':len(read('plan/queue/C3-battle-sprites.json'))})
print(json.dumps({'categories':stats,'unresolvedMgo':len(pending),'toneMaps':len(tones),'removedNpcPlain':len(removed)},ensure_ascii=False))
