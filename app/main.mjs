import {scenes,initialState,validState,move,interact,required,inspectMKF} from './core.mjs';
const $=id=>document.getElementById(id),canvas=$('game'),ctx=canvas.getContext('2d');
let state=initialState(),style='painted',grid=false,texture=null,visited=false,dialogue=false;
const heroFrames={};let walkUntil=0;
for(const id of [252,253,254,255]){heroFrames[id]=[];for(let i=0;i<8;i++){const img=new Image();img.src=`/resources/newpal-preview/hero-${id}-${i}.png`;img.onload=()=>draw();heroFrames[id].push(img);}}
const W=28,H=14,ox=458,oy=112;
const project=(x,y)=>[ox+(x-y)*W,oy+(x+y)*H];
function polygon(points,fill,stroke){ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.closePath();if(fill){ctx.fillStyle=fill;ctx.fill();}if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=.8;ctx.stroke();}}
function diamond(x,y,fill,stroke){polygon([[x,y-H],[x+W,y],[x,y+H],[x-W,y]],fill,stroke);}
function block(x,y,height,top,left,right,w=W,h=H){
  polygon([[x-w,y],[x,y+h],[x,y+h-height],[x-w,y-height]],left);
  polygon([[x,y+h],[x+w,y],[x+w,y-height],[x,y+h-height]],right);
  polygon([[x-w,y-height],[x,y-h-height],[x+w,y-height],[x,y+h-height]],top,'#162c2a55');
}
function circle(x,y,r,color){ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();}
function actor(x,y,npc=false){
  const direction=state.facing[0]===1?253:state.facing[0]===-1?255:state.facing[1]===1?254:252;
  const hero=heroFrames[direction][performance.now()<walkUntil?Math.floor(performance.now()/85)%8:0];
  if(!npc&&style==='painted'&&hero.complete&&hero.naturalWidth){ctx.drawImage(hero,x-hero.width*.3,y-hero.height*.6+4,hero.width*.6,hero.height*.6);return;}
  ctx.fillStyle='#08191566';ctx.beginPath();ctx.ellipse(x,y+3,13,6,0,0,Math.PI*2);ctx.fill();
  polygon([[x-8,y-22],[x+8,y-22],[x+12,y],[x-11,y]],npc?'#9b7653':'#b7d8c9');
  polygon([[x+3,y-21],[x+8,y-21],[x+12,y],[x+3,y-1]],npc?'#645b3f':'#5e9b96');
  ctx.fillStyle='#24363b';ctx.fillRect(x-6,y,4,5);ctx.fillRect(x+3,y,4,5);
  circle(x,y-30,7,'#dbc19b');circle(x,y-34,7,'#243137');circle(x,y-42,3,'#243137');
  polygon([[x-7,y-29],[x-4,y-25],[x-4,y-17],[x-10,y-23]],'#243137');
  if(!npc){polygon([[x+7,y-24],[x+16,y-47],[x+18,y-46],[x+10,y-22]],'#d9d9bb');ctx.fillStyle='#b08e48';ctx.fillRect(x-9,y-10,19,3);}
}
function draw(){
  const map=scenes[state.scene],isInn=state.scene==='inn',logic=style==='logic';
  ctx.clearRect(0,0,1000,650);
  const bg=ctx.createRadialGradient(500,310,20,500,310,520);bg.addColorStop(0,isInn?'#34423a':'#314b43');bg.addColorStop(1,'#112226');ctx.fillStyle=bg;ctx.fillRect(0,0,1000,650);
  // Decorative ground silhouette; all gameplay geometry comes from core.mjs.
  ctx.save();ctx.globalAlpha=.35;polygon([[450,84],[856,285],[568,450],[153,245]],'#06191b');ctx.restore();
  for(let y=0;y<map.rows.length;y++)for(let x=0;x<map.rows[y].length;x++){
    const [px,py]=project(x,y),t=map.rows[y][x],pass='.D'.includes(t);
    diamond(px,py,logic?(pass?'#486b62':'#253c3f'):(isInn?((x+y)%2?'#8c7959':'#948163'):((x+y)%2?'#708276':'#778a7d')),'#324c4755');
    if(texture&&!logic){ctx.save();ctx.beginPath();ctx.moveTo(px,py-H);ctx.lineTo(px+W,py);ctx.lineTo(px,py+H);ctx.lineTo(px-W,py);ctx.closePath();ctx.clip();ctx.drawImage(texture,px-W,py-H,W*2,H*2);ctx.restore();}
    if(t==='D'){diamond(px,py,logic?'#d0b273':'#ae9f73','#e4d19b');}
    if(t==='#'&&!logic){
      if(isInn){const rear=x===0||y===0;block(px,py,rear?65:12,'#ae9b75','#57675b','#6a7561');if(rear&&(x+y)%3===0){block(px,py,84,'#6a5b43','#514735','#594e39',5,3);}}
      else{block(px,py,18,'#899789','#556c63','#647d70');if(x>0&&y>0&&x<12&&y<8){block(px,py,34,'#517769','#314f47','#3e6254',23,12);circle(px,py-36,15,'#577c66');circle(px-10,py-29,12,'#466d59');}}
    }
    if(t==='T'&&!logic){block(px,py,22,'#a28353','#5b4b36','#70573a',25,12);if(x%3===0)circle(px,py-24,3,'#c4cbb5');}
    if(t==='C'){block(px,py,state.flags.chest?10:22,state.flags.chest?'#3c372c':'#b18b4f','#665236','#80663d',18,10);ctx.fillStyle='#e1c47f';ctx.fillRect(px-2,py-12,4,6);}
    if(t==='N')actor(px,py,true);
    if(x===state.x&&y===state.y)actor(px,py);
    if(grid||logic){diamond(px,py,null,pass?'#c7d6b64d':'#ef9f8770');if(!pass&&t!=='N'&&t!=='C'){ctx.fillStyle='#f2b6a488';ctx.font='10px sans-serif';ctx.fillText('×',px-3,py+3);}}
  }
  // Two lamps and their warm halos are illustrative, not extracted game art.
  if(isInn&&!logic)for(const xy of [[1,1],[10,1]]){const [x,y]=project(...xy);const light=ctx.createRadialGradient(x,y-60,2,x,y-60,45);light.addColorStop(0,'#efc66b40');light.addColorStop(1,'#efc66b00');ctx.fillStyle=light;ctx.fillRect(x-45,y-105,90,90);ctx.fillStyle='#d9b46e';ctx.fillRect(x-5,y-74,10,16);}
  ctx.fillStyle='#9eb1a4';ctx.font='12px Microsoft YaHei';ctx.textAlign='center';ctx.fillText(isInn?'与掌柜交谈，或从下方门口进入庭院':'沿小路找到木箱 · 上方门口返回客栈',500,540);ctx.textAlign='left';
  $('scene-name').textContent=map.name;
  $('check-talk').classList.toggle('done',state.flags.talked);$('check-garden').classList.toggle('done',visited||state.scene==='garden'||state.flags.chest);$('check-chest').classList.toggle('done',state.flags.chest);
}
function setStatus(s){$('status').textContent=s;}
function walk(dx,dy){if(dialogue)return;const before=state.scene;if(move(state,dx,dy))walkUntil=performance.now()+220;if(state.scene==='garden')visited=true;if(before!==state.scene)setStatus('已进入'+scenes[state.scene].name);draw();}
function talk(){if(dialogue){closeDialogue();return;}const result=interact(state);if(result){[$('speaker').textContent,$('speech').textContent]=result;$('dialogue').hidden=false;dialogue=true;draw();}else setStatus('面向掌柜或木箱，再按空格交互。');}
function closeDialogue(){dialogue=false;$('dialogue').hidden=true;canvas.focus();}
const keys={ArrowUp:[0,-1],w:[0,-1],ArrowDown:[0,1],s:[0,1],ArrowLeft:[-1,0],a:[-1,0],ArrowRight:[1,0],d:[1,0]};
canvas.addEventListener('keydown',e=>{const dir=keys[e.key]||keys[e.key.toLowerCase()];if(dir){e.preventDefault();walk(...dir);}else if([' ','e','Enter'].includes(e.key)){e.preventDefault();talk();}});
canvas.onclick=()=>canvas.focus();
document.querySelectorAll('[data-dir]').forEach(b=>b.onclick=()=>{walk(...b.dataset.dir.split(',').map(Number));canvas.focus();});
$('interact').onclick=talk;$('close-dialogue').onclick=closeDialogue;
$('grid').onclick=()=>{grid=!grid;$('grid').textContent=grid?'隐藏碰撞':'显示碰撞';draw();};
for(const mode of ['painted','logic'])$(mode).onclick=()=>{style=mode;for(const other of ['painted','logic'])$(other).classList.toggle('active',other===mode);setStatus('画面已切换，位置与事件保持不变。');draw();};
$('save').onclick=()=>{try{localStorage.setItem('pal-fusion-sample-v1',JSON.stringify(state));setStatus('样板进度已保存到本机浏览器。');}catch{setStatus('浏览器未允许保存进度。');}};
$('load').onclick=()=>{try{const saved=JSON.parse(localStorage.getItem('pal-fusion-sample-v1'));if(!validState(saved))throw Error();state=saved;visited=state.scene==='garden'||state.flags.chest;closeDialogue();draw();setStatus('已读取样板进度。');}catch{setStatus('没有有效的样板存档。');}};
$('reset').onclick=()=>{state=initialState();visited=false;closeDialogue();draw();setStatus('已重置当前样板；已保存的进度仍可读取。');};
let textureRequest=0;
$('texture').onchange=async e=>{const file=e.target.files[0];if(!file)return;const ticket=++textureRequest;try{if(file.size>16*1024*1024)throw Error('图片请小于 16 MB');const bitmap=await createImageBitmap(file);if(bitmap.width>8192||bitmap.height>8192){bitmap.close();throw Error('图片尺寸请不超过 8192 像素');}if(ticket!==textureRequest){bitmap.close();return;}texture?.close();texture=bitmap;$('texture-status').textContent='已应用：'+file.name+'。道路和碰撞未改变。';draw();}catch(err){$('texture-status').textContent='无法载入：'+err.message;}};
$('clear-texture').onclick=()=>{textureRequest++;texture?.close();texture=null;$('texture').value='';$('texture-status').textContent='已还原示意地面。';draw();};
$('resources').onchange=async e=>{
  const files=Array.from(e.target.files);if(!files.length)return;
  $('resource-report').textContent='正在检查文件结构…';
  // A selected parent folder can contain multiple editions. Never merge their resources.
  const groups=new Map();for(const f of files){const parts=f.webkitRelativePath.split('/');parts.pop();const dir=parts.join('/');if(!groups.has(dir))groups.set(dir,[]);groups.get(dir).push(f);}
  const candidates=[...groups].filter(([,list])=>list.some(f=>f.name.toLowerCase()==='sss.mkf'));
  if(candidates.length!==1){$('resource-report').textContent=candidates.length?'检测到多个游戏目录，请单独选择其中一个版本。':'未找到 sss.mkf。请选取老仙剑数据所在目录；新仙剑文件不能直接用于此检查。';return;}
  const [dir,list]=candidates[0],lookup=new Map();let duplicates=false;
  for(const f of list){const name=f.name.toLowerCase();if(lookup.has(name))duplicates=true;lookup.set(name,f);}
  if(duplicates){$('resource-report').textContent='存在仅大小写不同的重名文件，请整理后重新导入。';return;}
  const missing=required.filter(n=>!lookup.has(n)),lines=['目录：'+dir,'核心文件：'+(required.length-missing.length)+' / '+required.length];
  if(missing.length)lines.push('缺少：'+missing.join('、'));
  let errors=0;
  for(const name of required.filter(n=>n.endsWith('.mkf')&&lookup.has(n))){try{const file=lookup.get(name);if(file.size>256*1024*1024)throw Error('超过检查大小上限');const info=inspectMKF(await file.arrayBuffer());lines.push('✓ '+name+' · '+info.chunks+' 个数据块');}catch(err){errors++;lines.push('✕ '+name+' · '+err.message);}}
  lines.push('音效：'+(lookup.has('voc.mkf')||lookup.has('sounds.mkf')?'已找到候选文件':'未发现 voc.mkf / sounds.mkf'));
  lines.push(missing.length||errors?'检查未通过，请补齐或更换文件。':'核心容器检查通过。尚未验证解压、版本、字体、音频及原剧情运行。');
  lines.push('这些文件未上传或复制。官方引擎仍需在其页面单独选择资源 ZIP。');$('resource-report').textContent=lines.join('\n');
};
fetch('vendor/sdlpal-web/sdlpal.html',{method:'HEAD'}).then(r=>{if(!r.ok)throw Error();$('engine-link').hidden=false;$('engine-status').textContent='官方引擎已就位，需要原版资源 ZIP。';}).catch(()=>$('engine-status').textContent='官方引擎尚未下载完成，样板可独立运行。');
draw();
let wasWalking=false;setInterval(()=>{const walking=performance.now()<walkUntil;if(walking||wasWalking)draw();wasWalking=walking;},85);
