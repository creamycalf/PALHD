"""Read original frames at 6x, current render at normal 4x, and original script dialogue."""
from pathlib import Path
import json,struct,sys,importlib.util
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/人物/expressions';E.mkdir(exist_ok=True)
n=int(sys.argv[1]);p=R/'pal-25d/tools/check_sprites.py';s=importlib.util.spec_from_file_location('checks',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
assets=m.load_assets();cat=json.loads((R/'resources/pal98-catalog/mgo/manifest.json').read_text(encoding='utf-8'));a=next(a for a in cat['assets'] if a['chunk']==n);frames=a['frames']
if n==365:frames=frames[12:14]
atlas=Image.open(R/'resources/pal98-catalog'/a['atlas']).convert('RGBA');font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
cw=max(f['sourceSize'][0]*10+30 for f in frames);ch=max(f['sourceSize'][1]*6+40 for f in frames);rows=max(1,min(3,1560//ch));per=rows*2;receipts=[]
for start in range(0,len(frames),per):
 part=frames[start:start+per];out=Image.new('RGB',(cw*2,ch*((len(part)+1)//2)),(65,68,70));d=ImageDraw.Draw(out)
 for j,f in enumerate(part):
  x,y,w,h=f['rect'];old=atlas.crop((x,y,x+w,y+h)).resize((w*6,h*6),Image.Resampling.NEAREST);key=f['id'];new=m.hd_frame(assets[key]);xx=j%2*cw;yy=j//2*ch;d.text((xx+4,yy+4),f'{key} 原版6倍 | 当前正常4倍',font=font,fill='white');out.paste(old,(xx,yy+30),old);out.paste(new,(xx+w*6+10,yy+30),new)
  orig=E/f'mgo{n}-frame{f["frame"]:02d}-original-6x.png';old.save(orig);receipts.append({'frame':f['frame'],'original6x':orig.relative_to(R).as_posix(),'activeRender':assets[key]})
 out.save(E/f'mgo{n}-before-p{start//per+1}.png')
(E/f'mgo{n}-frame-inputs.json').write_text(json.dumps(receipts,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
b=(R/'resources/pal98-runtime/sss.mkf').read_bytes()
def chunk(i):x,y=struct.unpack_from('<II',b,i*4);return b[x:y]
sc,ev,code,offsets=chunk(1),chunk(0),chunk(4),chunk(3);ops=list(struct.iter_unpack('<4H',code));msg=(R/'resources/pal98-runtime/m.msg').read_bytes();refs=[]
def text(i):
 if i*4+8>len(offsets):return ''
 x,y=struct.unpack_from('<II',offsets,i*4);return msg[x:y].decode('gb18030',errors='replace').strip()
def nearby(entry,basis):
 rows=[]
 for i in range(max(0,entry-8),min(len(ops),entry+75)):
  op,x,y,z=ops[i]
  if op in [0xffff,0x65,0x10,0x11,0x12,0x13,0x3c,0x3d]:rows.append({'script':i,'words':[op,x,y,z],'dialogue':text(x) if op==0xffff else None})
 return {'basis':basis,'entry':entry,'instructions':rows}
for e in range(len(ev)//32):
 row=struct.unpack_from('<16H',ev,e*32)
 if row[8]==n:
  for entry in row[4:6]:
   if entry:refs.append(nearby(entry,f'event {e+1}, sprite {n}'))
for i,(op,x,y,z) in enumerate(ops):
 if op==0x65 and y==n:refs.append(nearby(i,f'player role {x} changes to {n}'))
(E/f'mgo{n}-dialogue-evidence.json').write_text(json.dumps(refs,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('prepared',n,len(frames),'frames; dialogue contexts',len(refs))
