// 李逍遥战斗演出：只改画面层，原引擎的回合、命中、时长、音效与帧号不动。
// 设计：pal-25d/docs/DESIGN_李逍遥战斗接入_2026-12-04.md；编排取自 pal-25d/proto/battle.mjs 的“立体重演”。
// 同步：原引擎每画一帧招式都会发来 fire:<特效号> 第 k 帧，演出时刻 = 本招第几帧 × 每帧时长，总时长与原版一致。
import {ENHANCED} from './battle-fx-moves.mjs';
import {rgbaPixels} from './graphics.mjs';
import {MAGIC_T,THROWN,COOP,THROW_STYLE,MAGIC_STYLE,COOP_STYLE,GODS,PLAIN_MAGIC,PLAIN_THROW} from './battle-fx-acts.mjs';
import {aimsOf,styleHits,styleTimes,HIDE_ALL,HIDE_UNTIL,drawStyle,styleDim,drawGod,drawElem,drawScar,elemHit as styleElemHit} from './battle-fx-styles.mjs';
const mk=(w,h)=>{const c=document.createElement('canvas');c.width=Math.max(1,Math.round(w));c.height=Math.max(1,Math.round(h));return c;};
const blurred=(src,px)=>{const c=mk(src.width,src.height),g=c.getContext('2d');g.filter=`blur(${px}px)`;g.drawImage(src,0,0);return c;};
const ease=k=>k<0?0:k>1?1:k*k*(3-2*k);
const clamp01=k=>k<0?0:k>1?1:k;
const lerp=(a,b,k)=>a+(b-a)*k;
const rnd=(i,k=0)=>{const v=Math.sin(i*12.9898+k*78.233)*43758.5453;return v-Math.floor(v);};
const persp=(gy,h)=>Math.max(0.7,Math.min(1.9,1+(gy-130)/220+h/260));   // 越近（越靠下、越高）越大
const ENEMIES=[[70,140],[100,110],[160,100]];                          // 原版三只敌人的站位（全体招式的编排区域）
const W320=320,H200=200;
const PLUS=!/[?&]fxplus=0(&|$)/.test(globalThis.location?.search??'');   // 2026-12-16 原版加强第二版（打击感、敌人中招变色、元素粒子、四周压暗），fxplus=0 关
const GLOW=/[?&]fxglow=1(&|$)/.test(globalThis.location?.search??'');    // 第一版辉光：用户 2026-12-16 看了"不太好的感觉"，默认关，fxglow=1 才开
// 元素粒子：从原版特效块里冒出来（火星上飘、冰屑缓落、风沙横卷、尘土、毒泡、金色光点）
const EMIT={fire:{col:()=>[255,140+Math.random()*90|0,50],g:-0.45,vz:[20,50],sp:14,w:[1,1.7],life:0.85,glow:0.7},
  ice:{col:()=>Math.random()<0.35?[255,255,255]:[200,235,255],g:0.12,vz:[4,14],sp:10,w:[0.6,1.1],life:1.1,glow:0.25,mult:0.3}   /* 玄冰咒特效块多，粒子会堆成一片白（用户：完全看不清楚），只冒三成、小、少发光 */,
  wind:{col:()=>Math.random()<0.3?[150,175,110]:[220,240,228],g:0,vz:[6,16],sp:70,w:[0.9,1.4],life:0.5,flat:1},
  earth:{col:()=>Math.random()<0.4?[120,95,65]:[170,140,100],g:0.7,vz:[25,55],sp:30,w:[1.4,2.6],life:0.8,rock:0.25},
  poison:{col:()=>[120+Math.random()*60|0,230,100],g:-0.3,vz:[10,25],sp:8,w:[1.3,2.2],life:1,glow:0.5},
  holy:{col:()=>[255,220+Math.random()*30|0,140],g:-0.25,vz:[10,30],sp:12,w:[1,1.5],life:0.9,glow:0.8},
  talisman:{col:()=>[255,215,120],g:-0.25,vz:[10,30],sp:12,w:[1,1.5],life:0.9,glow:0.8}};
// 2026-12-16 场地破坏（用户："原版有很多场地破坏效果，这个也需要加上并且加强下"）：
// 原版 wKeepEffect=0xFFFF 的 11 个法术，最后一帧特效会直接印在战场背景上留到战斗结束（fight.c 2757）。
// 编排过的招（万剑诀、月如几招）原来把这一印也藏了，现在一律放行；再在印记上加：周围压暗、落地一震和碎屑、按元素的余韵（火余烬、土扬尘、剑和指劲寒光一闪）。
const MARK_TPL={20:'earth',47:'earth',45:'fire',21:'sword',8:'slash',10:'slash',11:'slash'};
// 烟雾团：火冒黑烟、冰冒寒雾、土扬尘、毒冒绿雾、风卷白气；p＝每块每帧冒的概率
const EMIT_PUFF={fire:{p:0.35,col:[45,32,26],a:0.32,r:7,vz:14,zmin:0.5},ice:{p:0.12,col:[205,232,255],a:0.16,r:9,vz:-3,zmin:0.05},
  earth:{p:0.45,col:[140,115,85],a:0.35,r:8,vz:6,zmin:0},poison:{p:0.4,col:[120,210,90],a:0.2,r:8,vz:8,zmin:0.1,add:1},wind:{p:0.1,col:[230,240,235],a:0.09,r:7,vz:4,zmin:0.2,add:1}};
// 敌人中招变色：冰＝发白发蓝像冻住，火＝红光闪烁，毒＝发绿；其余一下白闪
const TINT={ice:{col:[150,205,255],op:'source-over',a:0.8,ms:1400},fire:{col:[255,80,20],op:'lighter',a:0.95,ms:1100,flick:1},
  poison:{col:[100,220,70],op:'source-over',a:0.7,ms:1300},earth:{col:[255,235,200],op:'lighter',a:0.6,ms:400},
  wind:{col:[235,255,245],op:'lighter',a:0.65,ms:400},holy:{col:[255,235,170],op:'lighter',a:0.7,ms:450},talisman:{col:[255,225,150],op:'lighter',a:0.7,ms:450}};

// 原版数据（data.mkf 解析，见设计文档时间轴表）：每帧 = (速度+5)×10ms；总帧数 = n + (n−起效帧)×重复
const MOVES={
  5:{key:'yujian',n:26,fireDelay:10,times:0,speed:0,fx:{light:[150,205,255],r:95,spark:[200,230,255],shake:1.6,circle:[120,200,255]}},
  21:{key:'wanjian',n:33,fireDelay:16,times:0,speed:0,fx:{light:[170,215,255],r:110,spark:[210,235,255],shake:1.8,circle:[140,210,255]}},
  52:{key:'jianshen',n:8,fireDelay:0,times:2,speed:3,fx:{light:[255,232,180],r:130,spark:[255,240,200],shake:2.2,circle:[255,220,150]}},
  // 逍遥神剑（2026-12-06 新招，对象 347；用户二改：不要剑圣）：数据为打全体、fire 14、每帧 140ms×16 帧≈2.24s（mod_xiaoyao.py）。
  // 原版帧不画，由演出代替：先剑神式万剑齐飞（动画结束出第一段伤害），再三把巨剑刺入（引擎补丁停 9 帧后出第二段）。post=动画后演出还要多久
  14:{key:'xiaoyao',n:8,fireDelay:0,times:1,speed:9,post:1400,fx:{light:[255,225,150],r:140,spark:[255,240,200],shake:3.2,circle:[255,215,140]}},
};
for(const m of Object.values(MOVES)){m.ms=(m.speed+5)*10;m.l=m.n+(m.n-m.fireDelay)*m.times;m.dur=m.l*m.ms;}
// 加强层（2026-12-06）：其余主角攻击法术。原版高清特效帧照常显示，外面按元素模板叠立体效果，时钟与上面相同。
// 参数见 battle-fx-moves.mjs；设计 pal-25d/docs/DESIGN_主角攻击法术编排_2026-12-06.md
const ENH={};
for(const [k,e] of Object.entries(ENHANCED)){
  const times=Math.max(0,e.times),ms=(e.speed+5)*10,l=e.n+(e.n-e.fireDelay)*times,P=e.power,[r,g,b]=e.color;
  const spark=[Math.min(255,r+50),Math.min(255,g+50),Math.min(255,b+50)];
  ENH[k]={...e,key:'enh',times,ms,l,dur:l*ms,step:Math.max(2,Math.floor((e.n-e.fireDelay)/2)),
    fx:{light:e.color,r:60+60*P,spark,shake:0.6+1.6*P,circle:e.color}};
}
const M=chunk=>MOVES[chunk]??ENH[chunk];
// 召唤精灵 f 档 → 之后出的 fire 特效。剑神：剑圣 f:17，结束后 BattleDelay(1)=40ms 再出招；天剑：剑仙 f:11 第 13 帧停住时出 fire 14（实测）
const SUMMONS={17:{fire:52,n:5,ms:90,lead:40}};
// 2026-12-06：谁在行动（引擎只读查询 PAL_HD_BattleAct）：敌人行动不演出；投掷、合击、法术按对象号选编排
const readAct=()=>{const f=globalThis.Module?._PAL_HD_BattleAct;if(typeof f!=='function')return null;const v=f();if(v<0)return null;
  return {enemy:!!(v&(1<<30)),coop:!!(v&(1<<29)),role:(v>>24)&7,type:(v>>16)&15,id:v&0xFFFF};};
const ELEM_TPL={1:'wind',2:'thunder',3:'ice',4:'fire',5:'earth',6:'poison'};
const LIVE_OFF=new Set(['weapon','tianshi','coins','whip','qi','dragon','coop','jar','fu','gourd','laser','sweep','hellfire','gubomb','winegod','swordwave']);   // 这些风格的命中由编排给，不按原版帧
function actMove(act,chunk,god){
  let obj,st;
  if(act.coop||act.type===4){obj=COOP[act.role];st={...COOP_STYLE[act.role]};}
  else if(act.type===6){obj=THROWN[act.id];st=PLAIN_THROW.has(act.id)?{plain:1}:THROW_STYLE[act.id];}
  else if(act.type===3){obj=act.id;st=PLAIN_MAGIC.has(act.id)?{plain:1}:MAGIC_STYLE[act.id];}
  else return null;
  let T=MAGIC_T[obj];
  if(!T&&act.type===3&&ENHANCED[chunk]){const e=ENHANCED[chunk];T={fire:chunk,n:e.n,fireDelay:e.fireDelay,times:e.times,speed:e.speed,type:e.whole?1:0,elem:0,dmg:e.power*500};}   // 乾坤一掷等按钱算伤害的招：数据里威力是 0
  if(!T||T.fire!==chunk)return null;
  const base=ENHANCED[chunk],times=Math.max(0,T.times),ms=(T.speed+5)*10,l=T.n+(T.n-T.fireDelay)*times;
  const tpl=st?.tpl??(god?.tpl)??base?.tpl??ELEM_TPL[T.elem]??'holy',color=st?.color??god?.color??base?.color??[255,235,190];
  const P=god?1:Math.min(1,Math.max(0.15,T.dmg/500)),[r,g,b]=color;
  const style=st?.style==='elem'?undefined:st?.style;
  return {key:'enh',tpl,color,n:T.n,fireDelay:T.fireDelay,times,speed:T.speed,ms,l,dur:l*ms,power:P,origShake:T.shake||0,plain:!!st?.plain,whole:T.type>=1&&T.type<=3,style,st,god,object:obj,
    post:style==='weapon'||style==='tianshi'?400:style?250:0,step:Math.max(2,Math.floor((T.n-T.fireDelay)/2)),
    fx:{light:color,r:60+60*P,spark:[Math.min(255,r+50),Math.min(255,g+50),Math.min(255,b+50)],shake:0.6+1.6*P,circle:color}};
}   // 10：武神精灵 → fire 13（实测）   // 剑圣之后若出的是 fire 14，在 fireSeen 里转成逍遥神剑

