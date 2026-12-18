from pathlib import Path
import json,hashlib,sys
from PIL import Image,ImageDraw,ImageFont
R=Path.cwd();D=R/'resources/pal98-hd/actors/hero-samples-2026-12-07';E=R/'plan/inventory/主角';sys.path.insert(0,str(R/'pal-25d/tools'));import check_sprites as c
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18);small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',13)
o=c.load_orig();meta=json.loads((E/'hero-samples-2026-12-07-source.json').read_text(encoding='utf-8'));audit={'manifestsUnchanged':all(hashlib.sha256((R/p).read_bytes()).hexdigest()==h for p,h in meta['manifestSHA256'].items()),'gitCommit':'not performed','samplesEnabled':False,'attemptsPerHero':2,'sourceReviewConflict':'当前用户明确A/B指令优先于文件末尾保持Q版记录'};assert audit['manifestsUnchanged']
canvas=Image.new('RGB',(2170,1900),'#dedbd5');draw=ImageDraw.Draw(canvas);draw.text((10,8),'四主角比例样稿｜每行 原版 → A → B；每区四向站姿0/3/6/9；全部12帧见单独样稿',font=font,fill='black');draw.text((10,36),'上：逻辑像素大小参考；下：放大3倍。两稿到限仍有偏差，均待人工；未启用。',font=font,fill='black')
check=['# 四主角样稿逐帧核对','- 2026-12-07；样稿待用户选比例。四组均两稿到限，待人工；未启用、未提交git。','- 每主角一稿包含A/B；两版从同一模型原图左右拆分，仅裁切，不修人物、不抠背景。原始AB-v1/v2均保留。','- A目标李/月4头身、灵/阿3.5；B目标2.5。实际生成比例及A/B动作并非严格相同，不能当作生产帧。','- 模型两稿仍残留背景，未伪称透明切帧。脚底未达到原版逐帧像素级对齐，统一判否；对比表为正常显示大小参考而非引擎截图。','- “否”含无法从遮挡可靠确认；不是验收。手指细节不作阻塞；持物手/位置无法确认则不判是。','- mgo5队列无姓名、category=hero，按用户与原图确认为阿奴；其他组号一致。','- 审图意见文件后来追加不画A的记录，本次仍按当前用户明确要求输出A/B；不改该文件。','|人物|版|帧|手|武器/杖|头发方向|脚/迈步|脚底基线|差异|','|---|---|---|---|---|---|---|---|---|']
for row,(n,name) in enumerate([(2,'李逍遥'),(3,'赵灵儿'),(7,'林月如'),(5,'阿奴')]):
 raw=Image.open(D/f'{name}-mgo{n}-AB-v2.png').convert('RGBA');w,h=raw.size
 for half,suffix in [(0,'A原版比例'),(1,'B-Q版')]:raw.crop((half*w//2,0,(half+1)*w//2,h)).save(D/f'{name}-mgo{n}-{suffix}.png')
 y=90+row*450;draw.text((10,y),f'{name} mgo{n}｜两稿到限：待人工',font=font,fill='black')
 atlas,fs=o[n];orig=c.image(c.CAT/atlas)
 for typ in range(3):
  ox=10+typ*720;draw.text((ox,y+26),['原版','A 原版比例目标','B Q版目标'][typ],font=font,fill='black')
  for i,f in enumerate(fs):
   if i%3:continue
   x0=ox+(i//3)*168
   if typ==0:
    x,z,ww,hh=f['rect'];cr=orig.crop((x,z,x+ww,z+hh));thumb=cr
   else:
    col=i%3+(typ-1)*3;rr=i//3;cw=w/6;ch=h/4;cr=raw.crop((round(col*cw),round(rr*ch),round((col+1)*cw),round((rr+1)*ch)))
    # Preserve the model pixels; only make a presentation thumbnail, not a game frame.
    box=cr.getchannel('A').point(lambda v:255 if v>220 else 0).getbbox(); cr=cr.crop(box) if box else cr; hh={2:48,3:44,7:46,5:44}[n]; thumb=cr.resize((round(cr.width*hh/cr.height),hh),Image.Resampling.LANCZOS)
   base=Image.new('RGBA',(56,60),(100,100,100,255));base.alpha_composite(thumb,((56-thumb.width)//2,58-thumb.height));canvas.paste(base.convert('RGB'),(x0,y+58));draw.text((x0,y+120),str(i),font=small,fill='black')
   big=base.resize((56*3,60*3),Image.Resampling.NEAREST if typ==0 else Image.Resampling.LANCZOS);canvas.paste(big.convert('RGB'),(x0,y+150))
 for version in ['A','B']:
  for i in range(12):
   stand=i%3==0;hand='是' if n!=5 else '否';prop='是' if n in [2,3] else '否';hair='否' if n in [2,7] else '是';step='是' if stand else '否'
   reason={2:'背向马尾被遮/缩短；两步有同腿前伸，背景残留',3:'蓝带已收窄；两步轮廓/身体起伏仍未逐像素对应，背景残留',7:'背剑大方向相符但位置长度非同帧；低束发量/脸型未准确还原金样，背景残留',5:'持杖手遮挡待核；杈头与杆长/倾角仍需精确，脚步未全对应，背景残留'}[n]
   check.append(f'|{name}|{version}|{i}|{hand}|{prop}|{hair}|{step}|否|{reason}|')
canvas.save(E/'hero-samples-2026-12-07.jpg',quality=94)
(E/'hero-samples-2026-12-07-check.md').write_text('\n'.join(check)+'\n',encoding='utf-8');(E/'hero-samples-2026-12-07-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
lock=R/'plan/locks/manifest.lock'
with lock.open('x') as f:f.write('hero samples STATUS only')
try:
 p=R/'plan/STATUS.md';lines=p.read_text(encoding='utf-8').splitlines();new='| C2 精灵队列 | 四主角mgo2/3/7/5 A/B独立行走样稿：样稿待用户选比例；每人两稿到限仍有道具/发型/步态与背景偏差，待人工；未替换在用图、未改manifest、未提交git | 2026-12-07 | Codex主角窗口 |';p.write_text('\n'.join(new if x.startswith('| C2 精灵队列 |') else x for x in lines)+'\n',encoding='utf-8')
finally:lock.unlink()
print(audit)
