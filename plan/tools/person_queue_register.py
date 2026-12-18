"""Append chapter 1/2 human sprite groups without replacing existing work."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2]
def rd(p):return json.loads((R/p).read_text(encoding='utf-8-sig'))
def wr(p,o):(R/p).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
events=rd('plan/inventory/人物/event-sprite-inventory.json')
# Visual classification of original first frames; names are not inferred from dialogue co-occurrence.
humans=[2,3,4,6,7,13,14,16,18,20,21,29,30,31,32,33,34,35,40,41,42,48,49,50,51,56,72,76,79,90,92,95,96,100,102,104,105,106,107,110,111,113,117,121,122,124,125,127,129,131,140,141,142,143,144,146,147,148,149,151,153,156,158,159,163,173,175,178,179,181,183,185,193,194,195,197,207,212,214,215,222,223,224,225,226,227,229,230,234,235,237,239,240,241,244,245,247,248,251,252,267,279,292,294,307,313,315,317,321,338,339,342,353,355,363,365,366,367,402,405,407,408,410,423,438,442,443,446,601,602,628]
known={2:('李逍遥','hero'),3:('赵灵儿','hero'),7:('林月如','hero'),32:('王小虎','npc-portrait'),207:('苗人首领候选','enemy'),21:('苗人首领衣装差异候选','enemy')}
boss={21,207,251,402} # 251蛇妖战斗外形、402蛇妖剧情人形；其余身份待原事件进一步核对。
q=rd('plan/queue/C2-sprites.json');by={u['target']['mgo']:u for u in q};added=[]
for n in humans:
 ev=events.get(str(n),[])
 if not ev:continue
 ch=min(e['chapter'] for e in ev);name,category=known.get(n,(f'原版人物组{n}（身份待核）','npc-plain'))
 if n in [251,402]:name,category='蛇妖男形态候选','enemy'
 style='boss-non-chibi' if n in boss else 'chibi'
 if n not in by:
  u={'id':f'C2-mgo{n}','order':n*10,'type':'sprite-set','target':{'mgo':n,'name':name,'chapters':sorted(set(e['chapter'] for e in ev))},'chapter':ch,'category':category,'style':style,'status':'todo','attempts':0,'outputs':[],'checks':{},'refs':['plan/inventory/人物/event-sprite-inventory.json',f'resources/pal98-catalog/mgo/{n:04d}.png'],'spec':'plan/美术规格-2.5D兼容.md','notes':'前两章原事件出场，原版联系表目检为人物或人形Boss；具体身份与动作阶段制作前核实。'}
  q.append(u);by[n]=u;added.append(n)
 u=by[n];u['chapter']=ch;u['category']=category;u['style']=style
 u['styleByContext']={'story':style};u['categoryEvidence']={'verified':n in known and n not in [21,207],'basis':'original sprite contact sheets; named identities only where already verified','references':['plan/inventory/人物/原版人物候选-1.jpg','plan/inventory/人物/原版人物候选-2.jpg','plan/inventory/人物/原版人物候选-3.jpg']}
 u['target']['name']=name;u['target']['eventReferences']=ev
# Four-direction heroine standing group is required separately from walking.
if 400 not in by:
 q.append({'id':'C2-mgo400','order':4000,'type':'sprite-set','target':{'mgo':400,'name':'林月如四向站立','identityBasis':'执行计划明确mgo400不是换装'},'chapter':2,'category':'hero','style':'chibi','status':'todo','attempts':0,'outputs':[],'checks':{},'refs':['plan/CODEX-执行计划.md','resources/pal98-catalog/mgo/0400.png'],'spec':'plan/美术规格-2.5D兼容.md','notes':'用户已确认月如剧情定型；本组与换装分开。'})
 added.append(400)
q.sort(key=lambda u:u['order']);wr('plan/queue/C2-sprites.json',q)
wr('plan/inventory/人物/queue-registration.json',{'newGroups':added,'humanEventGroups':len(humans),'totalQueue':len(q),'scope':'chapters 1/2 initial event sprites plus explicit mgo400; script-assigned variants require continued audit','excluded':'objects, effects, animals and creatures; existing queue entries retained','status':'registered, not generated or accepted'})
print('added',len(added),'queue total',len(q))