// ---------- 2026-12-16 整场景特效（召唤神、逍遥神剑）：用户"那几个神、还有逍遥神剑 最好加入点战斗场景特效，显示比较厉害的技能" ----------
// 全屏天气和光线，不画地面贴图、法阵（用户 12-07 说过不如原版）。k 为淡入淡出。
function drawWeather(fx,out,w,now){
  const k=clamp01((now-w.at)/350)*clamp01((w.until-now)/600);   // 2026-12-16 第二版：用户"没看出来场景有什么变化"，各项约加倍if(k<=0.01)return;
  const fill=(css,op='source-over')=>{out.save();out.globalCompositeOperation=op;out.fillStyle=css;out.fillRect(-20,-20,360,240);out.restore();};
  const vgrad=(y0,y1,c0,c1,op='source-over')=>{const g=out.createLinearGradient(0,y0,0,y1);g.addColorStop(0,c0);g.addColorStop(1,c1);out.save();out.globalCompositeOperation=op;out.fillStyle=g;out.fillRect(-20,y0,360,y1-y0);out.restore();};
  const vig=(col,a)=>{const g=out.createRadialGradient(160,100,60,160,100,200);g.addColorStop(0,`rgba(${col},0)`);g.addColorStop(1,`rgba(${col},${a})`);out.save();out.fillStyle=g;out.fillRect(-20,-20,360,240);out.restore();};
  const R=Math.random,sp=(x,gy,o)=>{if(fx.particles.length<560)fx.spawn(x,gy,o);};
  switch(w.tpl){
    case 'wind':{fill(`rgba(150,190,170,${0.2*k})`);
      out.save();out.globalCompositeOperation='lighter';out.lineCap='round';
      for(let i=0;i<36;i++){const y=(i*37+13)%190+5,x=340-((now*0.6+i*97)%480),len=40+(i%4)*18;out.strokeStyle=`rgba(240,252,245,${(0.42+0.15*(i%3))*k})`;out.lineWidth=0.9+(i%3)*0.5;
        out.beginPath();out.moveTo(x,y);out.quadraticCurveTo(x+len*0.5,y-3,x+len,y);out.stroke();}
      out.restore();
      for(let j=0;j<2;j++)if(R()<k)sp(335,60+R()*140,{z:10+R()*80,vx:-(130+R()*90),vy:(R()-0.5)*20,vz:(R()-0.5)*30,g:0.05,col:R()<0.6?[120,160,70]:[200,190,110],w:1.8,life:1.3});
      break;}
    case 'ice':{fill(`rgba(120,175,250,${0.3*k})`);vig('215,235,255',0.65*k);
      for(let i=0;i<7;i++)if(R()<k)sp(R()*340-10,80+R()*120,{z:140+R()*40,vx:-10-R()*15,vy:0,vz:-(18+R()*14),g:0.01,col:[245,250,255],w:1+R()*1.2,glow:R()<0.4?1:0,life:2});
      break;}
    case 'fire':{fill(`rgba(255,90,25,${0.15*k})`);vgrad(110,200,'rgba(255,110,40,0)',`rgba(255,120,40,${0.32*k})`,'lighter');vig('120,20,0',0.4*k);   // 火神整屏太浓（2026-12-16 补测），调淡约三分之一
      for(let i=0;i<5;i++)if(R()<k)sp(R()*330,150+R()*45,{z:0,vx:(R()-0.5)*15,vy:0,vz:30+R()*50,g:-0.35,col:[255,140+R()*80|0,40],w:1.2+R(),glow:1,life:1.3});
      break;}
    case 'earth':{fill(`rgba(90,60,30,${0.28*k})`);vgrad(110,200,'rgba(150,120,85,0)',`rgba(150,120,85,${0.55*k})`);
      if(now-w.lastKick>420&&k>0.5){w.lastKick=now;fx.kick(3.6,340);}
      for(let j=0;j<2;j++)if(R()<k)sp(R()*320,100+R()*90,{z:150+R()*30,vx:(R()-0.5)*10,vy:0,vz:-40,g:1,col:R()<0.5?[120,95,65]:[160,130,95],w:1.8+R()*2,rock:1,life:1.6});
      break;}
    case 'holy':{fill(`rgba(255,220,140,${0.16*k})`,'lighter');
      out.save();out.globalCompositeOperation='lighter';
      for(let i=0;i<5;i++){const x=40+i*62+Math.sin(now/900+i)*12,g=out.createLinearGradient(0,-20,0,200);g.addColorStop(0,`rgba(255,235,170,${0.45*k})`);g.addColorStop(1,'rgba(255,235,170,0)');out.fillStyle=g;
        out.beginPath();out.moveTo(x-6,-20);out.lineTo(x+10,-20);out.lineTo(x+40,200);out.lineTo(x+8,200);out.closePath();out.fill();}
      out.restore();
      if(R()<k)sp(R()*320,90+R()*100,{z:R()*60,vx:(R()-0.5)*8,vz:12+R()*16,g:-0.15,col:[255,225,150],w:1.2,glow:1,life:1.4});
      break;}
    case 'thunder':{fill(`rgba(10,12,32,${0.5*k})`);
      if(now>w.nextFlash){w.flashAt=now;w.nextFlash=now+300+R()*500;fx.kick(1.8,160);}
      const f=now-w.flashAt;if(f<110)fill(`rgba(225,232,255,${0.7*(1-f/110)*k})`,'lighter');
      break;}
    case 'sky':{fill(`rgba(8,10,28,${0.5*k})`);vig('4,6,14',0.45*k);
      { out.save();out.globalCompositeOperation='lighter';for(let i=0;i<3;i++){const cx=((now*0.015+i*130)%460)-60,g=out.createRadialGradient(cx,10+i*9,0,cx,10+i*9,80);g.addColorStop(0,`rgba(200,215,255,${0.16*k})`);g.addColorStop(1,'rgba(200,215,255,0)');out.fillStyle=g;out.fillRect(cx-90,-20,180,90);}out.restore(); }   // 2026-12-16 加强：云团
      out.save();out.globalCompositeOperation='lighter';
      for(let i=0;i<4;i++){const x=70+i*70,g=out.createLinearGradient(0,-20,0,200);g.addColorStop(0,`rgba(255,240,200,${0.36*k})`);g.addColorStop(1,'rgba(255,240,200,0)');out.fillStyle=g;
        out.beginPath();out.moveTo(x,-20);out.lineTo(x+14,-20);out.lineTo(x+34,200);out.lineTo(x+6,200);out.closePath();out.fill();}
      out.lineCap='round';for(let i=0;i<14;i++){const ph=((now*0.5+i*83)%260)-30,x=20+(i*53)%300+ph*0.35;out.strokeStyle=`rgba(220,235,255,${0.35*k})`;out.lineWidth=0.8;out.beginPath();out.moveTo(x,ph);out.lineTo(x+7,ph+20);out.stroke();}
      out.restore();
      break;}
    case 'swordstorm':{   // 剑神：风暴剑气——天色压成青灰，斜风，满天剑光往左下落，时不时一下白闪
      fill(`rgba(12,18,32,${0.48*k})`);vig('6,8,16',0.5*k);
      if(now>w.nextFlash){w.flashAt=now;w.nextFlash=now+500+R()*500;}
      { const f=now-w.flashAt;if(f<80)fill(`rgba(220,235,255,${0.28*(1-f/80)*k})`,'lighter'); }
      out.save();out.globalCompositeOperation='lighter';out.lineCap='round';
      for(let i=0;i<30;i++){const ph=((now*0.9+i*71)%420)/420,x=360-ph*420+(i*47)%120,y=-20+ph*250+(i%5)*6;out.strokeStyle=`rgba(210,235,255,${(0.35+0.25*(i%3===0))*k})`;out.lineWidth=0.7+(i%3)*0.35;
        out.beginPath();out.moveTo(x,y);out.lineTo(x+14,y-9);out.stroke();}
      for(let i=0;i<18;i++){const y=(i*29+7)%190+5,x=340-((now*0.5+i*113)%480);out.strokeStyle=`rgba(190,215,240,${0.18*k})`;out.lineWidth=0.6;out.beginPath();out.moveTo(x,y);out.lineTo(x+40,y-12);out.stroke();}
      out.restore();break;}
    case 'heaven':{   // 天剑（2026-12-17 用户：光影太多了乱）：只留天色压暗和顶上一层淡光，去掉光柱、云层、光点
      fill(`rgba(10,10,24,${0.38*k})`);
      { out.save();out.globalCompositeOperation='lighter';const g=out.createRadialGradient(170,-40,10,170,-40,200);g.addColorStop(0,`rgba(255,240,190,${0.16*k})`);g.addColorStop(1,'rgba(255,240,190,0)');out.fillStyle=g;out.fillRect(-20,-20,360,240);out.restore(); }
      break;}
    case 'gale':{   // 剑神、逍遥神剑（2026-12-17 第二版，用户："起风了按理说场景得有变化…看着光影多，你参考那几个神的做法"）
      // 照风神的做法：整屏一层阴沉的风暴色（不发光），细风线成阵刮过，阵风时更密；碎叶压暗；场景本身的晃动在 compose 里（swayScene）
      fill(`rgba(38,52,52,${0.38*k})`);vgrad(-20,90,`rgba(20,26,30,${0.35*k})`,'rgba(20,26,30,0)');
      const gust=0.55+0.45*Math.max(0,Math.sin(now/520));   // 一阵一阵
      // 第三版（用户："小的横线是啥意思"）：去掉细风线；改为成团尘土贴地卷过、成片树叶翻飞（画成叶片，不画成短线），场景摇摆加大
      if(now-w.lastKick>380&&gust>0.8){w.lastKick=now;fx.kick(1.1*k,200);}
      if(R()<0.22*k*gust)sp(340,95+R()*100,{puff:1,z:R()*14,vx:-(150+R()*110),vy:(R()-0.5)*10,vz:4+R()*10,g:0,col:R()<0.5?[118,104,82]:[96,92,80],a:0.30*gust,w:10+R()*12,life:1.6,life0:1.6});
      for(let j=0;j<3;j++)if(R()<0.75*k*gust)sp(334+R()*20,20+R()*175,{leaf:1,z:6+R()*80,vx:-(170+R()*170),vy:(R()-0.5)*30,vz:(R()-0.3)*50,g:0.05,col:R()<0.5?[74,96,48]:R()<0.5?[112,92,58]:[96,110,52],w:1.6+R()*1.4,rot:R()*6,vr:(R()-0.5)*20,life:1.4});
      w.sway=k*gust;   // 交给 swayScene
      break;}
    case 'wine':{fill(`rgba(255,185,90,${0.2*k})`);
      for(let j=0;j<3;j++)if(R()<k)sp(R()*320,120+R()*70,{z:0,vx:(R()-0.5)*6,vz:14+R()*14,g:-0.1,col:[255,215,140],w:1.4+R(),glow:1,life:1.5});
      break;}
    case 'poison':{fill(`rgba(80,160,60,${0.14*k})`);vgrad(120,200,'rgba(110,200,80,0)',`rgba(110,200,80,${0.28*k})`);break;}
  }
}

