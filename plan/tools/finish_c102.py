from pathlib import Path
from collections import Counter
import json
R=Path(__file__).resolve().parents[2];HD=R/'resources/pal98-hd';E=R/'plan/inventory/C1-02'
def rd(p):return json.loads(p.read_text(encoding='utf-8'))
def wr(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
mf=rd(HD/'scenes/manifest.json');q=rd(R/'plan/queue/M1-maps.json');checks=rd(E/'vegetation-v2-checks.json');segments=rd(E/'vegetation-v2-segments.json')
for s,c in zip(segments,checks):
 n=int(s['id'].split('-r')[1][:2]);u=next(u for u in q if u['id']==s['id'][:-3]);u['attempts']+=1
 c.update(vegetationVisualReview='花草多色、草色变化、树冠多层多叶型，丰富度符合新方向；原边界视觉大致对应，未用目检替代unknown。',boundaryReview='红区细碎位置/事件保护带需局部核查；整组接缝与剩余r07-r09未完成',userConfirmation='pending chapter review',integration='inactive candidate')
 u.update(status='review',outputs=u['outputs']+['resources/pal98-hd/'+s['image'],'plan/inventory/C1-02/vegetation-v2-review.jpg'],checks=c,notes='新第⑦项返修v2，布局沿原版，色彩/花草/多品种树冠按十里坡金样；没有向模型喂预览遮罩。旧v1不启用。'+('配准pass；' if c['verdict']=='pass' else '配准unknown，不当pass；')+'红区细节及整组接缝待核，不切换旧运行映射。')
 s['review']='reference-only-pending-boundaries-and-seams';mf['segments'].append(s)
parent=next(u for u in q if u['id']=='M1-character15-pre-1-nw-rework');parent['notes']='拆九块；r01-r06新植被v2候选review（1pass/5unknown），红区细节/接缝待核；r07-r09待做。旧树林误画湖的运行大块保持映射，必须整组通过后串行切换。';parent['outputs']+=['resources/pal98-hd/'+s['image'] for s in segments];parent['checks']={'batch':'plan/inventory/C1-02/vegetation-v2-checks.json','sheet':'plan/inventory/C1-02/vegetation-v2-review.jpg','partial':True}
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-C1-人物圣经-02 2026-12-04')
try:wr(HD/'scenes/manifest.json',mf)
finally:lock.unlink()
wr(R/'plan/queue/M1-maps.json',q);wr(E/'vegetation-v2-checks.json',checks)
# G0历史室外金样也按新第⑦项回查；不修改未获得确认的旧图。
g=rd(R/'plan/queue/G0-golden.json')
for u in g:
 if u['id'] in ['G0-map1','G0-map4']:
  u['status']='rework';u['checks']['vegetationAudit20261204']='fail: 草地/绿化未达新植被金样；配准历史pass仍保留但不能代替第⑦项';u['notes']+='；2026-12-04新第⑦项复核转rework，按三层重新制作，旧候选保留。'
wr(R/'plan/queue/G0-golden.json',g)
wr(E/'g0-vegetation-audit.json',{'G0-map1':'rework: 天然草地平淡，按zones丰富，农田不改','G0-map4':'rework: 草地无足够野花/草色变化','G0-map6':'not-applicable: 水/机关石台为主；不新增地面植被','G0-map10':'not-applicable: 室内','sheet':'plan/inventory/G0-01/maps-review-final.jpg'})
# 灯位初稿：该树林子区域和孤立床榻没有从原图辨认出的发光物，保持空表。
for n in [1,20]:
 p=R/f'pal-25d/data/lights/map{n}.json'
 if not p.exists():wr(p,{'map':n,'lights':[],'windows':{'list':[]},'status':'draft','scope':'C1-02候选子区域；不代表整图灯位已核齐','note':'本批未辨认到发光物；不编造灯位'})
p=R/'plan/待确认.md';text=p.read_text(encoding='utf-8');text+='\n| 2026-12-04 | C1-02 苗人首领剧情 | HD RGM59黑衣包头；MGO21/207身份与衣装差异需核实 | resources/pal98-hd/characters/bible/苗人首领-story-v1.png | 保留review，不画全套；冻结战斗五帧不变 |\n| 2026-12-04 | M1 map20床榻 | 独立床榻候选，配准工具零采样unknown | plan/inventory/C1-02/map20-registration.jpg | 不启用，等待实际场景与足点核实 |\n| 2026-12-04 | M1 map1西北新植被 | r01-r06 v2花草和多品种树冠；1pass/5unknown，红区及接缝未验收 | plan/inventory/C1-02/vegetation-v2-review.jpg | r07-r09继续做，整组核齐前保留旧运行映射 |\n';p.write_text(text,encoding='utf-8')
p=R/'plan/STATUS.md';text=p.read_text(encoding='utf-8');updates={'当前阶段':'第1章持续模式；C1新增5 accepted-auto/1 review；余杭新植被r01-r06 v2候审，第1章未可验收','C1 人物圣经':'66单元：2 accepted、5 accepted-auto、5 review、54 todo；新秀兰/酒剑仙/张四/香兰/王小虎自审，首领剧情候审','M1 地图队列':f'{len(q)}单元；余杭西北九子块，r01-r06 v2 review、r07-r09 todo；旧室外98块按新⑦项复核50返修/23植被目检通过/11不适用/14待区域近查','G0 定标':'2 accepted、6 review、2 rework；map1/4按新植被⑦项退回，map6水/石台与map10室内不套野花要求','下一个窗口':'仙剑98重制-M1-余杭-03；先同步review，核r01-r06红区与接缝，继续r07-r09；再按第1章返修队列推进','冻结检查':'2996既有HD非JSON非TXT字节未变；核心5/5；plan/inventory/C1-02/freeze-check.json','入口与基线':'批量返修前本地存档b18f4e3；本窗最终提交见交接卡。只本地，不推送'}
lines=text.splitlines()
for i,line in enumerate(lines):
 if line.startswith('| '):
  key=line.split('|')[1].strip()
  if key in updates:lines[i]=f'| {key} | {updates[key]} | 2026-12-04 | Codex |'
text='\n'.join(lines)+'\n';text=text.replace('## 待协调（Codex ↔ Claude）','## 待协调（Codex ↔ Claude）\n- 2026-12-04：check_region对map20小块零采样、map1西北纯地面/树冠缺少可信纹理时均unknown；未改工具，候选停review。请提供适用于天然区域边界/小物件的检查支持。\n- 2026-12-04：新三层植被规格已执行；禁止旧暗色/禁花/仅纹理提示词。98旧室外块复核见C1-02/outdoor-vegetation-audit.json，G0 map1/4转rework。\n- 用户已清理android/build、archive/local-test-cache及三个旧包；2026-12-03-yuhang4-stage保留，build后续自动重建，不当故障。')
text=text.replace('- plan/exceptions.md为空；本窗13次生图、4个人物单元review；用户待确认见plan/待确认.md，提示词/哈希/来源见plan/inventory/G0-03/generation-log.json。灵儿v2用户确认通过；新候选无用户验收或试玩结论。','- 当前证据：plan/inventory/C1-02/；本窗18次生图（六人物、床榻、五旧植被候选、六新植被候选）；六新植被1pass/5unknown，均未运行接入。第1章未验收，未新开局至苏州试玩。')
p.write_text(text,encoding='utf-8')
print('Saved queue/status/review; C1',dict(Counter(u['status'] for u in rd(R/'plan/queue/C1-bible.json'))),'M1',len(q))
