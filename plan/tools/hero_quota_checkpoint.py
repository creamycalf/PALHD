"""Archive the actual image-generation failure; do not mark ungenerated work complete."""
from pathlib import Path
import json,hashlib,sys
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/主角';H=R/'resources/pal98-hd'
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sys.path.insert(0,str(R/'pal-25d/tools'));import check_sprites as c
active=c.load_assets();image=H/'actors/hero-2026-12-05/mgo-0242-v1-draft1.png'
wr(E/'mgo242-v1-generation.json',{'image':image.relative_to(R).as_posix(),'sha256':sha(image),'prompt':'plan/inventory/主角/mgo242-v1.prompt.txt','tool':'builtin image_gen','integrated':False,'generatedDrafts':1,'toolCalls':2,'retryResult':'usage_limit_reached; no second image generated','technicalValidation':'首稿带棕色模糊背景，未接入；技术脚本报告针对旧映射，不代表候选通过','retainedMapping':{k:v for k,v in active.items() if k.startswith('mgo:242:')}})
gp=E/'mgo242-v1-generation.json';data=rd(gp);data['alphaExtrema']=list(Image.open(image).convert('RGBA').getchannel('A').getextrema());wr(gp,data)
raw=Image.open(image).convert('RGB');raw.thumbnail((1500,1500));out=Image.new('RGB',(raw.width,raw.height+45),(55,60,64));out.paste(raw,(0,45));ImageDraw.Draw(out).text((10,8),'首稿未接入：背景不合格；第二次调用额度耗尽，无第二稿',font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20),fill=(255,160,150));out.save(E/'mgo242-v1-review.jpg')
p=E/'mgo5-v1.prompt.txt';text=p.read_text(encoding='utf-8');text=text.split('\n',1)[1] if text.startswith('PREPARED ONLY:') else text;p.write_text(text,encoding='utf-8')
refs=['plan/inventory/主角/mgo5-original6x.png','resources/pal98-hd/characters/bible/阿奴-v3.png']
prepared={'status':'prepared-only','generated':False,'reason':'image generation quota exhausted before this group; tool not called','prompt':p.relative_to(R).as_posix(),'promptSHA256':sha(p),'sourceReferences':refs,'referenceSHA256':{x:sha(R/x) for x in refs},'frames':12,'category':'hero','style':'chibi','propNote':'棕色长杆仅按原图形状绘制，正式名称未断言'};wr(E/'mgo5-v1-prepared.json',prepared)
lock=R/'plan/locks/manifest.lock'
with lock.open('x',encoding='utf-8') as f:f.write('仙剑98重制-主角')
try:
 qp=R/'plan/queue/C2-sprites.json';before=qp.read_bytes();q=rd(qp);u=next(x for x in q if x['id']=='C2-mgo242');assert u['category']=='hero'
 u.update(status='rework',generationAttempts=2,generatedDrafts=1,lastGenerationError='usage_limit_reached',notes='主角P11：首稿背景不合格未接入；第二次调用额度耗尽，无第二稿。恢复后仅补第二稿，旧图与旧映射保留。')
 u['checks'].update(registration='候选存档，未接入',technicalValidation='旧映射5帧，第0帧存在原有foot提示；新候选背景不合格，不算通过',visualReview='首稿棕色模糊背景未去净；第二次调用无图',userConfirmation='pending')
 u.setdefault('outputs',[]).extend(x for x in [image.relative_to(R).as_posix(),'plan/inventory/主角/mgo242-v1-generation.json','plan/inventory/主角/mgo242-v1-review.jpg'] if x not in u.get('outputs',[]))
 u=next(x for x in q if x['id']=='C2-mgo5');assert u['category']=='hero';u['preparation']=prepared;u['notes']='主角P11：阿奴v3与原版参考、提示词已备；额度耗尽，未调用生图，未生成未接入，保持todo。'
 assert qp.read_bytes()==before;wr(qp,q);assert rd(qp)==q
 sp=R/'plan/STATUS.md';lines=sp.read_text(encoding='utf-8').splitlines();row=f'| C2 精灵队列 | {len(q)}组；主角P11：8组72帧已登记接入、未验收；月如mgo7两稿未接入；mgo242首稿背景不合格、第二调用额度耗尽；阿奴mgo5仅准备未生成，193挂起；245第10帧facing提示待实走 | 2026-12-06 | Codex主角窗口 |';sp.write_text('\n'.join(row if x.startswith('| C2 精灵队列 |') else x for x in lines)+'\n',encoding='utf-8')
finally:lock.unlink()
card=R/'plan/handoffs/仙剑98重制-主角-P11.md';text=card.read_text(encoding='utf-8').replace('状态needs-human','状态rework（额度阻塞）').replace('见“仙剑98重制-主角-P11”对应提交','见“仙剑98重制-主角：中断补交”对应提交')
for line in ['- 生图只有一份首稿，未产生第二稿；额度恢复后仅补第二稿。mgo5仅提示词与参考准备，仍为todo。','- 本卡技术检查针对旧映射（原有第0帧foot提示），不能当作候选通过；新稿未接入。','- 只产生一份成图，因此保持待返修；额度恢复后补第二稿，不记作两稿均失败。']:
 if line not in text:text+=line+'\n'
card.write_text(text,encoding='utf-8')
print('Quota interruption archived; mgo242 not integrated; mgo5 remains todo')