// ---------- 编排：状态只由时刻 t 决定（t=0 为本招第一帧 fire） ----------
// 御剑术（2026-12-17 第二次：用户"御剑术就看着再瞎绕，看不出来打敌人了，能否做出单个敌人包围着飞剑攻击那种效果"）
// 六把剑在目标四周现形、围成一圈、剑尖全部对准敌人（不转圈）；原版出伤害的 0.70/0.88/1.08 秒各有对面两把刺进去再拔出，1.265 秒六把齐刺，停一下后向外炸开消散。
const YJ={N:6,SZ:1.25,IN:[260,560],HIT:[700,880,1080],FIN:1265,OUT:[1520,1820]};
function yujianRing(t,c){
  const [ex,ey]=c.target,B=c.B??14,out={swords:[]};
  if(t<YJ.IN[0]-40||t>YJ.OUT[1])return out;
  const half=SWORD_LEN*YJ.SZ/2,R0=half+16,cx=ex,cyS=ey-B;   // 敌人身体中心（屏幕坐标）
  for(let i=0;i<YJ.N;i++){
    const a=-Math.PI/2+i*Math.PI*2/YJ.N+0.3,hi=i%2?B+15:B-3;   // 一高一低，有俯刺、有平刺
    const app=clamp01((t-YJ.IN[0]-i*45)/260);if(app<=0)continue;   // 依次现形，从外往里收拢
    let R=R0+26*(1-ease(app));
    // 刺：第 k 次命中由第 k 对（i 与 i+3）刺入
    const pair=i%3,ht=YJ.HIT[pair];let st=0;
    for(const T0 of [ht,YJ.FIN]){const d=t-T0+90;if(d>=0&&d<90)st=Math.max(st,ease(d/90));else if(d>=90&&d<(T0===YJ.FIN?330:250))st=Math.max(st,T0===YJ.FIN?1:1-ease((d-90)/160));}
    const Rin=half*0.55;R=R+(Rin-R)*st;
    let a2=1;if(t>YJ.OUT[0]){const q=ease((t-YJ.OUT[0])/(YJ.OUT[1]-YJ.OUT[0]));R+=q*40;a2=1-q;}
    const gx=cx+Math.cos(a)*R,gy=ey+Math.sin(a)*R*0.42,h=hi+(gy-ey)*0;
    const sy=gy-h,dx=cx-gx,dy=cyS-sy;
    out.swords.push({id:'r'+i,gx,gy,h,ang:Math.atan2(-dx,dy),spin:1,a:Math.min(app*1.6,1)*a2,size:YJ.SZ,light:0,trail:st>0.05&&st<0.98?6:0});
  }
  return out;
}
// 御剑术（2026-12-17 第三次，用户："御剑术类似于剑的龙卷风一样围攻敌人"）
// 十六把剑绕目标盘旋成上宽下窄的漏斗，自下而上升、越转越快越收越紧；原版出伤害的三个时刻各有一股剑从旋风里刺进敌人；
// 1.265 秒整股旋风收拢砸进敌人，停一下后向外炸散。另画几道淡气流弧线交代"旋"，不加发光（light:0）。
const YT={N:20,SZ:1.1,IN:260,HIT:[700,880,1080],FIN:1265,OUT:[1500,1800]};
function yujianTornado(t,c){
  const [ex,ey]=c.target,B=c.B??14,out={swords:[],arcs:[]};
  if(t<YT.IN-40||t>YT.OUT[1])return out;
  const half=SWORD_LEN*YT.SZ/2,Rb=half*0.45+6,Rt=half+34,H=B*2+50,cyS=ey-B;
  const s=Math.max(0,(t-YT.IN)/1000),spin=Math.PI*2*(0.9*s+1.1*s*s);   // 角度：越转越快
  const tight=t<YT.FIN?1-0.25*ease(clamp01((t-YT.IN)/900)):1;           // 越收越紧
  const fin=t>=YT.FIN-120?ease(clamp01((t-YT.FIN+120)/120)):0;          // 收拢砸入
  let out2=0,a2=1;if(t>YT.OUT[0]){out2=ease((t-YT.OUT[0])/(YT.OUT[1]-YT.OUT[0]));a2=1-out2;}
  for(let i=0;i<YT.N;i++){
    const app=clamp01((t-YT.IN-i*22)/220);if(app<=0)continue;
    const lv=(i/YT.N+s*0.6)%1;                                            // 自下而上盘旋（到顶回到底，首尾淡出）
    const a=i*2.399+spin;                                                 // 黄金角错开
    let R=(Rb+(Rt-Rb)*lv)*tight*(1+0.9*(1-ease(app))),h=4+lv*H;
    // 刺：第 k 个命中时刻由 i%3===k 的那一股刺入
    const hk=i%6;let st=0;if(hk%2===0){const ht=YT.HIT[hk/2];const d=t-ht+90;if(d>=0&&d<90)st=ease(d/90);else if(d>=90&&d<250)st=1-ease((d-90)/160);}
    const k=Math.max(st,fin),Rin=half*0.5;
    R=R+(Rin-R)*k;h=h+(B-h)*k;
    R+=out2*46;
    const gx=ex+Math.cos(a)*R,gy=ey+Math.sin(a)*R*0.42,sy=gy-h;
    let ang;
    if(k>0.02){const dx=ex-gx,dy=cyS-sy;ang=Math.atan2(-dx,dy);}         // 刺入时剑尖对准敌人身体中心
    else{const dir=Math.sin(a)>=0?-1:1,vx=dir,vy=Math.cos(a)*0.42*dir*0.6-0.18;ang=Math.atan2(-vx,vy);}   // 平时横着绕（前面往一边、背面往另一边），略向上；不再在两侧竖起来
    const back=Math.sin(a)<0&&k<0.5?0.72:1;                               // 漏斗背面的剑淡一些，分出前后
    const edge=k>0.5?1:Math.min(1,Math.sin(Math.PI*lv)*2.2);
    out.swords.push({id:'t'+i,gx,gy,h,ang,spin:1,a:Math.min(app*1.6,1)*a2*back*Math.max(0,edge),size:YT.SZ*(k>0.3?1:0.55+0.45*Math.abs(Math.sin(a))),light:0,trail:k>0.05&&k<0.98?6:3});   // 两侧朝镜头方向飞，透视缩短
  }
  // 气流弧：四层椭圆弧随旋风转，收拢时一起缩进去
  const ka=clamp01((t-YT.IN)/250)*(1-fin*0.7)*a2;
  if(ka>0.02)for(let j=0;j<4;j++){const lv=(j+0.5)/4;out.arcs.push({x:ex,y:ey,h:4+lv*H,rx:(Rb+(Rt-Rb)*lv)*tight*(1-0.6*fin)+out2*46,rot:spin*1.15+j*1.7,a:ka*(0.55-0.08*j)});}
  return out;
}
const PLANS={
  yujian(t,c){return yujianTornado(t,c);},   // 2026-12-17 第三次：剑的龙卷风（旧的 yujianRing 保留不用）
  // 万剑诀：剑冲天 → 敌阵上空浮现 6×6 剑阵（远排小）→ 第 16 帧起成片落下 → 地上留剑痕
  wanjian(t,c){
    const tS=16*c.ms,out={swords:[],scars:[]};
    if(t>=0&&t<260){const k=t/260;out.swords.push({id:'big',gx:c.hero[0]-4,gy:c.hero[1],h:lerp(40,320,k*k),ang:Math.PI,spin:1,a:clamp01(t/60)*(1-k*0.3),size:1.2,light:1});}
    if(t>=200)for(let i=0;i<36;i++){
      const s=wanjianSword(i,c,tS);if(t<s.app)continue;
      let h,a;
      if(t<s.F){h=s.h0+10*(1-ease((t-s.app)/220))+Math.sin(t/110+i)*1.2;a=ease((t-s.app)/180);}
      else if(t<s.L){const e=(t-s.F)/150;h=s.h0*(1-e*e);a=1;}
      else{h=-4;a=1-ease((t-s.L-300)/300);out.scars.push({x:s.gx,y:s.gy,i});(out.landed??=[]).push({id:'w'+i,gx:s.gx,gy:s.gy});if(a<=0)continue;}
      out.swords.push({id:'w'+i,gx:s.gx,gy:s.gy,h,ang:0,spin:1,a,size:1.0,group:1});
    }
    return out;
  },
  // 剑神：剑从剑圣胸口涌出排成扇形剑屏 → 一起转向 → 分批齐射；随后沿 5 条平行剑道按固定节拍飞出
  jianshen(t,c){
    const out={swords:[],beam:0,flash:0};
    out.beam=0.4*clamp01((t+900)/500)*(1-clamp01((t-300)/500));
    for(let i=0;i<20;i++){
      const L=i%5,batch=Math.floor(i/5);
      const a0=Math.PI*(0.12+0.76*i/19);
      const px=JS.BX+14+Math.cos(a0)*70,ph=JS.BH+12+Math.sin(a0)*58,pgy=JS.BY-6;
      const tE=-420+i*12,tL=120+batch*110,life=640;
      if(t<tE||t>tL+life)continue;
      let gx,gy,h,ang,a;
      if(t<tL){
        const k=clamp01((t-tE)/260),e=1-(1-k)**3;
        gx=lerp(JS.BX,px,e);gy=lerp(JS.BY,pgy,e);h=lerp(JS.BH,ph,e);
        const r=ease((t+60)/200);
        const o=[px-JS.BX,-(ph-JS.BH)],n=Math.hypot(...o)||1,f=Math.hypot(...JS.fl);
        ang=Math.atan2(-lerp(o[0]/n,JS.fl[0]/f,r),lerp(o[1]/n,JS.fl[1]/f,r));
        a=Math.min(1,k*4);
      }else{
        const k=(t-tL)/life,e=k**1.4,[ex,egy,eh]=lanePos(L,1);
        gx=lerp(px,ex,e);gy=lerp(pgy,egy,e);h=lerp(ph,eh,e);ang=JS.ANG;a=Math.min(1,(1-k)*6);
      }
      out.swords.push({id:'j'+i,gx,gy,h,ang,spin:1,a,size:1,glowK:0.22,trail:3,group:1});
    }
    for(let L=0;L<5;L++)for(let q=0;q*JS.STEP<JS.DUR;q++){
      const t0=JS.T0+q*JS.STEP+(L%2)*JS.STEP/2,k=(t-t0)/JS.LIFE;
      if(k<0||k>1)continue;
      const [gx,gy,h]=lanePos(L,k),a=Math.min(1,k*8,(1-k)*8)*(L===0?0.6:1);
      out.swords.push({id:`s${L}_${q}`,gx,gy,h,ang:JS.ANG,spin:1,a,size:1,far:L===0,glowK:L===4?0.3:0.2,trail:L===4?4:3,group:1});
    }
    out.flash=t>=1700?Math.max(0,1-(t-1700)/220)*0.35:0;
    return out;
  },
};
PLANS.enh=()=>({swords:[]});
PLANS.god=()=>({swords:[]});
// 逍遥神剑（用户 2026-12-06 三改）：上来就满屏万剑齐飞（剑神剑道叠两遍，铺满动画）→ 第一段掉血 →
// 敌阵正上方一把巨剑蓄光 → 砸进地面（第二段掉血）→ 群攻：冲击波、地裂、裂缝光柱、碎石、闪白、重震
// （第三轮起不再用两遍剑神剑道，改为 xiaoyaoVolley 前奏剑阵 + 剑流）
const XG={APPEAR:1950,FALL:2530,HIT:2690,STAY:250};   // 引擎约 3.2s 起不再整屏拷贝（回合收尾），余波要在 HIT+500ms 内收完              // 动画 2240ms 出第一段伤害，引擎停 9 帧后出第二段≈2840（实测）
// 2026-12-16 用户："李逍遥的巨剑我想的就是用天剑当巨剑下落"、剑"跟原版大小"：巨剑改用原版天剑（剑仙 f:11）的 12 帧原图（白光凝成钢剑），原大小，剑尖朝下斜着砸落。
// 原图由 QA 放一次天剑抓下来：resources/pal98-hd/effects/orig-capture/f-11-<帧>.png（107×63，剑尖在左上、剑柄在右下；只放本地，不进仓库）
const TJ_N=12,TJ_TIP=[[0,0],[1,0],[2,1],[2,2],[2,3],[2,4],[2,5],[2,6],[2,7],[2,8],[2,8],[2,8]],TJ_A0=Math.atan2(53,104),TJ_ROT=Math.atan2(-Math.cos(25*Math.PI/180),Math.sin(25*Math.PI/180))-TJ_A0;
let TJ=null;const tjImgs=()=>TJ??=Array.from({length:TJ_N},(_,i)=>{const im=new Image();im.src=`/resources/pal98-hd/effects/orig-capture/f-11-${i}.png`;return im;});
const XSZ=4.6;   // 第七轮：巨剑再大（原 3.4）
const xyCenter=c=>{const F=c.foes;return [F.reduce((a,q)=>a+q[0],0)/F.length,F.reduce((a,q)=>a+q[1],0)/F.length+4];};
// 第四轮（用户：上来先一把剑停一会儿，然后规律地变多，然后万剑齐飞；现在太乱）：
// 0–550ms 只有一把剑悬停 → 同心六边形一圈圈加剑（6/12/18，共 37 把，朝向一致）→ 1250ms 起由内到外平行俯冲，钉进敌阵地面，插着渐隐
const XF={RINGS:3,R0:550,RSTEP:220,GO:1250,GSTEP:60,FLY:380,STUCK:300};
const HEX=[[1,0],[0,1],[-1,1],[-1,0],[0,-1],[1,-1]];
const xyRings=(()=>{const P=[[0,0,0]];for(let k=1;k<=XF.RINGS;k++){let q=k*HEX[4][0],r=k*HEX[4][1];for(let d=0;d<6;d++)for(let s=0;s<k;s++){P.push([q,r,k]);q+=HEX[d][0];r+=HEX[d][1];}}return P;})();
function xyForm(c){
  if(c._xyForm)return c._xyForm;
  const [ex,ey]=xyCenter(c),C=[Math.min(ex+72,270),Math.max(ey-88,58)];   // 阵型整体留在画面里（敌人靠上时不出顶边）
  c._xyForm=xyRings.map(([q,r,k])=>{const o=[14*(q+r/2),9*r],S=[C[0]+o[0],C[1]+o[1]],G=[ex+o[0]*0.9,ey+o[1]*0.55];
    return {k,S,G,gy:G[1],h0:G[1]-S[1],tA:k?XF.R0+(k-1)*XF.RSTEP:0,tL:XF.GO+k*XF.GSTEP};});
  c._xyAng=Math.atan2(-(ex-C[0]),ey-C[1]);
  return c._xyForm;
}
// 第五轮（用户：“你又把万剑齐飞又弄没了”）：剑阵成形后，1150–1950ms 再从右上天外接连飞来 72 把剑，铺满敌阵（和剑阵俯冲同时）
const XW={T0:1150,T1:1950,N:72,FLY:330,STUCK:180};   // 第五轮的自绘剑流（第六轮起不用，留作参考）
const SCARS_ON=false;
const XJ=480;   // 剑神剑道整体后移：剑道从 XJ+JS.T0≈1000ms 起飞，到 ≈2700ms 收完
const xr=(i,s)=>{const x=Math.sin(i*127.1+s*311.7)*43758.5453;return x-Math.floor(x);};
function xyStream(c){
  if(c._xyStream)return c._xyStream;
  const F=c.foes.length?c.foes:[xyCenter(c)];
  c._xyStream=Array.from({length:XW.N},(_,i)=>{const [fx,fy]=F[i%F.length],G=[fx+(xr(i,1)-0.5)*40,fy+4+(xr(i,2)-0.5)*14],S=[G[0]+95+xr(i,3)*90,G[1]-150-xr(i,4)*50];
    return {G,S,h0:G[1]-S[1],ts:XW.T0+(XW.T1-XW.FLY-XW.T0)*(i/XW.N)+xr(i,5)*60,ang:Math.atan2(-(G[0]-S[0]),G[1]-S[1]),size:0.8+xr(i,6)*0.3};});
  return c._xyStream;
}
function xiaoyaoVolley(t,c){
  // 第七轮（用户 2026-12-07：剑阵和剑雨方向不一致，干脆用剑神的招式、去掉剑神人物，再接巨剑）：
  // 整段照搬剑神剑雨（扇形剑屏 → 转向 → 五条平行剑道），不再画六边形剑阵
  const sw=[];
  for(const s of PLANS.jianshen(t-XJ,c).swords)sw.push({...s,id:'x'+s.id});
  return sw;
}
PLANS.xiaoyao=(t,c)=>{
  const out={swords:xiaoyaoVolley(t,c),beam:0,flash:0,cracks:[],dim:0,waves:[],pillars:[]};
  if(t<XJ+JS.T0+JS.DUR)out.dim=0.25*clamp01(t/300);   // 前奏：天色微暗，剑光更显
  const [cx,cy]=xyCenter(c),L0=SWORD_LEN*SWORD_SCALE*XSZ,hEnd=L0*0.22;
  out.dim=Math.max(out.dim,0.42*clamp01((t-XG.APPEAR)/350)*(1-clamp01((t-XG.HIT-250)/450)));
  if(t>=XG.APPEAR&&t<XG.HIT+XG.STAY+260){
    let h,a,glow;
    if(t<XG.FALL){const k=clamp01((t-XG.APPEAR)/300);h=lerp(110,74,1-(1-k)**3)+Math.sin(t/120)*2+8*ease((t-XG.FALL+200)/200);a=k;glow=0.28+0.12*Math.sin(t/60);}   // 天上显形、蓄光、微微上提
    else if(t<XG.HIT){const k=(t-XG.FALL)/(XG.HIT-XG.FALL);h=lerp(82,hEnd,k*k);a=1;glow=0.7;}                                                   // 砸落
    else{h=hEnd;a=1-ease((t-XG.HIT-XG.STAY)/250);glow=0.9*(1-clamp01((t-XG.HIT)/400))+0.3;}                                                       // 插在地上
    // 天剑原图：显形时 0→11 帧（白光凝成钢剑），之后停在第 11 帧；h 是剑尖离地高度（悬停高一些，砸下时剑尖没入地面 4 像素）
    const fr=t<XG.FALL?Math.min(TJ_N-1,Math.floor(clamp01((t-XG.APPEAR)/480)*TJ_N)):TJ_N-1;
    const th=t<XG.FALL?h:t<XG.HIT?lerp(82,-4,clamp01((t-XG.FALL)/(XG.HIT-XG.FALL))**2):-4;
    out.tj={gx:cx+(t<XG.HIT?(th+4)*0.47:0),gy:cy,h:th,a,glow,frame:fr,falling:t>=XG.FALL&&t<XG.HIT};
    if(t<XG.HIT)out.beam=(t<XG.FALL?0.18:0.45)*clamp01((t-XG.APPEAR)/300),out.beamAt=[cx,cy];   // 悬停时光柱淡，免得盖住巨剑
  }
  if(t>=XG.HIT){
    const e=t-XG.HIT;
    out.flash=Math.max(out.flash,(1-clamp01(e/320))*0.9);
    for(let r=0;r<3;r++)out.waves.push({x:cx,y:cy,k:clamp01((e-r*70)/430),a:1-clamp01((e-r*70)/430)});
    out.cracks.push({x:cx,y:cy,k:clamp01(e/180)*1.6,a:1-clamp01((e-300)/250),seed:9});
    c.foes.forEach(([x,y],j)=>{const d=j*40+Math.hypot(x-cx,y-cy)*1.2;if(e<d)return;out.cracks.push({x,y:y+3,k:clamp01((e-d)/200),a:1-clamp01((e-d-250)/250),seed:j});
      out.pillars.push({x,y:y+2,a:(1-clamp01((e-d)/400))*clamp01((e-d)/60)});});
  }
  return out;
};
const JS={LANES:[74,100,112,140,182],BX:236,BY:165,BH:58,SX:300,EX:-60,H0:70,H1:16,LIFE:560,T0:520,DUR:1180,STEP:70};
JS.fl=[JS.EX-JS.SX,-(JS.H1-JS.H0)];JS.ANG=Math.atan2(-JS.fl[0],JS.fl[1]);
const lanePos=(L,k)=>[lerp(JS.SX,JS.EX,k),JS.LANES[L],lerp(JS.H0,JS.H1,k)];
function wanjianSword(i,c,tS){
  const row=Math.floor(i/6),col=i%6;
  const gx=28+col*32+(row%2)*14+(rnd(i)-0.5)*10,gy=82+row*13+(rnd(i,1)-0.5)*5;
  const L=tS+20+rnd(i,3)*(c.dur-tS-120);
  return {gx,gy,h0:gy-20+rnd(i,2)*14,app:200+(row*6+col)*9,L,F:L-150};
}
// 命中时刻表（静态）：{x,y,t,k}；k 越大冲击越重，k<0.3 只溅火花
function hitList(key,c){
  const hits=[];
  if(key==='enh'||key==='god')return hits;   // 加强层：命中按原引擎实际画特效的位置实时加入
  if(key==='xiaoyao'){   // 前奏剑阵射出 + 剑流；巨剑落地：中心重击 + 冲击波扫到每个敌人
    c.foes.forEach(([ex,ey],j)=>{for(let q=0;q<4;q++)hits.push({x:ex,y:ey,t:XJ+JS.T0+300+q*260+j*40,k:.25});});   // 剑神剑道扫过敌阵：每人几下轻命中
    c.foes.forEach(([ex,ey],j)=>hits.push({x:ex,y:ey,t:2200+j*40,k:.9}));
    const [cx,cy]=xyCenter(c);hits.push({x:cx,y:cy,t:XG.HIT,k:1,big:true,quake:1});
    c.foes.forEach(([x,y],j)=>hits.push({x,y,t:XG.HIT+j*40+Math.hypot(x-cx,y-cy)*1.2,k:1}));
    return hits.sort((a,b)=>a.t-b.t);
  }
  if(key==='yujian'){const [ex,ey]=c.target;for(const [t,k] of [[700,.6],[880,.6],[1080,.6],[1265,.95]])hits.push({x:ex,y:ey+(k>.9?2:0),t,k});}
  else if(key==='wanjian'){const tS=16*c.ms;for(let i=0;i<36;i++){const s=wanjianSword(i,c,tS);hits.push({x:s.gx,y:s.gy,t:s.L,k:.35,ground:true});}}
  else{
    const marks=(L,t0)=>ENEMIES.forEach(([ex,ey])=>{if(Math.abs(JS.LANES[L]-ey)>14)return;hits.push({x:ex,y:ey,t:t0+(ex-JS.SX)/(JS.EX-JS.SX)*JS.LIFE,k:.31});});
    for(let i=0;i<20;i+=2)marks(i%5,120+Math.floor(i/5)*110);
    for(let L=0;L<5;L++)for(let q=0;q*JS.STEP<JS.DUR;q+=3)marks(L,JS.T0+q*JS.STEP+(L%2)*JS.STEP/2);
    ENEMIES.forEach(([ex,ey],j)=>hits.push({x:ex,y:ey,t:1700+j*40,k:.9}));
  }
  return hits.sort((a,b)=>a.t-b.t);
}
function camera(t,c){
  if(c.key==='god'){const [gx,gy]=c.godFoot??[160,120],k=ease(t/500);return {z:lerp(1,1.06,k),cx:lerp(W320/2,gx,k*0.6),cy:lerp(H200/2,gy-40,k*0.6)};}
  if(c.key==='enh'&&c.m.plain){   // 原版模式：镜头平时不动；2026-12-16 起命中时往命中点轻推一下再回来
    const pu=PLUS&&c.punch,age=pu?performance.now()-pu.at:1e9,k=age<70?age/70:Math.max(0,1-(age-70)/260);
    return k>0?{z:1+0.11*pu.k*k,cx:lerp(W320/2,pu.x,0.7),cy:lerp(H200/2,pu.y,0.7)}:{z:1,cx:W320/2,cy:H200/2};}
  if(c.key==='enh'){
    const T=c.targets.length?c.targets:ENEMIES,foc=[T.reduce((a,q)=>a+q[0],0)/T.length,T.reduce((a,q)=>a+q[1],0)/T.length];
    const k=ease(t/450),back=ease((t-c.dur-(c.m.post??0))/500),z=lerp(lerp(1,1.02+0.05*c.m.power+(c.m.god?0.03:0),ease((t-200)/400)),1,back);
    return {z,cx:lerp(lerp(c.hero[0],foc[0],k*0.8),W320/2,back),cy:lerp(lerp(c.hero[1]-20,foc[1]-20,k*0.8),H200/2,back)};
  }
  const F=c.foes??ENEMIES,foc=c.key==='yujian'?c.target:c.key==='wanjian'?[110,118]:c.key==='xiaoyao'?[F.reduce((a,q)=>a+q[0],0)/F.length,F.reduce((a,q)=>a+q[1],0)/F.length+6]:[150,128];
  const k=ease(t/450),back=ease((t-c.dur-(c.m.post??0))/500);
  const z=c.key==='xiaoyao'?lerp(1,1.04,ease(t/600))-0.03*ease((t-XG.APPEAR)/400)*(1-ease((t-XG.FALL)/120))+0.08*ease((t-XG.FALL)/150)*(1-ease((t-XG.HIT-300)/500)):lerp(lerp(1,c.key==='jianshen'?1.05:1.07,ease((t-350)/400)),1,back);
  return {z,cx:lerp(lerp(c.hero[0],foc[0],k),W320/2,back),cy:lerp(lerp(c.hero[1]-20,foc[1]-20,k),H200/2,back)};
}

