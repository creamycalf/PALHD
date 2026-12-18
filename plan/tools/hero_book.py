"""Build local evidence sheets, chapter tables and script references without changing game data."""
import argparse
from collections import defaultdict
from pathlib import Path
import hashlib
import json
import re
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'pal-25d/tools'))
import check_sprites as sprites

INV = ROOT/'plan/inventory/主角'
DUMP = ROOT/'pal-25d/qa/script-dump'
STORY = ROOT/'engine/bridge/story'
NAMES = ('李逍遥','赵灵儿','林月如','阿奴')
RULES = dict(zip(NAMES,[
    '白布带高束，未编织马尾垂后背。剑、酒壶和托盘以原帧为准。',
    '黑长发、小侧髻、窄蓝带。蛇身、女娲形态单独核对。',
    '立绘金样的脸和颈侧浅带长束发。林家堡换装与常服分开，剑鞘不能换肩。',
    'v3 蓝灰眼、金环耳饰、红白与绿珠链，法杖朝向逐帧核对。']))
PENDING = {168,170,498,499}
EXCLUDED = {169:'051ED 看戏观众',171:'03AEA 素兰',309:'03B0B 商店少女',
            555:'08484 汉人俘虏',576:'0831A 角色3巫后石像',232:'透明隐藏组',
            429:'场景110 多名死者，04278',430:'场景110 多名死者，04278',
            527:'灵月宫主，086F7–086FC、08754–08761。幼年灵儿另为553。'}
# 人物规则第23条及补丁①。疑似组单列，不能凭章节推定角色。
ADDED = {'李逍遥':[511,529,535,563,613,614,630,631,632],'赵灵儿':[210,235,238,246,330,334,336,337,338,339,364,500,512,534,553,568,629],
         '林月如':[438,455,457,515,516], '待核':sorted(PENDING)}
ALSO = {228:[1],242:[2],417:[0],511:[1],568:[0],614:[1,3],629:[3]}
HINTS = {208:'客栈端菜，核对托盘和酒的位置，末帧放入怀中。',
         228:'倒地、扶持和坐起等动作，重点核实趴地朝向与血迹。',
         240:'比武招亲，核对挥剑和跃身。',245:'林家堡紫白长裙换装，末帧前伸手势。',
         361:'核对闭眼、脸红、红心、跪姿及衣杆。',365:'行走后接低头闭眼、脸红。',
         400:'四向站立，背负红鞘剑。',235:'对象506，01A9C 灵儿不胜酒力。',
         529:'对象3425，076AE–076D1 替换逍遥对象3424，祈祷与消失。',338:'岸边衣物，按物件处理。',
         438:'月如换装。对象591、3334，0215F、06FF9 询问新衣。',
         516:'梦中月如。对象2867，06C63–06C84 梦醒呼名。',
         528:'妇人抱幼年灵儿。对象4352、4353。07F9A–07FBD 妇人带公主离开。',
         569:'妇人抱幼年灵儿乘鸟，按整帧处理。07FBD–07FC1 隐藏528和空鸟570，显示4350。',
         535:'幼年逍遥。对象4663，08819 头像85，08861 木剑换水灵珠。',
         613:'乔装逍遥地面开合。对象4397，084BF–084C7 切回角色0的563。',
         531:'青蓝色调变体。',532:'红色调变体。',533:'红色调变体。',
         246:'补丁①蛇身参考。',500:'蛇身候选，神情应虚弱。',568:'蛇身形态待逐帧核实。',
         3:'蓝白衣、窄蓝带，手臂与前脚交替。每个方向按站、迈步一、迈步二核对，长发随背向换侧。',
         193:'首帧仰倒，核对起身过程。',222:'蹲坐至起身，核对低头与抬头。',239:'卧床盖红被。',
         242:'逍遥与月如同帧，核对肩臂位置。',259:'远景持剑，不能用近景身高补齐。',
         273:'多人倒地与乱石。',363:'水纹与起落，脚下水纹属于原帧。',
         379:'俯卧，保留低姿态。',390:'身体水平前扑。',394:'俯身，核对手与地面距离。',
         417:'逍遥与月如同帧，核对托扶位置。',455:'紫衣坐姿。',457:'紫衣仰卧，头朝右。',
         511:'逍遥与蛇身人物同帧，脚点按整帧。',521:'灵儿跪在倒地人物旁。',
         539:'横卧，暗红痕迹按原帧。',550:'双臂抱婴。',552:'阿奴抱婴，饰物避开襁褓。',
         608:'阿奴坐姿。',
         210:'客栈麻袋露面。对象28，009C3–009D9 解袋后灵儿应答。空袋211另算。',
         238:'昏迷与服药。对象905，028D6 起。',
         364:'红被起身。对象348、2852、2858 共用，0128D、06094、06F29。',
         498:'蛇身蓝衣。无直接事件证据，暂不认定为灵儿。',
         499:'蛇身变体。无直接事件证据，暂不认定为灵儿。',
         512:'锁妖塔蛇身。对象2478，05E91、05E93、06017。',
         515:'月如卧床。对象2865、2870，06D6F–06D71 明示林月如。06D72 为另一入口。',
         534:'七星磐龙柱红色蛇身。060C4 指令0065 为角色1换图。',
         553:'幼年灵儿。对象4676、4729，08712、087AB。按幼年比例单列。',
         563:'逍遥乔装黑苗士兵。07FEC、084C7 指令0065 为角色0换图。',
         614:'地面开合与三人同框。对象4810，08A77–08A7E。首帧只有地面。',
         629:'阿奴施法急救赵灵儿。对象4750，08A85。人物规则第23条。'}

