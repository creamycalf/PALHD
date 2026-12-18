from pathlib import Path
from PIL import Image,ImageDraw
import json,hashlib,sys
R=Path.cwd();D=R/'resources/pal98-hd/actors/hero-samples-2026-12-07';E=R/'plan/inventory/主角';O=D/'A-walk-offline';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
# Preserve the source images; extract only the already selected A half for user review.
for name,n in [('赵灵儿',3),('林月如',7)]:
 src=D/f'{name}-mgo{n}-AB-v2.png';im=Image.open(src);out=E/f'{name}-mgo{n}-A-待用户审图.png';im.crop((0,0,im.width//2,im.height)).save(out)
# Only Li's approved A is packaged now. Anu's three repaired frames remain a review candidate.
src=D/'李逍遥-mgo2-A原版比例.png';im=Image.open(src).convert('RGBA');frames=[];atlas=Image.new('RGBA',(768,1024))
for i in range(12):
 x=(i%3)*256;y=(i//3)*256;cell=im.crop((x,y,x+256,y+256));fp=O/f'lixiaoyao-mgo2-A-frame{i:02d}.png';cell.save(fp);atlas.paste(cell,(x,y));frames.append({'frame':i,'file':str(fp.relative_to(R)),'sourceRect':[x,y,256,256],'sha256':sha(fp)})
out=O/'李逍遥-mgo2-A-walk-3x4.png';atlas.save(out)
record={'character':'李逍遥','mgo':2,'status':'用户认可A；离线行走图已组装，未启用','enabled':False,'engineMappingWritten':False,'source':str(src.relative_to(R)),'sourceSHA256':sha(src),'atlas':str(out.relative_to(R)),'atlasSHA256':sha(out),'frameOrder':'0,1,2 / 3,4,5 / 6,7,8 / 9,10,11','engineWalkOrder':'1,0,2,0 per direction','frames':frames,'note':'原样切帧保留alpha；未改姿态/原图，不将每格源图尺寸当作逻辑尺寸；运行登记尚未写入'}
(O/'lixiaoyao-mgo2-A-offline.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
# Persist the generated local-repair candidate, without replacing approved Anu art.
p=D/'阿奴-mgo5-A-右下杖头修补-v1.png';prompt='只补右下帧9、10、11握手上方胸前的小叉形木杖头；不改其他部位。实际调用要求保留人物、姿势、服装、杆身、背景与布局；模型输出为局部候选，不能自动通过。'
(D/'阿奴-mgo5-A-右下杖头修补-v1.prompt.txt').write_text(prompt,encoding='utf-8');(D/'阿奴-mgo5-A-右下杖头修补-v1.json').write_text(json.dumps({'tool':'builtin image_gen','source':'plan/inventory/主角/anu-A-downright-before.png','sourceSHA256':sha(E/'anu-A-downright-before.png'),'output':str(p.relative_to(R)),'sha256':sha(p),'changedFrames':[9,10,11],'enabled':False,'status':'修补候选待用户看；模型输出发生分辨率与人物像素变化，未替换A图','unchangedOriginalOtherNine':True},ensure_ascii=False,indent=2),encoding='utf-8')
print('Li offline packed; Ling/Yueru exact A crops awaiting user; Anu repair candidate saved separately')