// ---------- 剑贴图（与 demo 相同：程序生成的中式直剑，竖直、剑尖朝下） ----------
const SWORD_SCALE=0.82;
function makeSwordTex(H){
  const P=14,L=H-P*2,W=Math.round(L*0.14)+P*2,c=mk(W,H),g=c.getContext('2d'),cx=W/2;
  const Y=k=>P+k*L;
  const pom=[0,0.03],grip=[0.03,0.2],guard=[0.2,0.226],tipK=0.9;
  const bw0=L*0.021,bw1=L*0.017;
  const bronze=()=>{const gr=g.createLinearGradient(cx-L*0.09,0,cx+L*0.09,0);gr.addColorStop(0,'#f1cf86');gr.addColorStop(0.35,'#c79a48');gr.addColorStop(0.7,'#8a5f22');gr.addColorStop(1,'#5a3b12');return gr;};
  const blade=side=>{g.beginPath();g.moveTo(cx,Y(guard[1]));g.lineTo(cx+side*bw0,Y(guard[1]));g.lineTo(cx+side*bw1,Y(tipK));g.lineTo(cx,Y(1));g.closePath();};
  let gr=g.createLinearGradient(0,Y(guard[1]),0,Y(1));gr.addColorStop(0,'#dfe6ec');gr.addColorStop(0.5,'#f4f7fa');gr.addColorStop(1,'#cfd8e0');
  blade(-1);g.fillStyle=gr;g.fill();
  gr=g.createLinearGradient(0,Y(guard[1]),0,Y(1));gr.addColorStop(0,'#8e98a3');gr.addColorStop(0.45,'#aab4be');gr.addColorStop(1,'#7f8994');
  blade(1);g.fillStyle=gr;g.fill();
  for(const side of [-1,1]){g.save();blade(side);g.clip();for(let i=0;i<16;i++){const x=cx+side*(i/16)*bw0;g.strokeStyle=`rgba(${side<0?'255,255,255':'40,48,58'},${0.05+0.05*rnd(i,side+3)})`;g.lineWidth=1;g.beginPath();g.moveTo(x,Y(guard[1]));g.lineTo(x*0.98+cx*0.02,Y(1));g.stroke();}g.restore();}
  g.strokeStyle='rgba(70,80,92,0.8)';g.lineWidth=Math.max(1,L*0.003);g.beginPath();g.moveTo(cx,Y(guard[1]));g.lineTo(cx,Y(1)-2);g.stroke();
  g.strokeStyle='rgba(255,255,255,0.9)';g.lineWidth=Math.max(1,L*0.0025);g.beginPath();g.moveTo(cx-L*0.004,Y(guard[1]));g.lineTo(cx-L*0.0015,Y(1)-4);g.stroke();
  for(const side of [-1,1]){g.strokeStyle=side<0?'rgba(255,255,255,0.95)':'rgba(225,235,245,0.8)';g.lineWidth=Math.max(1,L*0.0028);g.beginPath();g.moveTo(cx+side*(bw0-0.6),Y(guard[1])+2);g.lineTo(cx+side*(bw1-0.6),Y(tipK));g.lineTo(cx,Y(1));g.stroke();}
  g.beginPath();g.moveTo(cx-L*0.0386,Y(guard[0])+L*0.012);g.quadraticCurveTo(cx-L*0.03,Y(guard[0])-L*0.004,cx,Y(guard[0]));
  g.quadraticCurveTo(cx+L*0.03,Y(guard[0])-L*0.004,cx+L*0.0386,Y(guard[0])+L*0.012);g.lineTo(cx+L*0.054,Y(guard[1])+L*0.006);
  g.quadraticCurveTo(cx,Y(guard[1])-L*0.006,cx-L*0.054,Y(guard[1])+L*0.006);g.closePath();g.fillStyle=bronze();g.fill();
  g.strokeStyle='rgba(60,36,10,0.9)';g.lineWidth=Math.max(1,L*0.003);g.stroke();
  g.strokeStyle='rgba(255,240,200,0.7)';g.lineWidth=1;g.beginPath();g.moveTo(cx-L*0.038,Y(guard[0])+L*0.006);g.quadraticCurveTo(cx,Y(guard[0])-L*0.002,cx+L*0.038,Y(guard[0])+L*0.006);g.stroke();
  const gw=L*0.015;
  g.save();g.beginPath();g.rect(cx-gw,Y(grip[0]),gw*2,Y(grip[1])-Y(grip[0]));g.clip();
  gr=g.createLinearGradient(cx-gw,0,cx+gw,0);gr.addColorStop(0,'#4a3826');gr.addColorStop(0.4,'#2c2017');gr.addColorStop(1,'#120c08');g.fillStyle=gr;g.fillRect(cx-gw,Y(grip[0]),gw*2,Y(grip[1])-Y(grip[0]));
  const stp=L*0.018;g.lineWidth=Math.max(1,L*0.0035);
  for(let y=Y(grip[0])-gw*2;y<Y(grip[1])+gw*2;y+=stp){
    g.strokeStyle='rgba(150,110,70,0.65)';g.beginPath();g.moveTo(cx-gw,y);g.lineTo(cx+gw,y+gw*1.2);g.stroke();
    g.strokeStyle='rgba(20,12,6,0.7)';g.beginPath();g.moveTo(cx+gw,y);g.lineTo(cx-gw,y+gw*1.2);g.stroke();
  }
  g.restore();
  g.beginPath();g.ellipse(cx,Y(pom[0])+L*0.016,L*0.024,L*0.016,0,0,Math.PI*2);g.fillStyle=bronze();g.fill();g.strokeStyle='rgba(60,36,10,0.9)';g.lineWidth=Math.max(1,L*0.003);g.stroke();
  const o=mk(W,H),og=o.getContext('2d');og.filter='blur(1.5px)';og.drawImage(c,0,0);og.filter='none';og.globalCompositeOperation='source-in';og.fillStyle='rgba(20,26,34,0.55)';og.fillRect(0,0,W,H);
  const out=mk(W,H),ot=out.getContext('2d');ot.drawImage(o,0,0);ot.drawImage(c,0,0);
  return out;
}
let SW=null;
function swordAssets(){
  if(SW)return SW;
  const tex=makeSwordTex(512),P=14;
  const sil=mk(tex.width,tex.height),sg=sil.getContext('2d');sg.filter='blur(5px)';sg.drawImage(tex,0,0);sg.filter='none';sg.globalCompositeOperation='source-in';sg.fillStyle='#000';sg.fillRect(0,0,sil.width,sil.height);
  const glow=blurred(tex,9),gg=glow.getContext('2d');gg.globalCompositeOperation='source-atop';gg.fillStyle='rgba(150,195,255,0.55)';gg.fillRect(0,0,glow.width,glow.height);
  // 剑长沿用原版 fire:5 第 0 帧里剑的长度（原版像素），实测值见交接文档
  SW={tex,blur:blurred(tex,4),glow,sil,L:SWORD_LEN*tex.height/(tex.height-P*2),ar:tex.width/tex.height};
  return SW;
}
const SWORD_LEN=25.67;   // 2026-12-04 实测：fire:5 第 0 帧剑长 25.67 原版像素
const SUN=[0.5,-0.28],SUN_ANG=Math.atan2(-SUN[0],SUN[1]),SUN_LEN=Math.hypot(...SUN);
// 2026-12-16 用户：御剑术、剑神"剑太大了"，剑"跟原版大小"：剑长按原版 25.67 像素，只留一点远近（0.85–1.1 倍），不再乘 0.82 和最多 1.9 倍的透视
const swordLen=s=>SW.L*s.size*Math.min(1.1,Math.max(0.85,persp(s.gy,Math.max(0,s.h))));