SPECIAL = {
    208:['右下递盘','右下收手','右下提酒','收酒入怀'],
    228:['右下受伤','右下屈膝','灵儿扶住','靠肩扶持','俯卧头右下','俯卧合掌一','俯卧合掌二',
         '俯卧合掌三','胸前闪光','俯卧施法一','俯卧施法二','俯卧施法三','灵儿低头','灵儿前倾',
         '俯身伏下','伏身贴近','相对坐起','灵儿抬手','逍遥抬手','抬手对视'],
    361:['右下红心','右下张口','左上举衣杆','左上仰看','左下转身'],
}
PATCH = {
    '01':(6,'灵儿遇救，核蛇身、撞石、倒地。',[0,1]),
    '02':(3,'白河村取药，核人物手持物。',[0]),
    '03':(9,'小逍遥送玉佩，区分幼年和成年形态。',[0]),
    '04':(7,'圣姑认玉，核对绿玉佩。',[0,2]),
    '05':(10,'月如在圣姑居醒来，床上无剑，0801–0804。',[2]),
    '06':(10,'月如赶到，灵蝶引路。',[2]),
    '07':(10,'灵山合体战，扑挡、赠玉、升空与力竭。',[0,1,2,3]),
    '08':(10,'几年后仙灵岛重逢，逍遥行囊、忆如回指。',[0,1,2,3]),
    '12':(10,'神殿谢阿奴。',[3]),'13':(10,'阿奴托付。',[3])}


def read(p):
    return json.loads(p.read_bytes())


def sources():
    inventory=read(INV/'hero-51-status-2026-12-07.json')
    people={row['mgo']:row['character'] for row in inventory['rows']}
    for name,ns in ADDED.items():
        for n in ns:
            people[n]=name
    q={u['target']['mgo']:u for u in read(ROOT/'plan/queue/C2-sprites.json')}
    for n,u in q.items():
        if u.get('category')=='hero':
            people.setdefault(n,'待核')
    for n in EXCLUDED:
        people.pop(n,None)
    for n in (528,569):
        people[n]='赵灵儿'
    return people,q


def evidence(q):
    scenes, use, roots = {}, defaultdict(list), defaultdict(set)
    for m in read(ROOT/'plan/inventory/maps.json')['maps']:
        for scene in m['scenes']:
            scenes[scene+1]=m.get('chapter')
    for line in (DUMP/'scenes.txt').read_text(encoding='utf8').splitlines():
        if line.startswith('=='):
            scene=int(line.split()[2])
            for addr in re.findall(r'(?:进场|离场) ([\dA-F]+)',line):
                if int(addr,16):
                    roots[int(addr,16)].add(scene)
        elif line.startswith('  对象'):
            event,trig,auto,n=re.search(r'对象(\d+).*触发(\w+) 自动(\w+).*小人(\d+)',line).groups()
            addresses=[int(t,16) for t in (trig,auto) if int(t,16)]
            for addr in addresses:
                roots[addr].add(scene)
            for addr in addresses or [None]:
                use[int(n)].append((scene,scenes.get(scene),addr,'对象'+event))
    dialogue=defaultdict(list)
    for line in (DUMP/'story.txt').read_text(encoding='utf8').splitlines():
        if line.startswith('=='):
            scene=int(line.split()[2].split('（')[0])
        match=re.match(r'\s+([\dA-F]{5}) 「(.+)」',line)
        if match:
            dialogue[scene].append((int(match[1],16),match[2]))
    seen=set()
    for n,u in q.items():
        for rec in u['target'].get('dynamicScriptEvidence',[]):
            addr=rec.get('script')
            if addr is None:
                continue
            for scene in sorted(roots.get(rec.get('root'),())) or [None]:
                use[n].append((scene,rec.get('chapter') or scenes.get(scene),addr,'动态脚本'))
            seen.add((n,addr))
    assignments=read(INV/'hero-A-identity-script-evidence.json')['assignments']
    for n,rows in assignments.items():
        for row in rows:
            use[int(n)].append((None,None,row['script'],f"0065 角色{row['role']}"))
            seen.add((int(n),row['script']))
    # Some groups are missing from C2. Preserve explicit assignments even without a known scene.
    for line in (DUMP/'scripts.txt').read_text(encoding='utf8').splitlines():
        speech=re.match(r'^([0-9A-F]{5})  FFFF .*「(.+)」',line)
        if speech:
            dialogue[None].append((int(speech[1],16),speech[2]))
        m=re.match(r'^([0-9A-F]{5})  0065 .*\s([0-9A-F]{4}) ([0-9A-F]{4}) [0-9A-F]{4}$',line)
        if m:
            addr,role,n=(int(v,16) for v in m.groups())
            if (n,addr) not in seen:
                use[n].append((None,None,addr,f'0065 角色{role}'))
    return use,dialogue


