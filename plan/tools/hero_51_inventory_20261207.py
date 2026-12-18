from pathlib import Path
import json,re,sys,hashlib,collections
R=Path.cwd();E=R/'plan/inventory/主角';sys.path.insert(0,str(R/'pal-25d/tools'));import check_sprites as c
rule=(R/'plan/handoffs/仙剑98重制-人物-规则.md').read_text(encoding='utf-8');sec=rule.split('【21.')[1];groups={}
for name in ['李逍遥','赵灵儿','林月如','阿奴']:
 line=next(x for x in sec.splitlines() if x.strip().startswith('- '+name+'：'));line=re.sub('（[^）]*）','',line);groups[name]=[int(x) for x in re.findall(r'\d+',line)]
assert sum(map(len,groups.values()))==51
q={u['id']:u for u in json.loads((R/'plan/queue/C2-sprites.json').read_text(encoding='utf-8-sig'))};a=c.load_assets();dec=json.loads((R/'plan/review/decisions-2026-12-07.json').read_text(encoding='utf-8'))['items'];rows=[]
def compact(paths):
 pats=collections.defaultdict(list)
 for p in paths:
  m=re.match(r'(.*(?:frame|\-f))(\d+)(\.png)$',p)
  if m:pats[(m[1],m[3])].append(m[2])
  else:pats[(p,'')]=[]
 return '<br>'.join('`'+pre+('{' + ','.join(ids)+'}' if len(ids)>1 else ids[0] if ids else '')+suf+'`' for (pre,suf),ids in pats.items()) or '无已启用HD登记（可能回退原版，未运行核实）'
checks=E/'candidate-check-2026-12-07';chk={n:json.loads((checks/f'mgo{n}-A-review.json').read_text(encoding='utf-8')) for n in [2,3,5,7]}
for name,ns in list(groups.items())+[('待核',[438,516,429])]:
 for n in ns:
  u=q.get(f'C2-mgo{n}',{});active={k:v for k,v in a.items() if k.startswith(f'mgo:{n}:') and not v.get('disabled')};paths=sorted(set(v.get('image','') for v in active.values()));isA=bool(paths) and all('hero-samples-2026-12-07' in p for p in paths)
  issues=[];d=dec.get(f'C2-mgo{n}',{})
  if d.get('note'):issues.append('用户：'+d['note'])
  if n in chk:
   issues.append('A候选自动提示帧：'+(','.join(k for k,v in chk[n]['results'].items() if v.get('flags')) or '无'))
   issues.append({2:'用户认可A；离线装图未启用，帧9提示待复核',3:'A待用户审图，不自行判通过',7:'A待用户审图，不自行判通过',5:'用户认可A；右下杖头修补候选有连带改动，未覆盖认可图'}[n])
  elif name=='待核':issues.append('第21条待核身份，先按主角保护；未绘制/未改登记')
  else:issues.append('尚未按A版重制；基础四组定稿前不铺开')
  if u.get('notes'):issues.append('队列历史：'+u['notes'])
  row={'character':name,'mgo':n,'queueStatus':u.get('status','不在C2队列'),'category':u.get('category','未入C2'),'heroIdentity':u.get('heroIdentity'),'activeA':isA,'activeImages':paths,'activeFrameCount':len(active),'activeMapping':active,'queueChecks':u.get('checks'),'issues':issues,'notesBasis':'队列及用户反馈为历史记录，不作为本轮重新验收'};rows.append(row)
lines=['# 四主角51组及3组待核：当前状态盘点','- 2026-12-07；依据人物规则第21条，51组＋待核438/516/429；不将待核计入51。','- “在用图”指合并manifest且未disabled的HD登记，非运行时截图；缺登记可能回退原版。表中frame{00,01}是文件名简写，JSON保留每帧完整路径与映射。','- “是否A”只判断在用映射是否指向A目录；候选A/用户认可A与游戏启用分开。旧accepted-auto/review不等于用户确认。','- 第20条检查结果与每条提示处置另见hero-A-candidate-check-review-2026-12-07.md；基础四组定稿前，其他47组及待核项不生图、不改登记。']
for name in list(groups)+['待核']:
 lines+=['',f'## {name}','', '|mgo|队列状态／分类|在用图|在用是否A|问题／当前处理|','|---|---|---|---|---|']
 for r in rows:
  if r['character']!=name:continue
  issues='<br>'.join(r['issues']).replace('|','／').replace('\n',' ')
  lines.append(f"|{r['mgo']}|{r['queueStatus']}／{r['category']}|{compact(r['activeImages'])}|{'是' if r['activeA'] else '否'}|{issues}|")
(E/'hero-51-status-2026-12-07.md').write_text('\n'.join(lines)+'\n',encoding='utf-8');(E/'hero-51-status-2026-12-07.json').write_text(json.dumps({'counts':{k:len(v) for k,v in groups.items()},'confirmedListCount':51,'pendingIdentity':[438,516,429],'rows':rows},ensure_ascii=False,indent=2),encoding='utf-8')
print({k:len(v) for k,v in groups.items()},'total rows',len(rows),'active A',sum(x['activeA'] for x in rows))
