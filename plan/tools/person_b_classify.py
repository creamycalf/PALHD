"""One row per current npc-plain queue entry, based on original contact sheets."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/人物B'
q=json.loads((R/'plan/queue/C2-sprites.json').read_text(encoding='utf-8-sig'))
cat=json.loads((R/'resources/pal98-catalog/mgo/manifest.json').read_text(encoding='utf-8-sig'))
frames={a['chunk']:len(a['frames']) for a in cat['assets']}
classes={
 '村民男':[14,41,112,113,117,119,129,130,131,342,344],
 '村民女':[42,51,140,143,144,146,147,148,149,446],
 '老人':[90,120,121],
 '小孩':[76,79,151,153,156,158,159],
 '店家与商贩':[6,48,49,96,247,353,442],
 '官差与门丁':[99,100,102,107,127,163,204,410,414],
 '文士':[16,33,92,103,104,351,355],
 '道士':[34,40],
 '和尚':[95,135],
 '渔夫':[35,197],
 '壮汉':[18,19,56,316,317,367,370],
 '街头艺人':[72,234,601,602],
 '少数民族村民':[202,203,218,423,443,545,549,554],
 '非路人-物件或特效':[1,11,43,47,50,52,69,88,196,230,231,239,254,255,262,263,300,304,305,363,462,463,466,468,469,470,486,491,529,568,587,635],
 '非路人-动物或妖怪':[59,257,266,339,369,445,460,472,473,474,475,481,482,489,493,500,501,514,591,624,625],
 '待核-疑似具名人物或敌人':[29,30,105,106,110,111,122,124,125,134,141,142,173,175,177,178,179,181,183,185,194,195,214,215,222,223,224,225,226,227,229,235,237,240,241,248,252,267,279,292,294,307,313,314,315,321,347,349,350,356,357,386,399,401,403,405,407,408,438,452,453,483,492,516,526,527,531,532,536,552,562,578,583,593,595,597,598,599,600,609,610,623,628]
}
mapping={}
for cls,nums in classes.items():
 for n in nums:
  assert n not in mapping,n
  mapping[n]=cls
rows=[]
for u in sorted([x for x in q if x.get('category')=='npc-plain'],key=lambda x:(x['chapter'],x['order'])):
 n=u['target']['mgo'];cls=mapping.get(n,'待核-未定类别')
 rows.append({'mgo':n,'chapter':u['chapter'],'groupCategory':cls,'frames':frames.get(n,0),'productionEligible':not cls.startswith(('非路人','待核')),'basis':'原版首帧候选联系表目检；原组动作与立绘身份制作前再核','sourceSheet':f'plan/inventory/人物B/全部路人候选-{sorted(x["target"]["mgo"] for x in q if x.get("category")=="npc-plain").index(n)//70+1}.jpg'})
assert len(rows)==len({r['mgo'] for r in rows})
(E/'群像分类.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
from collections import Counter
print(len(rows),dict(Counter(r['groupCategory'] for r in rows)))
assert not any(r['groupCategory']=='待核-未定类别' for r in rows)