def label(n,i):
    if n in (2,3,5,7,208,365,245,531,532,533) and i<12:
        return ('左下','左上','右上','右下')[i//3]+('端盘' if n==208 else '')+('站','步一','步二')[i%3]
    if n==400 and i<4:
        return ('左下','左上','右上','右下')[i]+'站'
    if n in SPECIAL:
        return SPECIAL[n][i-12 if n==208 else i]
    return '待核'


def sheet(n,atlas,frames,path,font):
    if not frames:
        raise ValueError(n)
    w=max(152,max(f['rect'][2] for f in frames)*6+8)
    h=max(f['rect'][3] for f in frames)*6+36
    out=Image.new('RGB',(w*len(frames),h),'#20262b')
    draw=ImageDraw.Draw(out)
    with Image.open(sprites.CAT/atlas) as im:
        for j,f in enumerate(frames):
            x,y,b,t=f['rect']
            sprite=im.crop((x,y,x+b,y+t)).convert('RGBA')
            if not j:
                first=sprite.copy()
            sprite=sprite.resize((6*b,6*t),Image.Resampling.NEAREST)
            out.paste(sprite,(j*w+(w-6*b)//2,h-6*t-4),sprite)
            i=f['frame']
            draw.text((j*w+5,4),f"{i} {label(n,i)}",font=font,fill='white')
    out.save(path)
    return first


def lines_for(use,dialogue):
    lines=[]
    for scene,chapter,addr,basis in dict.fromkeys(use):
        ref=f'@{addr:05X}' if addr else '无直接脚本'
        line=f'- 第 {chapter or "待核"} 章 · 场景 {scene or "待核"} · {basis} {ref}'
        if addr and scene:
            near=[(i,t) for i,t in dialogue.get(scene,[]) if abs(i-addr)<=48]
            if len(near)<3:
                near=[(i,t) for i,t in dialogue[None] if abs(i-addr)<=24]
                if near:
                    line+='（脚本邻近，分支待核）'
            near=sorted(sorted(near,key=lambda v:abs(v[0]-addr))[:5])
            if near:
                line+='　'+' '.join(f'{i:05X}「{t}」' for i,t in near)
        lines.append(line)
    return lines or ['- 未匹配可核实事件。']


def build(out,font_path):
    people,q=sources()
    use,dialogue=evidence(q)
    orig=sprites.load_orig()
    assets=sprites.load_assets()
    font=ImageFont.truetype(str(font_path),16)
    title=ImageFont.truetype(str(font_path),22)
    out.mkdir(parents=True,exist_ok=True)
    docs=defaultdict(list)
    timeline=defaultdict(lambda:defaultdict(list))
    overview=Image.new('RGB',(1536,2200),'#f4f1e9')
    draw=ImageDraw.Draw(overview)
    draw.text((22,10),'剧情原帧索引   /   每组首帧   ·   红色编号待核   ·   未验收',font=title,fill='#183944')
    rows=[]
    y=52
    for name in (*NAMES,'待核'):
        draw.text((22,y),name,font=title,fill='#183944')
        y+=36
        groups=sorted(n for n in people if people[n]==name)
        docs[name]=[f'# {name} · 原帧与事件索引','',RULES.get(name,'身份或用途未坐实，暂不制作。'),
                    '邻近对白只供定位。章节按地图首用归档，分支与特殊动作须复核。']
        for j,n in enumerate(groups):
            atlas,frames=orig[n]
            path=out/f'{name}-mgo{n}.png'
            first=sheet(n,atlas,frames,path,font)
            x=20+106*(j%14)
            top=y+128*(j//14)
            ratio=min(88/first.width,90/first.height)
            first=first.resize((max(1,int(first.width*ratio)),max(1,int(first.height*ratio))),Image.Resampling.NEAREST)
            overview.paste(first,(x+(98-first.width)//2,top+90-first.height),first)
            draw.text((x+26,top+94),str(n),font=font,fill='#a13827' if name=='待核' else '#233847')
            u=q.get(n,{})
            note=u.get('review20261207',{}).get('note','')
            live={f['frame']:assets.get(f['id'],{}) for f in frames}
            live={i:a['image'] for i,a in live.items() if a.get('image') and not a.get('disabled')}
            hint=HINTS.get(n,'按原帧核对朝向、道具、表情与动作。')
            docs[name].extend(['',f'## mgo {n} · {len(frames)} 帧','',f'![原版六倍]({path.name})',
                               '','　'.join(f"{f['frame']} {label(n,f['frame'])}" for f in frames),'',
                               hint, f"队列 {u.get('status','未入 C2')}。现有登记 {len(live)} 帧，A 版须逐帧核实。"])
            if note:
                docs[name].append(f'用户原话「{note}」')
            docs[name].extend(lines_for(use[n],dialogue))
            docs[name].append('现有映射  '+'、'.join(f'{i} \x60{p}\x60' for i,p in live.items()))
            for scene,chapter,addr,basis in use[n]:
                if chapter:
                    src=f'@{addr:05X}' if addr else basis
                    timeline[name][chapter].append(f'{n} {src}')
            rows.append(dict(character=name,also=[NAMES[i] for i in ALSO.get(n,[])],mgo=n,frameCount=len(frames),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                             pending=name=='待核',uses=use[n],note=note,active=live))
        y+=128*((len(groups)+13)//14)+10
    if y>overview.height:
        raise ValueError('overview exceeds canvas')
    overview.crop((0,0,1536,y)).save(out/'总览.png')
    docs['待核'].extend(['','## 排除依据',*[f'- {n} {why}' for n,why in EXCLUDED.items()]])
    for n,others in ALSO.items():
        for role in others:
            docs[NAMES[role]].extend(['',f'## 同框 mgo {n}',f'见 [{people[n]}原帧]({people[n]}-mgo{n}.png)。同组仅计一次。'])
    for f in sorted(STORY.glob('*.pss')):
        if f.name[:2] not in PATCH:
            continue
        chapter,note,roles=PATCH[f.name[:2]]
        script=f.read_text(encoding='utf8')
        for role in roles:
            name=NAMES[role]
            lines=[str(i) for i,line in enumerate(script.splitlines(),1) if name[1:] in line and not line.startswith('#')]
            ref=f.name+' 行 '+','.join(lines[:6]) if lines else f.name
            docs[name].extend(['',f'## 补丁 {f.stem}',note,ref])
            timeline[name][chapter].append(f'{note} {ref}')
    table=['# 外观时间线 · 事件证据草稿','','待核栏不能用作定稿依据。']
    for name,lines in docs.items():
        (out/f'{name}.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
        if name=='待核':
            continue
        table+=['',f'## {name}',RULES[name],'',
                '| 章 | 组号、脚本或对象 | 服装 | 发型与发饰 | 武器及随身物 | 伤势 |','|---|---|---|---|---|---|']
        for ch in range(1,11):
            refs=list(dict.fromkeys(timeline[name][ch]))
            values=['待核']*4
            for n,col,text in [(245,0,'紫白长裙'),(208,0,'白衣黑腰带、米色背巾'),(208,1,'高束黑发'),
                               (208,2,'托盘与酒壶'),(228,3,'受伤俯卧，头朝右下'),(400,2,'红鞘剑'),
                               (361,2,'挂蓝白衣的长杆'),(3,0,'蓝白衣、红鞋带'),(3,1,'黑长发、蓝带'),
                               (7,0,'紫白衣'),(7,1,'颈侧束发'),(5,0,'绿裙'),(5,1,'红白头饰')]:
                if any(t.startswith(str(n)+' ') for t in refs):
                    source=f'{text}（mgo{n}）'
                    values[col]=source if values[col]=='待核' else values[col]+'、'+source
            table.append('| '+' | '.join([str(ch),'、'.join(refs) or '待核',*values])+' |')
    (out/'外观时间线.md').write_text('\n'.join(table)+'\n',encoding='utf8')
    (out/'索引.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
    print(len(rows),'groups',sum(r['frameCount'] for r in rows),'frames',sum(r['pending'] for r in rows),'pending')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=INV/'全书')
    parser.add_argument('--font',type=Path,default=Path('C:/Windows/Fonts/msyh.ttc'))
    args=parser.parse_args()
    build(args.out,args.font)