export class BattleFX {
  constructor(presenter,{enabled=true}={}){
    this.p=presenter;this.enabled=enabled;this.cast=null;this.rings=[];this.particles=[];this.kicks=[];
    this.sceneId=null;this.screenId=null;this.inBattle=false;this.enemies=[];this.heroes=[];
    this.ui=null;this.scene=null;this.redirect=null;this.captured=false;this.raf=0;this.last=performance.now();
    this.stats={casts:0,suppressed:0,composed:0,rafComposed:0,hits:0};
  }
  begin(packet){
    if(this.redirect)this.endPacket();
    this.packet=packet.frame;this.screenId=packet.screen;this.captured=false;
    if(this.inBattle&&!packet.inBattle){this.marks=[];this.stuck=[];this.stuckLanded=null;this.weather=null;this.cast=null;this.oShake=null;this.rings=[];this.particles=[];this.kicks=[];this.heroes=[];this.enemies=[];this.prevHeroes=null;this.prevEnemies=null;}
    this.inBattle=!!packet.inBattle;
  }
  sceneStart(id){if(!this.inBattle)return;this.sceneId=id;if(this.heroes.length)this.prevHeroes=this.heroes;if(this.enemies.length)this.prevEnemies=this.enemies;this.enemies=[];this.heroes=[];}
  foes(){const f=(this.enemies.length?this.enemies:this.prevEnemies??[]).map(([x,y,h])=>[x,y,h]);return f.length?f:ENEMIES.map(([x,y])=>[x,y,40]);}
  // 招式精灵按 y 排序画，可能先于主角；所以连上一帧的站位一起看
  casters(){return [...this.heroes,...(this.prevHeroes??[])].filter(h=>h.frame===5||h.frame===6);}
  // 记录站位、识别招式；返回 true 表示不画原版高清帧（由演出代替）
  observe(state,e){
    if(!this.enabled||!this.inBattle)return false;
    const foot=[e.x+e.width/2,e.y+e.height];
    if(e.archive==='abc'&&state.id===this.sceneId){this.enemies.push([foot[0],foot[1],e.height]);
      const c=this.cast;   // 灵葫咒（第三轮）：吸的过程中目标敌人由演出层接管绘制（拉长、旋进葫芦口），合盖后交还原版
      if(c?.m?.style==='gourd'&&this.active()){const T=styleTimes(c),t=this.clock(),f=aimsOf(c)[0];
        if(f&&Math.abs(f[0]-foot[0])<10&&Math.abs(f[1]-foot[1])<12&&t>=T.rise&&t<T.close+60){c.victim={archive:e.archive,chunk:e.chunk,frame:e.frame,w:e.width,h:e.height,foot};this.stats.suppressed++;return true;}}
      return false;}
    if(e.archive==='f'){
      const sm=SUMMONS[e.chunk];
      const god=GODS[e.chunk];
      if(god){if((!god.plain||PLUS)&&state.id===this.sceneId)this.godSeen(e.chunk,god,foot,e);}   // 2026-12-16：原版神也进来，只加场景特效（不加降临光柱法阵）   // 第六轮：灵儿的召唤神回原版（不加降临）
      else if(sm){if(e.frame>=1&&e.frame<=sm.n-2&&state.id===this.sceneId)this.summonSeen(sm,e.frame,foot);}   // 出招期间精灵停在最后一帧，不再算召唤
      else if(state.id===this.sceneId){if(e.chunk===11)this.skyAt=performance.now();else this.heroes.push({foot,frame:e.frame});}
      return false;
    }
    if(e.archive==='data'&&e.chunk===10&&e.frame<15&&e.frame%3===0&&state.id===this.screenId&&this.lastKick!==this.packet){this.lastKick=this.packet;this.kick(0.8,120);return false;}
    if(e.archive!=='fire')return false;
    if(state.id!==this.sceneId&&state.id!==this.screenId){if(this.cast?.key==='wanjian'&&e.chunk===21){this.stats.suppressed++;return true;}return false;}   // 印到战场背景上的原版印记（场地破坏）：不藏；万剑诀例外——用我们落地的剑留在地上（2026-12-16 用户：原版印的剑和新版落点接不上）
    if(!this.fireSeen(e.chunk,state.id===this.sceneId?foot:null,e.frame))return false;
    const cm=this.cast.m;
    if(this.cast.key==='enh'){   // 加强层：原版帧照画；投掷武器、天师符全藏，投掷物飞行时先藏
      const hu=HIDE_UNTIL[cm.style];
      if(!(HIDE_ALL.has(cm.style)||hu&&this.clock()<styleTimes(this.cast)[hu]))return false;
    }else if(cm.keep)return false;
    this.stats.suppressed++;return true;
  }
  newCast(chunk,m=M(chunk)){
    const key=m.key;
    const caster=this.casters()[0]??this.heroes[0]??this.prevHeroes?.[0];
    const c={key,chunk,m,ms:m.ms,dur:m.dur,l:m.l,i:-1,lastPacket:null,t0:performance.now(),
      hero:caster?caster.foot:[230,166],target:[ENEMIES[1][0],ENEMIES[1][1]],foes:this.foes(),hits:null,hitAt:0,lastT:-1e9,targets:[],bolts:[],slashes:[],flashAt:-1e9};
    if(m.origShake)this.oShake={at:c.t0+m.l*m.ms,until:c.t0+(m.l+m.origShake)*m.ms,ms:m.ms};   // 原版：特效放完后整屏上下抖 shake 帧（HD 输出原先丢了这段）
    if(key==='wanjian')this.stuckLanded=new Set();
    this.cast=c;this.stats.casts++;return c;
  }
  // 原版抖屏（video.c：奇数帧整屏上移 3 像素、偶数帧下移 3 像素）
  origShakeY(now){const o=this.oShake;if(!o||now<o.at||now>=o.until)return 0;return (Math.floor((now-o.at)/o.ms)&1)?-3:3;}
  summonSeen(sm,frame,foot){
    const now=performance.now();if(PLUS)this.weatherOn('gale',now,900);   // 剑圣现身时就起风
    let c=this.cast;if(!c||c.chunk!==sm.fire||c.i>=0&&c.lastT>c.dur)c=this.newCast(sm.fire);
    if(c.i>=0)return;
    c.t0=now+(sm.n-1-frame)*sm.ms+sm.lead;   // 预估第一帧 fire 的时刻，出招时再校正
  }
  fireSeen(chunk,foot,frame){
    const now=performance.now();
    let c=this.cast;
    if(c&&c.chunk===chunk&&c.lastPacket===this.packet){if(c.key==='enh')this.enhTarget(c,foot);return true;}
    const cm=c&&c.chunk===chunk?c.m:null;
    // 不重复的招式：帧号就是第几帧（帧号变小 = 新的一次出招）；重复的招式按包计数
    // 2026-12-06：同一招里几块精灵各播各的帧（飞岩术、泰山压顶），帧号回落不算新招；停发 250ms 以上才算新的一次
    const restart=!cm||(cm.times===0?c.i>=0&&frame<=c.i&&now-c.lastFire>250:c.i>=c.l-1);
    if(restart){
      const act=readAct();
      if(act){
        if(act.enemy){this.cast=null;return false;}   // 敌人行动：原版（天剑第二轮起按用户要求加强，不再排除）
        const god=this.lastGod&&now-this.lastGod.at<1500?this.lastGod.g:null;
        const mv=act.type===3&&MOVES[chunk]&&(chunk!==14||act.id===347)?MOVES[chunk]:actMove(act,chunk,god);
        if(!mv){this.cast=null;return false;}
        const gf=this.lastGod?.foot;this.lastGod=null;c=this.newCast(chunk,mv);if(mv.god)c.godFoot=gf;
      }else{
      if(!M(chunk)){this.cast=null;return false;}
      // 敌人放同一特效时主角不在施法姿势（第 5、6 帧），照常显示原版帧
      // 天剑（剑仙 f:11 之后的 fire 14）保持原版，不演出
      if(chunk===14&&performance.now()-(this.skyAt??-1e9)<4000||M(chunk).key!=='jianshen'&&!this.casters().length){this.cast=null;return false;}
      c=this.newCast(chunk);
      }
    }
    const m=c.m;
    c.lastPacket=this.packet;c.i=m.times===0?Math.max(frame,c.i):c.i+1;c.lastFire=now;
    if(c.i>=c.l){c.l=c.i+1;c.dur=c.l*c.ms;}
    if(c.i===0&&foot&&c.key==='yujian'){
      c.target=foot;
      // 剑刺向敌人身体中部，不是脚底
      const near=[...this.enemies,...(this.prevEnemies??[])].sort((a,b)=>Math.hypot(a[0]-foot[0],a[1]-foot[1])-Math.hypot(b[0]-foot[0],b[1]-foot[1]))[0];
      if(near&&Math.hypot(near[0]-foot[0],near[1]-foot[1])<30)c.B=Math.max(10,Math.min(45,near[2]*0.5));
    }
    if(!c.hits){c.hits=hitList(c.key,c);c.hitAt=0;}
    if(c.key==='enh')this.enhTarget(c,foot);
    const want=now-c.i*c.ms;
    c.t0=Math.abs(want-c.t0)>120?want:c.t0+(want-c.t0)*0.3;
    return true;
  }
  clock(now=performance.now()){
    const c=this.cast;if(!c)return 0;
    let t=now-c.t0;
    if(c.i>=0&&c.i<c.l-1&&now-c.lastFire<250)t=Math.min(t,(c.i+1.2)*c.ms);   // 原引擎卡顿时不跑到前面；停发帧就不再卡住
    return t;
  }
  active(now=performance.now()){
    const c=this.cast;if(!c)return false;
    if(c.key==='god'){if(now-c.lastSeen>400&&!(PLUS&&this.weather&&now<this.weather.until)){this.cast=null;return false;}return true;}
    if(c.i<0&&now-c.t0>2000){this.cast=null;return false;}   // 预估了召唤但没等到出招
    if(this.clock(now)>c.dur+Math.max(650+(c.m.post??0),(c.m.origShake??0)*c.ms+100)){if(PLUS&&this.weather&&now<this.weather.until)return true;this.cast=null;return false;}   // 场景特效还没收完：先不结束   // 有原版抖屏的招要等抖完
    return true;
  }
  // 加强层：记录本帧特效落点；到命中帧就加一次命中（多目标各一次）
  enhTarget(c,foot){
    if(!foot)return;
    const m=c.m,p=[foot[0],foot[1]-2];c.lastFoot=p;
    if(!c.targets.some(q=>Math.abs(q[0]-p[0])<8&&Math.abs(q[1]-p[1])<6))c.targets.push(p);
    const pass=(c.i-m.fireDelay)%(m.n-m.fireDelay||1);
    if(c.i<m.fireDelay||pass%m.step!==0||LIVE_OFF.has(m.style))return;
    const key=c.i+':'+Math.round(p[0]/8)+':'+Math.round(p[1]/6);
    if((c.hitKeys??=new Set()).has(key))return;c.hitKeys.add(key);
    const last=pass+m.step>=m.n-m.fireDelay&&c.i>=c.l-(m.n-m.fireDelay);
    c.hits.push({x:p[0],y:p[1],t:c.i*c.ms,k:last?0.6+0.4*m.power:0.35+0.3*m.power,tpl:m.tpl});
  }
  // 元素模板、各风格画法见 battle-fx-styles.mjs
  elem(out,t,c,now){drawElem(this,out,t,c,now);}
  elemHit(h){styleElemHit(this,this.cast,h);}
  spawn(x,y,o){if(this.particles.length<600)this.particles.push({x,gy:y,z:0,vx:0,vy:0,vz:0,life:1,...o});}
  swordTex(){return swordAssets();}
  beamAt(out,x,gy,k,col){this.beam(out,x,gy,k,col);}
  partyFeet(){const seen=[];for(const h of [...this.heroes,...(this.prevHeroes??[])])if(!seen.some(q=>Math.abs(q[0]-h.foot[0])<10&&Math.abs(q[1]-h.foot[1])<10))seen.push(h.foot);return seen.length?seen:[this.cast?.hero??[230,166]];}
  // 召唤神在场：天色压暗、光柱、法阵、元素光晕；出招特效到来时转成该神的强化元素演出
  godSeen(chunk,g,foot,e){
    const now=performance.now(),act=readAct();if(act?.enemy)return;
    let c=this.cast;
    if(c&&c.key!=='god'&&c.m.god===g&&this.active(now)){c.godFoot??=foot;return;}   // 出招时神仍停在场上：不打断出招演出
    if(!c||c.key!=='god'||c.godChunk!==chunk||now-c.lastSeen>600){
      c=this.newCast(-1,{key:'god',ms:50,dur:1e9,l:1e9,n:0,times:0,fireDelay:0,god:g,fx:{light:g.color,r:120,spark:g.color,shake:1,circle:g.color}});
      c.godChunk=chunk;c.t0=now;c.i=0;c.hits=[];c.lastFire=-1e9;
    }
    c.lastSeen=now;if(!c.godFoot||foot[1]>c.godFoot[1]-40){c.godFoot=foot;if(e)c.godBox={x:e.x,y:e.y,w:e.width,h:e.height};}this.lastGod={g,at:now,foot:c.godFoot};
    if(PLUS)this.weatherOn(g.name==='剑仙'?'heaven':g.tpl,now,1600);
  }
  weatherOn(tpl,now,ms){const w=this.weather;if(w&&w.tpl===tpl&&now<w.until+300)w.until=Math.max(w.until,now+ms);else this.weather={tpl,at:now,until:now+ms,lastKick:now,flashAt:-1e9,nextFlash:now+300};}
  kick(amp,ms){this.kicks.push({amp,ms,at:performance.now()});}
  shake(now){
    let s=0;
    for(const r of this.rings)s=Math.max(s,r.shake*Math.max(0,1-(now-r.at)/160));
    for(const k of this.kicks)s=Math.max(s,k.amp*Math.max(0,1-(now-k.at)/k.ms));
    return s;
  }
  // 场景缓冲 → 屏幕的整屏拷贝。返回 true 表示已由这里画好
  sceneBlit(state,source,r){
    if(!this.enabled||!this.inBattle||source.id!==this.sceneId||state.id!==this.screenId)return false;
    if(r.left||r.top||r.width!==source.native.width||r.height!==source.native.height)return false;
    const now=performance.now();
    if(this.active(now)){
      const w=source.high.width,h=source.high.height;
      if(!this.scene||this.scene.width!==w||this.scene.height!==h){this.scene=mk(w,h);this.ui=mk(w,h);}
      const sg=this.scene.getContext('2d');if(!(PLUS&&now<(this.freezeUntil??0))){sg.globalCompositeOperation='copy';sg.drawImage(source.high,0,0);sg.globalCompositeOperation='source-over';}   // 顿帧：命中后约 0.1 秒内画面停住
      state.context.drawImage(source.high,0,0,r.width,r.height);
      const ug=this.ui.getContext('2d');ug.setTransform(1,0,0,1,0,0);ug.clearRect(0,0,w,h);
      ug.setTransform(w/source.native.width,0,0,h/source.native.height,0,0);ug.imageSmoothingEnabled=false;
      if(!this.redirect)this.redirect={state,context:state.context};
      state.context=ug;
      return true;
    }
    const s=this.shake(now),oy=this.origShakeY(now);
    if(s<0.05&&!oy)return false;
    const z=1+2*s/160,cx=160,cy=100,ctx=state.context;
    ctx.save();ctx.transform(z,0,0,z,cx*(1-z)+(Math.random()*2-1)*s,cy*(1-z)+(Math.random()*2-1)*s*0.6+oy);
    ctx.drawImage(source.high,0,0,r.width,r.height);ctx.restore();
    return true;
  }
  // 包结束：界面层并回屏幕（屏幕内容保持“场景 + 界面”的正确语义）
  endPacket(){
    const rd=this.redirect;if(!rd)return;this.redirect=null;
    rd.state.context=rd.context;
    const ctx=rd.context;ctx.save();ctx.setTransform(1,0,0,1,0,0);ctx.drawImage(this.ui,0,0);ctx.restore();
    this.captured=true;
  }
  // 输出：调色板被改过（淡入淡出等）时不套镜头，交回原样
  present(out,tinted){
    // 神淡入（引擎 PAL_BattleFadeScene，不走整屏拷贝）：直接在输出上叠降临演出
    if(PLUS&&!this.captured&&!tinted&&this.inBattle&&this.weather&&performance.now()<this.weather.until){const sc=out.canvas.width/W320;out.save();out.setTransform(sc,0,0,sc,0,0);drawWeather(this,out,this.weather,performance.now());out.restore();}   // 神淡入、出招前后：直接叠在输出上
    if(!this.captured&&!tinted&&this.cast?.key==='god'&&!this.cast.m.god.plain&&this.cast.m.god.name!=='剑仙'&&this.p.battleFade){this.cast.lastSeen=performance.now();this.godOverlay(out);return;}   // 淡入期间不重画场景，神算一直在场
    if(!this.captured||tinted||!this.active()){this.captured=false;return;}
    this.compose(out);this.stats.composed++;
    if(!this.raf)this.raf=requestAnimationFrame(()=>this.tick(out));
  }
  swayScene(out,now){
    const w=this.weather,k=clamp01((now-w.at)/350)*clamp01((w.until-now)/600)*(0.55+0.45*(w.sway??0.5));if(k<0.03)return;
    // 只动敌人头顶以上（留 6 像素余量），人物不变形；越往上摆得越大，整体往左（顺风）偏，再叠来回晃
    const tops=[...(this.enemies.length?this.enemies:this.prevEnemies??[])].map(([x,y,h])=>y-h);
    const lim=Math.max(24,Math.min(110,(tops.length?Math.min(...tops):90)-6)),H=this.scene.height/H200,step=3;
    for(let y=0;y<lim;y+=step){const f=Math.pow(1-y/lim,1.4),dx=k*f*(-5.5+4.2*Math.sin(now/240+y/20));
      out.drawImage(this.scene,0,y*H,this.scene.width,step*H,dx,y,W320,step);}
    // 整体左偏时右边那条缝露出底下未偏移的同一张图，看不出接缝
  }
  godOverlay(out){
    const now=performance.now(),sc=out.canvas.width/W320;
    out.save();out.setTransform(sc,0,0,sc,0,0);out.imageSmoothingEnabled=true;drawGod(this,out,this.clock(now),this.cast,now,true);out.restore();this.stats.godOverlay=(this.stats.godOverlay??0)+1;
  }
  tick(out){
    this.raf=0;
    if(!this.captured||!this.active())return;
    this.compose(out);this.stats.rafComposed++;this.p.atb?.draw(out);this.p.enemyHp?.draw(out);   // 演出逐帧重画时身法条也要画（?atb=1）
    this.raf=requestAnimationFrame(()=>this.tick(out));
  }
  compose(out){
    const now=performance.now(),dt=Math.max(0,Math.min(50,now-this.last));this.last=now;
    const c=this.cast,t=this.clock(now),fx=c.m.fx,sw=swordAssets();
    if(c.key==='enh'&&c.m.style&&!c.styleHits&&(c.targets.length||c.m.whole||t>40)){c.styleHits=1;c.hits.push(...styleHits(c));c.hits.sort((a,b)=>a.t-b.t);c.hitAt=0;}
    if(c.hits)while(c.hitAt<c.hits.length&&c.hits[c.hitAt].t<=t){const h=c.hits[c.hitAt++];if(h.done)continue;h.done=1;if(h.t>c.lastT-200)this.impact(h,fx,now);}
    c.lastT=t;
    const P=t>-1200?PLANS[c.key](t,c):{swords:[]};
    const cam=camera(t,c),s=this.shake(now),z=Math.max(cam.z,1+2*s/160);
    const shx=(Math.random()*2-1)*s,shy=(Math.random()*2-1)*s*0.6+this.origShakeY(now),sc=out.canvas.width/W320;
    out.save();
    out.setTransform(sc*z,0,0,sc*z,(cam.cx*(1-z)+shx)*sc,(cam.cy*(1-z)+shy)*sc);
    out.imageSmoothingEnabled=true;out.globalCompositeOperation='source-over';out.globalAlpha=1;
    out.drawImage(this.scene,0,0,W320,H200);
    if(PLUS&&this.weather?.tpl==='gale'&&now<this.weather.until)this.swayScene(out,now);   // 2026-12-17 起风：敌人头顶以上的景物（竹林、墙、天）随风摆
    if(PLUS&&c.key==='enh'&&c.m.plain&&(c.m.whole||c.m.power>=0.5)){   // 2026-12-16 大招压场：四周压暗（不压特效本身），出招结束淡出
      const v=0.62*Math.min(1,c.m.power+0.4)*ease(t/250)*(1-ease((t-c.dur)/350));
      if(v>0.02){const gr=out.createRadialGradient(W320/2,H200/2-10,40,W320/2,H200/2-10,190);gr.addColorStop(0,'rgba(0,0,0,0)');gr.addColorStop(1,`rgba(4,3,8,${v})`);out.fillStyle=gr;out.fillRect(-20,-20,360,240);}}
    if(P.landed&&!this.stuckFor?.has(c)){const L=this.stuckLanded??=new Set();let n=0;   // 万剑诀：落地的剑留在地上直到战斗结束（画在背景层，人物下面）
      for(const q of P.landed)if(!L.has(q.id)){L.add(q.id);(this.stuck??=[]).push({id:q.id,gx:q.gx,gy:q.gy,h:SWORD_LEN*0.25,ang:0,spin:1,a:1,size:1,group:1,at:now});n++;
        if(PLUS&&n<=3){for(let i=0;i<6;i++){const an=Math.random()*Math.PI*2;this.spawn(q.gx,q.gy,{z:2,vx:Math.cos(an)*40,vy:Math.sin(an)*14,vz:40+Math.random()*60,g:1,col:[130,100,70],w:1.6,rock:1,life:0.8});}}}
      if(n&&PLUS)this.kick(0.8+0.1*n,120);}
    if(PLUS){if(c.m.god&&c.key!=='god'&&c.m.style!=='tianjian'&&this.clock(now)<c.dur+200)this.weatherOn(c.m.god.tpl,now,900);if(c.key==='xiaoyao'&&t<XG.HIT+300)this.weatherOn('gale',now,700);if(c.key==='jianshen'&&t<c.dur+200)this.weatherOn('gale',now,700);if(c.m.style==='tianjian'&&t<c.dur+200)this.weatherOn('heaven',now,700);   /* 2026-12-16 剑神、天剑也加整场景 */if(this.weather&&now<this.weather.until)drawWeather(this,out,this.weather,now);}   // 2026-12-16 神和逍遥神剑：整场景特效
    if(c.key==='god'&&!c.m.god.plain&&c.m.god.name!=='剑仙')drawGod(this,out,t,c,now);   // 2026-12-17 天剑不画降临光柱法阵（用户：光影太多）
    if(c.key==='enh'){const d=styleDim(c,t);if(d>0){out.fillStyle=`rgba(6,8,22,${d})`;out.fillRect(-20,-20,360,240);}}
    if(P.scars)for(const q of P.scars){
      out.save();out.translate(q.x,q.y);out.scale(1,0.4);out.strokeStyle='rgba(20,14,10,0.55)';out.lineWidth=1.2;
      for(let k=0;k<4;k++){const a=rnd(q.i,k+9)*Math.PI*2;out.beginPath();out.moveTo(0,0);out.lineTo(Math.cos(a)*(4+rnd(q.i,k)*6),Math.sin(a)*(4+rnd(q.i,k)*6));out.stroke();}
      out.restore();
    }
    if(P.dim>0){out.fillStyle=`rgba(6,8,22,${P.dim})`;out.fillRect(-20,-20,360,240);}
    if(P.beam>0)this.beam(out,P.beamAt?.[0]??240,P.beamAt?.[1]??165,P.beam,fx.circle);
    for(const w of P.waves??[]){if(w.a<=0||w.k<=0)continue;out.save();out.globalCompositeOperation='lighter';out.translate(w.x,w.y);out.scale(1,0.38);   // 冲击波环
      const R=10+190*ease(w.k);out.strokeStyle=`rgba(${fx.circle.join(',')},${0.7*w.a})`;out.lineWidth=7*w.a+1;out.beginPath();out.arc(0,0,R,0,Math.PI*2);out.stroke();
      out.strokeStyle=`rgba(255,250,230,${0.9*w.a})`;out.lineWidth=2*w.a+0.5;out.stroke();out.restore();}
    for(const q of P.pillars??[])if(q.a>0)this.beam(out,q.x,q.y,q.a,fx.circle);
    for(const q of P.cracks??[]){   // 地裂金纹：从落点向四周放射
      if(q.a<=0)continue;out.save();out.globalCompositeOperation='lighter';out.translate(q.x,q.y);out.scale(1,0.42);out.lineCap='round';
      for(let i=0;i<7;i++){
        const a=i/7*Math.PI*2+rnd(i+q.seed*20,5)*0.3,L=(22+rnd(i+q.seed*20,6)*26)*ease(q.k);
        for(const [w,al,cc] of [[4,0.35,fx.circle],[1.3,0.95,[255,250,225]]]){
          out.strokeStyle=`rgba(${cc.join(',')},${al*q.a})`;out.lineWidth=w;out.beginPath();out.moveTo(0,0);
          for(let s=1;s<=4;s++){const k=s/4;out.lineTo(Math.cos(a+(rnd(i,s)-0.5)*0.35)*L*k,Math.sin(a+(rnd(i,s)-0.5)*0.35)*L*k);}
          out.stroke();
        }
      }
      out.restore();groundLight(out,q.x,q.y,0,fx.light,60,q.a*0.5);
    }
    for(const q of P.swords)if(q.light&&q.a>0)groundLight(out,q.gx,q.gy,Math.max(0,q.h),fx.light,fx.r*(q.size>1.5?1.2:1),q.a*0.8);
    const air=P.swords.filter(q=>q.group&&q.h>0&&q.a>0.3);
    if(air.length){const mm=k=>air.reduce((a,q)=>a+q[k],0)/air.length;groundLight(out,mm('gx'),mm('gy'),mm('h'),fx.light,fx.r,Math.min(c.key==='jianshen'?0.5:c.key==='wanjian'?0.4:0.9,air.length/8));}
    for(const r of this.rings){const age=now-r.at;if(age<160)groundLight(out,r.x,r.y,6,fx.spark,80*Math.max(0.6,r.k),(1-age/160)*Math.min(1,r.k));}
    for(const q of P.arcs??[]){   // 御剑术气流弧（淡、不发光）
      out.save();out.translate(q.x,q.y-q.h);out.scale(1,0.42);out.lineCap='round';
      for(const [w,al] of [[2.4,0.10],[0.9,0.28]]){out.strokeStyle=`rgba(225,236,238,${al*q.a})`;out.lineWidth=w;out.beginPath();out.arc(0,0,q.rx,q.rot,q.rot+1.5);out.stroke();}
      out.restore();}
    for(const q of P.swords)this.swordShadow(out,q);
    for(const r of this.rings){
      const age=now-r.at,a=(1-age/420)*Math.min(1,r.k);if(a<=0)continue;
      out.save();out.globalCompositeOperation='lighter';out.translate(r.x,r.y);out.scale(1,0.38);
      out.strokeStyle=`rgba(${fx.spark.join(',')},${0.8*a})`;out.lineWidth=2.2*a+0.4;
      out.beginPath();out.arc(0,0,6+age/420*46*r.k*(r.k>0.9?1.6:1),0,Math.PI*2);out.stroke();out.restore();
    }
    if(c.key==='enh'){this.elem(out,t,c,now);if(c.m.style)drawStyle(this,out,t,c,now);}
    // 拖影：同一时刻的编排只算一次
    const cache=new Map(),planAt=d=>{if(!cache.has(d)){const mp=new Map();for(const o of PLANS[c.key](t-d,c).swords)mp.set(o.id,o);cache.set(d,mp);}return cache.get(d);};
    for(const q of [...P.swords].sort((a,b)=>a.gy-b.gy)){
      if(!q.size)continue;
      const n=q.trail??4,stp=q.trail?10:16;
      const trail=q.h>0?Array.from({length:n},(_,j)=>j+1).map(j=>{const o=planAt(j*stp).get(q.id);return o&&Math.hypot(o.gx-q.gx,(o.gy-o.h)-(q.gy-q.h))>1.5&&{...o,fade:1-j/(n+1)};}).filter(Boolean):[];
      this.sword(out,q,trail);
    }
    if(P.tj)this.tianjian(out,P.tj);
    for(const p of this.particles){
      if(p.puff){   // 2026-12-16 烟、雾、尘团：越飘越大、越淡
        const age=1-Math.max(0,p.life)/p.life0,R=p.w*(1+age*2.2),a=p.a*Math.min(1,p.life*2)*(age<0.15?age/0.15:1);if(a<0.01)continue;
        const gr=out.createRadialGradient(p.x,p.gy-p.z,0,p.x,p.gy-p.z,R);gr.addColorStop(0,`rgba(${p.col.join(',')},${a})`);gr.addColorStop(1,`rgba(${p.col.join(',')},0)`);
        out.save();out.globalCompositeOperation=p.add?'lighter':'source-over';out.fillStyle=gr;out.beginPath();out.arc(p.x,p.gy-p.z,R,0,Math.PI*2);out.fill();out.restore();continue;}
      if(p.glow){   // 2026-12-16 发光点：火星、冰晶、光点
        const a=Math.min(1,p.life*1.4)*(0.75+0.25*Math.sin(performance.now()/60+p.x)),R=p.w*1.7;
        const gr=out.createRadialGradient(p.x,p.gy-p.z,0,p.x,p.gy-p.z,R);gr.addColorStop(0,`rgba(255,255,255,${a})`);gr.addColorStop(0.25,`rgba(${p.col.join(',')},${a})`);gr.addColorStop(1,`rgba(${p.col.join(',')},0)`);
        out.save();out.globalCompositeOperation='lighter';out.fillStyle=gr;out.beginPath();out.arc(p.x,p.gy-p.z,R,0,Math.PI*2);out.fill();out.restore();continue;}
      if(p.leaf){   // 2026-12-17 树叶：小叶片翻转（宽度随翻转变化），不画成短线
        p.rot+=(p.vr??0)*0.016;const a=Math.min(1,p.life*1.2);if(a<0.02)continue;
        out.save();out.translate(p.x,p.gy-p.z);out.rotate(p.rot);out.scale(1,Math.max(0.2,Math.abs(Math.sin(p.rot*1.7))));
        out.fillStyle=`rgba(${p.col.join(',')},${0.9*a})`;out.beginPath();out.ellipse(0,0,p.w*1.3,p.w*0.6,0,0,Math.PI*2);out.fill();
        out.strokeStyle=`rgba(40,48,30,${0.5*a})`;out.lineWidth=0.4;out.beginPath();out.moveTo(-p.w*1.2,0);out.lineTo(p.w*1.2,0);out.stroke();out.restore();continue;}
      out.save();out.globalCompositeOperation=p.dust||p.rock?'source-over':'lighter';
      out.strokeStyle=p.dust?`rgba(120,100,78,${0.55*p.life})`:p.col?`rgba(${p.col.join(',')},${Math.min(1,p.life)})`:`rgba(${fx.spark.join(',')},${p.life})`;out.lineWidth=p.w??(p.dust?1.6:0.8);out.lineCap='round';
      out.beginPath();out.moveTo(p.x,p.gy-p.z);out.lineTo(p.x-p.vx*0.025,p.gy-p.z+p.vz*0.025-p.vy*0.025);out.stroke();out.restore();
    }
    if(P.flash){out.fillStyle=`rgba(255,248,230,${0.45*P.flash})`;out.fillRect(-20,-20,360,240);}
    if(c.key==='enh'&&c.m.style!=='tianjian'&&now-c.flashAt<150){out.fillStyle=`rgba(235,240,255,${0.32*(1-(now-c.flashAt)/150)})`;out.fillRect(-20,-20,360,240);}
    out.restore();
    out.save();out.setTransform(1,0,0,1,0,0);out.globalCompositeOperation='source-over';out.drawImage(this.ui,0,0,out.canvas.width,out.canvas.height);out.restore();
    for(const p of this.particles){
      p.x+=p.vx*dt/1000;p.gy+=p.vy*dt/1000;p.z+=p.vz*dt/1000;p.vz-=420*(p.g??1)*dt/1000;
      if(p.z<0){if(p.rock&&!p.landed){p.landed=1;for(let i=0;i<3&&this.particles.length<400;i++){const a=Math.random()*Math.PI*2;this.particles.push({x:p.x,gy:p.gy,z:1,vx:Math.cos(a)*25,vy:Math.sin(a)*12,vz:30,life:0.7,dust:true});}}p.z=0;p.vz=-p.vz*0.35;p.vx*=0.6;p.vy*=0.6;}
      p.life-=dt/(p.puff?1300:p.dust?900:700);
    }
    this.particles=this.particles.filter(p=>p.life>0);
    this.rings=this.rings.filter(r=>now-r.at<420);this.kicks=this.kicks.filter(k=>now-k.at<k.ms);
  }
  // 命中：附近没有敌人（打空的地面）只溅火花和灰尘
  // 地面破坏（第四轮，用户：加入地面破坏效果）：贴在战斗背景上、人物和原版特效下面，约 4 秒后淡出
  scar(x,y,type,r=14,o={}){if(!SCARS_ON)return;   // 第六轮（用户：地面破坏不如原版）：关闭自画地面痕迹，只留原版抖屏
    const q={x,y,type,r,at:performance.now()+(o.delay??0),seed:Math.random()*100,life:o.life??4200,col:o.col};const L=(this.scars??=[]);
    if(L.some(p=>p.type===type&&Math.hypot(p.x-x,(p.y-y)*2)<r*0.6&&Math.abs(p.at-q.at)<600))return;L.push(q);if(L.length>80)L.shift();}
  groundLayer(state){
    if(!this.enabled||!this.inBattle||state.id!==this.sceneId||!(this.scars?.length||this.marks?.length||this.stuck?.length))return;
    const now=performance.now();this.scars=(this.scars??[]).filter(q=>now-q.at<q.life);
    const ctx=state.context,sc=state.high.width/state.native.width;ctx.save();ctx.setTransform(sc,0,0,sc,0,0);
    for(const q of this.scars)if(now>=q.at)drawScar(ctx,q,now);if(this.marks?.length)this.drawMarks(ctx,now);
    if(this.stuck?.length){swordAssets();const busy=this.cast?.key==='wanjian'&&this.active(now);
      for(const q of this.stuck){ctx.save();ctx.globalCompositeOperation='multiply';ctx.translate(q.gx,q.gy+1);ctx.scale(1,0.4);const gr=ctx.createRadialGradient(0,0,0,0,0,7);gr.addColorStop(0,'rgba(110,95,80,1)');gr.addColorStop(1,'rgba(255,255,255,1)');ctx.fillStyle=gr;ctx.beginPath();ctx.arc(0,0,7,0,Math.PI*2);ctx.fill();ctx.restore();
        if(!busy||now-q.at>600){ctx.save();ctx.beginPath();ctx.rect(q.gx-30,q.gy-80,60,80);ctx.clip();this.sword(ctx,{...q,a:1},[]);ctx.restore();}}}   // 剪掉地面以下：h 是剑的中心高度，取剑长的 1/4 → 只有剑尖约四分之一插进土里（用户 2026-12-16：别插这么深）
    ctx.restore();
  }
  impact(h,fx,now){
    if(h.big)this.scar(h.x,h.y,'crater',46,{life:5000});else if(h.ground&&this.cast?.key==='xiaoyao')this.scar(h.x,h.y,'crater',9);
    const near=[...this.enemies,...(this.prevEnemies??[])].some(([x,y])=>Math.abs(x-h.x)<34&&Math.abs(y-h.y)<24);
    const k=near||h.k>0.9?h.k:Math.min(h.k,0.25),{x,y}=h;this.stats.hits++;
    if(h.big){this.kick(4.6,650);   // 逍遥神剑巨剑砸地：重震 + 碎石尘土
      for(let i=0;i<40&&this.particles.length<400;i++){const an=Math.random()*Math.PI*2,v=40+Math.random()*120;this.particles.push({x:h.x,gy:h.y,z:4,vx:Math.cos(an)*v,vy:Math.sin(an)*v*0.4,vz:80+Math.random()*160,g:1,col:i%3?[150,115,75]:[255,230,170],w:i%3?2.8:1.4,rock:i%3?1:0,life:1.3});}}
    if(h.tpl&&this.cast?.key==='enh')this.elemHit(h);
    if(this.cast?.m?.plain){
      if(PLUS){const c=this.cast,T=TINT[h.tpl??c.m.tpl];   // 2026-12-16 打击感：镜头往命中点一推、画面顿一下；敌人按元素变色
        c.punch={x:h.x,y:h.y-14,at:now,k:Math.max(0.5,h.k)};this.freezeUntil=now+90+90*h.k;this.kick(1.2+1.6*h.k,220);
        if(T)(this.tints??=[]).push({x:h.x,y:h.y,at:now,T});}
      return;}   // 原版模式：只要 elemHit 里的小亮光和火花，不加地面光圈
    if(k<0.3){
      for(let i=0;i<(h.ground?4:3);i++){const a=Math.random()*Math.PI*2,v=20+Math.random()*40;this.particles.push({x,gy:y,z:2,vx:Math.cos(a)*v,vy:Math.sin(a)*v*0.5,vz:40+Math.random()*60,life:0.7,dust:h.ground&&i%2===0});}
      return;
    }
    const wj=this.cast?.key==='wanjian';   // 2026-12-16 万剑诀 36 把剑连着落地：不画白圈、火花减到三分之一，免得糊成一片
    if(!wj)this.rings.push({x:x+(Math.random()-0.5)*6,y:y+(Math.random()-0.5)*3,at:now,shake:fx.shake*Math.min(1.6,k),k});else this.kick(fx.shake*0.5,90);
    const n=wj?5:k>0.9?30:14;
    for(let i=0;i<n;i++){const a=Math.random()*Math.PI*2,v=(30+Math.random()*70)*(k>0.9?1.5:1);this.particles.push({x,gy:y,z:4+Math.random()*18,vx:Math.cos(a)*v,vy:Math.sin(a)*v*0.5,vz:60+Math.random()*110,life:1});}
    if(this.particles.length>600)this.particles.splice(0,this.particles.length-600);
  }
  // 敌人受击闪白（在原引擎这一帧画敌人时叠上）
  afterSprite(state,e,draw){
    if(PLUS&&this.enabled&&this.inBattle&&e.archive==='fire'&&state.id!==this.sceneId&&state.id!==this.screenId){if(!(this.cast?.key==='wanjian'&&e.chunk===21))this.markStamp(state,e);return;}
    if(this.enabled&&this.inBattle&&e.archive==='fire'&&this.cast?.m?.plain&&this.active()){if(GLOW)this.bloom(state,e,draw);if(PLUS)this.emit(e);}   // 2026-12-16 原版加强：没编排的招式
    if(PLUS&&this.enabled&&this.inBattle&&e.archive==='abc'&&state.id===this.sceneId&&this.tints?.length)this.tintEnemy(state,e,draw);
    if(this.enabled&&this.inBattle&&e.archive==='f'&&GODS[e.chunk]?.gold){this.goldBody(state,e,draw);return;}   // 酒神金身（用户第二轮）
    if(!this.enabled||!this.inBattle||e.archive!=='abc'||state.id!==this.sceneId||!this.rings.length)return;
    const now=performance.now(),fx=e.x+e.width/2,fy=e.y+e.height;
    let k=0;for(const r of this.rings){const age=now-r.at;if(age<90&&Math.abs(r.x-fx)<34&&Math.abs(r.y-fy)<24)k=Math.max(k,(1-age/90)*Math.min(1,r.k));}
    if(k<0.05)return;
    const sc=state.high.width/state.native.width,t=this.flashCanvas??=mk(1,1);
    t.width=Math.ceil(e.width*sc);t.height=Math.ceil(e.height*sc);
    const g=t.getContext('2d');g.setTransform(sc,0,0,sc,0,0);if(!draw(g))return;
    g.setTransform(1,0,0,1,0,0);g.globalCompositeOperation='source-in';g.fillStyle='#fff';g.fillRect(0,0,t.width,t.height);
    const ctx=state.context;ctx.save();ctx.globalCompositeOperation='lighter';ctx.globalAlpha=0.45*k;ctx.drawImage(t,e.x,e.y,e.width,e.height);ctx.restore();
  }
  // 2026-12-16 原版加强（用户："上次如果编排了的先不动了，没编排的，你看看怎么加强下"）：
  // 用同一帧原版特效图做两层模糊发光（窄的提亮、宽的光晕），以"加亮"叠在原图上；不另画任何形状。设计 pal-25d/docs/DESIGN_原版技能加强_2026-12-16.md
  afterRaw(state,e){if(PLUS&&this.enabled&&this.inBattle&&e.archive==='fire'&&state.id!==this.sceneId&&state.id!==this.screenId){if(!(this.cast?.key==='wanjian'&&e.chunk===21))this.markStamp(state,e);return;}if(PLUS&&this.enabled&&this.inBattle&&e.archive==='fire'&&this.cast?.m?.plain&&this.active())this.emit(e);}
  // 场地破坏：原版印记刚印到背景上——周围压暗（永久印在背景上）、落地一震、碎屑，记下来给 groundLayer 画余韵
  markStamp(state,e){
    if(!e.pixels)return;const now=performance.now(),tpl=MARK_TPL[e.chunk]??'earth',cx=e.x+e.width/2,cy=e.y+e.height*0.8;
    const ctx=state.context;ctx.save();ctx.globalCompositeOperation='multiply';ctx.translate(cx,cy);ctx.scale(1,0.5);
    const R=Math.max(e.width,e.height)*0.7,gr=ctx.createRadialGradient(0,0,0,0,0,R);gr.addColorStop(0,'rgba(150,135,118,1)');gr.addColorStop(0.6,'rgba(205,195,182,1)');gr.addColorStop(1,'rgba(255,255,255,1)');
    ctx.fillStyle=gr;ctx.beginPath();ctx.arc(0,0,R,0,Math.PI*2);ctx.fill();ctx.restore();
    const sil=mk(e.width,e.height);sil.getContext('2d').putImageData(new ImageData(rgbaPixels({width:e.width,height:e.height,pixels:e.pixels,alpha:e.alpha},this.p.reference),e.width,e.height),0,0);
    (this.marks??=[]).push({sil,x:e.x,y:e.y,w:e.width,h:e.height,tpl,at:now,seed:Math.random()*9});if(this.marks.length>14)this.marks.shift();
    this.kick(tpl==='earth'?5.2:tpl==='fire'?3.6:2.8,tpl==='earth'?560:380);if(this.cast)this.cast.flashAt=now;   // 2026-12-16 加强：重震、闪白
    for(let i=0;i<(tpl==='earth'?48:28);i++){const a=Math.random()*Math.PI*2,v=30+Math.random()*90;
      this.spawn(cx+(Math.random()-0.5)*e.width*0.5,cy,{z:2+Math.random()*8,vx:Math.cos(a)*v,vy:Math.sin(a)*v*0.35,vz:60+Math.random()*120,g:tpl==='fire'?-0.2:1,
        col:tpl==='fire'?[255,150+Math.random()*80|0,50]:tpl==='earth'?[130,100,70]:[225,235,255],w:tpl==='earth'?2+Math.random()*3.4:1.6,rock:tpl==='earth'||tpl==='slash'?1:0,glow:tpl==='fire'?1:0,life:1});}
    for(let i=0;i<(tpl==='earth'?10:6);i++)this.spawn(cx+(Math.random()-0.5)*e.width*0.8,cy,{puff:1,z:2,vx:(Math.random()-0.5)*30,vz:8+Math.random()*10,g:0,col:tpl==='fire'?[60,45,38]:[150,125,95],a:0.5,w:12+Math.random()*8,life:1,life0:1});
    this.stats.marks=(this.stats.marks??0)+1;
  }
  // 场地破坏余韵（每帧画在背景上、人物下面）：火＝印记里余烬明灭 6 秒；土＝扬尘 2.5 秒；剑和指劲＝寒光扫过一次
  drawMarks(ctx,now){
    this.marks=this.marks.filter(q=>now-q.at<(q.tpl==='fire'?7000:4500));
    for(const q of this.marks){const age=now-q.at;let col,a;
      if(q.tpl==='fire'){a=0.34*(1-age/7000)*(0.5+0.5*Math.sin(now/90+q.seed))*(0.6+0.4*Math.sin(now/37+q.seed*3));col='255,110,20';}   // 余烬：弱、明灭，不能盖成一片
      else if(q.tpl==='slash'||q.tpl==='sword'){a=age<700?0.85*(1-age/700):0.18*(1-age/4500)*(0.6+0.4*Math.sin(now/200+q.seed));col='225,240,255';}   // 寒光一闪后留一点余光
      else{a=age<500?0.5*(1-age/500):0;col='255,230,190';}
      if(a>0.02&&q.tpl==='fire'){ctx.save();ctx.globalCompositeOperation='lighter';ctx.globalAlpha=Math.min(1,a*1.6);ctx.drawImage(q.sil,q.x,q.y,q.w,q.h);ctx.restore();}   // 火：用印记自己的颜色提亮（不再整块填橙色）
      else if(a>0.02){const t=q.tint??=mk(q.w,q.h),g=t.getContext('2d');g.globalCompositeOperation='copy';g.drawImage(q.sil,0,0);g.globalCompositeOperation='source-in';g.fillStyle=`rgb(${col})`;g.fillRect(0,0,q.w,q.h);
        ctx.save();ctx.globalCompositeOperation='lighter';ctx.globalAlpha=Math.min(1,a);ctx.drawImage(t,q.x,q.y,q.w,q.h);ctx.restore();}
      const cx=q.x+q.w/2,cy=q.y+q.h*0.8;
      if(age<650){const k=age/650,r=q.w*(0.3+0.9*ease(k));ctx.save();ctx.translate(cx,cy);ctx.scale(1,0.36);ctx.strokeStyle=`rgba(${q.tpl==='fire'?'255,170,90':'210,190,155'},${0.6*(1-k)})`;ctx.lineWidth=3*(1-k)+0.6;ctx.beginPath();ctx.arc(0,0,r,0,Math.PI*2);ctx.stroke();ctx.restore();}   // 落地冲击环
      if(q.tpl==='fire'&&age<6000)for(let i=0;i<5;i++){const ph=((age/1700)+i/5)%1,sx=cx+(i-2)*q.w*0.16+Math.sin(ph*6+i)*3,sy=cy-ph*34,R=3+ph*9,a2=0.28*(1-ph)*(1-age/6000);   // 余烬冒烟
        const g2=ctx.createRadialGradient(sx,sy,0,sx,sy,R);g2.addColorStop(0,`rgba(55,45,40,${a2})`);g2.addColorStop(1,'rgba(55,45,40,0)');ctx.fillStyle=g2;ctx.fillRect(sx-R,sy-R,2*R,2*R);}
      if(q.tpl==='earth'&&age<4000){const k=age/4000,R=q.w*(0.4+0.5*k),gr=ctx.createRadialGradient(q.x+q.w/2,q.y+q.h*0.75-12*k,0,q.x+q.w/2,q.y+q.h*0.75-12*k,R);
        gr.addColorStop(0,`rgba(150,125,95,${0.5*(1-k)})`);gr.addColorStop(1,'rgba(150,125,95,0)');ctx.fillStyle=gr;ctx.fillRect(q.x-R,q.y-R,q.w+2*R,q.h+2*R);}
    }
  }
  // 元素粒子：每画一块原版特效，按元素从块里随机冒几颗（每块每帧最多 2 颗，总数有上限）
  emit(e){
    const c=this.cast,E=EMIT[c.m.tpl];if(!E||this.particles.length>560)return;   // 2026-12-16 第三版：用户"没看出来效果"，数量×3、颗粒×2
    const P=EMIT_PUFF[c.m.tpl],u=e.x+e.width*(0.2+0.6*Math.random());
    if(P)for(let j=0;j<2;j++)if(Math.random()<P.p)this.spawn(u,e.y+e.height,{puff:1,z:e.height*(P.zmin+0.5*Math.random()),vx:(Math.random()-0.5)*8,vy:0,vz:P.vz,g:0,col:P.col,a:Math.min(0.6,P.a*1.7),add:P.add,w:1.5*P.r*(0.7+0.6*Math.random()),life:1,life0:1});
    const n=Math.round((6+(Math.random()*3|0))*(E.mult??1));
    for(let i=0;i<n;i++){const z=e.height*(0.15+0.8*Math.random()),a=Math.random()*Math.PI*2,sp=E.sp*(0.4+Math.random()*0.6);
      this.spawn(e.x+e.width*(0.15+0.7*Math.random()),e.y+e.height,{z,vx:E.flat?(Math.random()<0.5?-1:1)*E.sp*(0.6+Math.random()*0.6):Math.cos(a)*sp,vy:Math.sin(a)*sp*0.3,
        vz:E.vz[0]+Math.random()*(E.vz[1]-E.vz[0]),g:E.g,col:E.col(),w:2*(E.w[0]+Math.random()*(E.w[1]-E.w[0])),life:E.life*(0.7+Math.random()*0.5),rock:E.rock&&Math.random()<E.rock?1:0,glow:E.glow&&Math.random()<E.glow?1:0});}
  }
  // 敌人中招变色：在原版敌人图上叠一层颜色（剪影），按元素持续一小会儿
  tintEnemy(state,e,draw){
    const now=performance.now(),fx=e.x+e.width/2,fy=e.y+e.height;
    this.tints=this.tints.filter(q=>now-q.at<q.T.ms);
    const q=this.tints.find(q=>Math.abs(q.x-fx)<34&&Math.abs(q.y-fy)<26);if(!q)return;
    const T=q.T,age=(now-q.at)/T.ms;let a=T.a*(age<0.15?age/0.15:1-Math.max(0,age-0.4)/0.6);if(T.flick)a*=0.65+0.35*Math.sin(now/38);if(a<0.03)return;
    const sc=state.high.width/state.native.width,t=this.tintCanvas??=mk(1,1);
    t.width=Math.ceil(e.width*sc);t.height=Math.ceil(e.height*sc);
    const g=t.getContext('2d');g.setTransform(sc,0,0,sc,0,0);if(!draw(g))return;
    g.setTransform(1,0,0,1,0,0);g.globalCompositeOperation='source-in';g.fillStyle=`rgb(${T.col.join(',')})`;g.fillRect(0,0,t.width,t.height);
    const ctx=state.context;ctx.save();ctx.globalCompositeOperation=T.op;ctx.globalAlpha=a;ctx.drawImage(t,e.x,e.y,e.width,e.height);ctx.restore();
  }
  bloom(state,e,draw){
    const sc=state.high.width/state.native.width,pad=Math.ceil(10*sc),w=Math.ceil(e.width*sc)+pad*2,h=Math.ceil(e.height*sc)+pad*2;
    const t=this.bloomSrc??=mk(1,1),b=this.bloomDst??=mk(1,1);
    if(t.width!==w||t.height!==h){t.width=b.width=w;t.height=b.height=h;}
    const g=t.getContext('2d');g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,w,h);g.setTransform(sc,0,0,sc,pad,pad);if(!draw(g))return;
    const P=Math.min(1,Math.max(0.15,this.cast.m.power??0.4)),k=0.32+0.3*P;
    const bg=b.getContext('2d'),ctx=state.context,x=e.x-pad/sc,y=e.y-pad/sc,W=w/sc,H=h/sc;
    ctx.save();ctx.globalCompositeOperation='lighter';
    bg.globalCompositeOperation='copy';bg.filter=`blur(${(2.2*sc).toFixed(1)}px)`;bg.drawImage(t,0,0);bg.filter='none';
    ctx.globalAlpha=k;ctx.drawImage(b,x,y,W,H);
    bg.filter=`blur(${(7*sc).toFixed(1)}px)`;bg.drawImage(t,0,0);bg.filter='none';
    ctx.globalAlpha=k*0.8;ctx.drawImage(b,x,y,W,H);
    ctx.restore();this.stats.bloom=(this.stats.bloom??0)+1;
  }
  goldBody(state,e,draw){
    const sc=state.high.width/state.native.width,t=this.goldCanvas??=mk(1,1);t.width=Math.ceil(e.width*sc);t.height=Math.ceil(e.height*sc);
    const g=t.getContext('2d');g.setTransform(sc,0,0,sc,0,0);if(!draw(g))return;g.setTransform(1,0,0,1,0,0);g.globalCompositeOperation='source-in';
    const gr=g.createLinearGradient(0,0,t.width,t.height);gr.addColorStop(0,'#fff2b0');gr.addColorStop(0.5,'#f0b840');gr.addColorStop(1,'#a8701a');g.fillStyle=gr;g.fillRect(0,0,t.width,t.height);
    const ctx=state.context;ctx.save();ctx.globalCompositeOperation='color';ctx.drawImage(t,e.x,e.y,e.width,e.height);ctx.globalCompositeOperation='lighter';ctx.globalAlpha=0.28;ctx.drawImage(t,e.x,e.y,e.width,e.height);ctx.restore();
  }
  // 原版天剑巨剑（逍遥神剑）：剑尖对准 (gx, gy-h)，按 25° 斜着、原大小画；砸落时带三道残影，白光阶段叠一层亮
  tianjian(out,q){
    const im=tjImgs()[q.frame];if(!im.complete||!im.naturalWidth)return;
    const [tx,ty]=TJ_TIP[q.frame],draw=(dx,dy,a,op='source-over')=>{out.save();out.globalAlpha=a;out.globalCompositeOperation=op;out.translate(q.gx+dx,q.gy-q.h+dy);out.rotate(TJ_ROT);out.drawImage(im,-tx,-ty);out.restore();};
    if(q.falling)for(let j=3;j>=1;j--)draw(j*6*0.47,-j*6*1.3,0.18*q.a/j,'lighter');
    draw(0,0,q.a);
    if(q.glow>0.3)draw(0,0,Math.min(0.6,(q.glow-0.3))*q.a,'lighter');
  }
  sword(out,q,trail){
    const len=swordLen(q),wid=len*SW.ar,x=q.gx,y=q.gy-q.h;
    const far=q.far||(persp(q.gy,Math.max(0,q.h))<0.95&&q.size<=1.05);
    out.save();out.translate(x,y);out.rotate(q.ang);out.scale(Math.max(0.12,Math.abs(q.spin)),1);
    // 2026-12-16 用户："万剑诀看着非常模糊"——剑缩回原版大小后，远处剑用的预模糊贴图、比剑大一圈的光晕、光晕残影把剑糊成一片。
    // 改为：一律用清晰贴图；小剑（size≤1.2）光晕只留约三分之一、贴着剑身；残影更淡更细。大巨剑照旧。
    const small=q.size<=1.2;
    out.globalAlpha=q.a*(far?0.9:1);out.imageSmoothingQuality='high';
    out.drawImage(SW.tex,-wid/2,-len/2,wid,len);
    out.globalCompositeOperation='lighter';out.globalAlpha=q.a*(small?Math.min(0.16,(q.glowK??0.45)*0.4):(q.glowK??(q.size>1.5?0.7:0.45)));
    if(small)out.drawImage(SW.glow,-wid*0.7,-len*0.58,wid*1.4,len*1.16);else out.drawImage(SW.glow,-wid,-len*0.75,wid*2,len*1.5);
    out.restore();
    for(const o of trail){
      const ql=swordLen(o);
      const sm=o.size<=1.2;out.save();out.globalCompositeOperation='lighter';out.globalAlpha=o.a*o.fade*(sm?0.1:0.24);
      out.translate(o.gx,o.gy-o.h);out.rotate(o.ang);if(sm)out.drawImage(SW.glow,-ql*SW.ar*0.6,-ql*0.55,ql*SW.ar*1.2,ql*1.1);else out.drawImage(SW.glow,-ql*SW.ar,-ql*0.6,ql*SW.ar*2,ql*1.2);out.restore();
    }
  }
  swordShadow(out,q){
    if(q.h<-1||q.a<=0||q.far||!q.size)return;
    const h=Math.max(0,q.h),len=swordLen(q),wid=len*SW.ar,vert=Math.abs(Math.cos(q.ang));
    out.save();out.globalAlpha=q.a*0.5/(1+h/45);
    out.translate(q.gx+h*SUN[0],q.gy+h*SUN[1]);out.rotate(lerp(q.ang,SUN_ANG,vert));
    const L2=len*lerp(1,SUN_LEN,vert);out.drawImage(SW.sil,-wid,-L2/2,wid*2,L2);out.restore();
  }
  beam(out,x,gy,k,color){
    const [r,g,b]=color;out.save();out.globalCompositeOperation='lighter';
    const gr=out.createLinearGradient(x-26,0,x+26,0);gr.addColorStop(0,'rgba(0,0,0,0)');gr.addColorStop(0.5,`rgba(${r},${g},${b},${0.42*k})`);gr.addColorStop(1,'rgba(0,0,0,0)');
    out.fillStyle=gr;out.fillRect(x-26,-20,52,gy+20);
    const g2=out.createLinearGradient(x-9,0,x+9,0);g2.addColorStop(0,'rgba(0,0,0,0)');g2.addColorStop(0.5,`rgba(255,255,255,${0.35*k})`);g2.addColorStop(1,'rgba(0,0,0,0)');
    out.fillStyle=g2;out.fillRect(x-9,-20,18,gy+20);out.restore();
    groundLight(out,x,gy,0,color,70,k);
  }
}
function groundLight(out,x,gy,h,color,radius,k){
  if(k<=0.01)return;
  const r=radius*(1+h/120),a=k/(1+h/70);
  out.save();out.globalCompositeOperation='lighter';out.translate(x,gy);out.scale(1,0.42);
  const g=out.createRadialGradient(0,0,0,0,0,r),[cr,cg,cb]=color;
  g.addColorStop(0,`rgba(${cr},${cg},${cb},${0.55*a})`);g.addColorStop(0.4,`rgba(${cr},${cg},${cb},${0.22*a})`);g.addColorStop(1,'rgba(0,0,0,0)');
  out.fillStyle=g;out.fillRect(-r,-r,r*2,r*2);out.restore();
}
