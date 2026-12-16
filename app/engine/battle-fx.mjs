// 李逍遥战斗演出：只改画面层，原引擎的回合、命中、时长、音效与帧号不动。
// 设计：pal-25d/docs/DESIGN_李逍遥战斗接入_2026-12-04.md；编排取自 pal-25d/proto/battle.mjs 的“立体重演”。
// 同步：原引擎每画一帧招式都会发来 fire:<特效号> 第 k 帧，演出时刻 = 本招第几帧 × 每帧时长，总时长与原版一致。
import {ENHANCED} from './battle-fx-moves.mjs';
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

// ---------- 编排：状态只由时刻 t 决定（t=0 为本招第一帧 fire） ----------
const PLANS={
  // 御剑术：一柄飞剑。离手升起 → 掠向镜头 → 绕到敌人四周 → 四次穿刺 → 飞回
  yujian(t,c){
    const [HX,HY]=c.hero,[ex,ey]=c.target,B=c.B??14,out={swords:[]};
    const W=[[HX+2,HY-2,20,0],[HX-30,HY+30,110,250],[ex-38,ey-22,34,520],[ex+40,ey+25,60,650],
      [ex,ey,B,700],[ex-45,ey-20,40,760],[ex-20,ey-28,60,820],
      [ex,ey,B,880],[ex-35,ey+30,30,940],[ex+10,ey+40,95,1020],
      [ex,ey,B,1080],[ex+40,ey-25,50,1140],[ex+5,ey,125,1200],
      [ex,ey+2,8,1265],[ex+30,ey+20,80,1340],[HX,HY-2,50,c.dur+320]];
    const last=W[W.length-1][3];if(t<0||t>last+150)return out;
    let i=0;while(i<W.length-2&&t>W[i+1][3])i++;
    const P=k=>W[Math.max(0,Math.min(W.length-1,k))];
    const u=clamp01((t-W[i][3])/(W[i+1][3]-W[i][3]));
    const cr=(q,ch)=>{const p0=P(i-1)[ch],p1=P(i)[ch],p2=P(i+1)[ch],p3=P(i+2)[ch];
      return 0.5*(2*p1+(-p0+p2)*q+(2*p0-5*p1+4*p2-p3)*q*q+(-p0+3*p1-3*p2+p3)*q*q*q);};
    const g=[0,1,2].map(ch=>cr(u,ch)),g2=[0,1,2].map(ch=>cr(Math.min(1,u+0.04),ch)),g0=[0,1,2].map(ch=>cr(Math.max(0,u-0.04),ch));
    const dx=g2[0]-g0[0],dy=(g2[1]-g2[2])-(g0[1]-g0[2]);
    const a=(t>last?1-(t-last)/150:1)*clamp01(t/80);
    out.swords.push({id:'fly',gx:g[0],gy:g[1],h:Math.max(0,g[2]),ang:Math.atan2(-dx,dy),spin:1,a,size:1.7,light:1,trail:8});
    return out;
  },
  // 万剑诀：剑冲天 → 敌阵上空浮现 6×6 剑阵（远排小）→ 第 16 帧起成片落下 → 地上留剑痕
  wanjian(t,c){
    const tS=16*c.ms,out={swords:[],scars:[]};
    if(t>=0&&t<260){const k=t/260;out.swords.push({id:'big',gx:c.hero[0]-4,gy:c.hero[1],h:lerp(40,320,k*k),ang:Math.PI,spin:1,a:clamp01(t/60)*(1-k*0.3),size:1.9,light:1});}
    if(t>=200)for(let i=0;i<36;i++){
      const s=wanjianSword(i,c,tS);if(t<s.app)continue;
      let h,a;
      if(t<s.F){h=s.h0+10*(1-ease((t-s.app)/220))+Math.sin(t/110+i)*1.2;a=ease((t-s.app)/180);}
      else if(t<s.L){const e=(t-s.F)/150;h=s.h0*(1-e*e);a=1;}
      else{h=-4;a=1-ease((t-s.L-300)/300);out.scars.push({x:s.gx,y:s.gy,i});if(a<=0)continue;}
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
    out.swords.push({id:'giant',gx:cx,gy:cy,h,ang:0,spin:1,a,size:XSZ,glowK:glow,trail:t>=XG.FALL&&t<XG.HIT?8:2,light:1});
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
  if(c.key==='enh'&&c.m.plain)return {z:1,cx:W320/2,cy:H200/2};   // 原版模式：镜头不动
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
const swordLen=s=>SW.L*SWORD_SCALE*s.size*persp(s.gy,Math.max(0,s.h));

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
    if(this.inBattle&&!packet.inBattle){this.cast=null;this.oShake=null;this.rings=[];this.particles=[];this.kicks=[];this.heroes=[];this.enemies=[];this.prevHeroes=null;this.prevEnemies=null;}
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
      if(god){if(!god.plain&&state.id===this.sceneId)this.godSeen(e.chunk,god,foot,e);}   // 第六轮：灵儿的召唤神回原版（不加降临）
      else if(sm){if(e.frame>=1&&e.frame<=sm.n-2&&state.id===this.sceneId)this.summonSeen(sm,e.frame,foot);}   // 出招期间精灵停在最后一帧，不再算召唤
      else if(state.id===this.sceneId){if(e.chunk===11)this.skyAt=performance.now();else this.heroes.push({foot,frame:e.frame});}
      return false;
    }
    if(e.archive==='data'&&e.chunk===10&&e.frame<15&&e.frame%3===0&&state.id===this.screenId&&this.lastKick!==this.packet){this.lastKick=this.packet;this.kick(0.8,120);return false;}
    if(e.archive!=='fire')return false;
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
    this.cast=c;this.stats.casts++;return c;
  }
  // 原版抖屏（video.c：奇数帧整屏上移 3 像素、偶数帧下移 3 像素）
  origShakeY(now){const o=this.oShake;if(!o||now<o.at||now>=o.until)return 0;return (Math.floor((now-o.at)/o.ms)&1)?-3:3;}
  summonSeen(sm,frame,foot){
    const now=performance.now();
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
    if(c.key==='god'){if(now-c.lastSeen>400){this.cast=null;return false;}return true;}
    if(c.i<0&&now-c.t0>2000){this.cast=null;return false;}   // 预估了召唤但没等到出招
    if(this.clock(now)>c.dur+Math.max(650+(c.m.post??0),(c.m.origShake??0)*c.ms+100)){this.cast=null;return false;}   // 有原版抖屏的招要等抖完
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
  spawn(x,y,o){if(this.particles.length<400)this.particles.push({x,gy:y,z:0,vx:0,vy:0,vz:0,life:1,...o});}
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
  }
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
      const sg=this.scene.getContext('2d');sg.globalCompositeOperation='copy';sg.drawImage(source.high,0,0);sg.globalCompositeOperation='source-over';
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
    if(!this.captured&&!tinted&&this.cast?.key==='god'&&this.p.battleFade){this.cast.lastSeen=performance.now();this.godOverlay(out);return;}   // 淡入期间不重画场景，神算一直在场
    if(!this.captured||tinted||!this.active()){this.captured=false;return;}
    this.compose(out);this.stats.composed++;
    if(!this.raf)this.raf=requestAnimationFrame(()=>this.tick(out));
  }
  godOverlay(out){
    const now=performance.now(),sc=out.canvas.width/W320;
    out.save();out.setTransform(sc,0,0,sc,0,0);out.imageSmoothingEnabled=true;drawGod(this,out,this.clock(now),this.cast,now,true);out.restore();this.stats.godOverlay=(this.stats.godOverlay??0)+1;
  }
  tick(out){
    this.raf=0;
    if(!this.captured||!this.active())return;
    this.compose(out);this.stats.rafComposed++;this.p.atb?.draw(out);   // 演出逐帧重画时身法条也要画（?atb=1）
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
    if(c.key==='god')drawGod(this,out,t,c,now);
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
    if(air.length){const mm=k=>air.reduce((a,q)=>a+q[k],0)/air.length;groundLight(out,mm('gx'),mm('gy'),mm('h'),fx.light,fx.r,Math.min(c.key==='jianshen'?0.5:0.9,air.length/8));}
    for(const r of this.rings){const age=now-r.at;if(age<160)groundLight(out,r.x,r.y,6,fx.spark,80*Math.max(0.6,r.k),(1-age/160)*Math.min(1,r.k));}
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
    for(const p of this.particles){
      out.save();out.globalCompositeOperation=p.dust||p.rock?'source-over':'lighter';
      out.strokeStyle=p.dust?`rgba(120,100,78,${0.55*p.life})`:p.col?`rgba(${p.col.join(',')},${Math.min(1,p.life)})`:`rgba(${fx.spark.join(',')},${p.life})`;out.lineWidth=p.w??(p.dust?1.6:0.8);out.lineCap='round';
      out.beginPath();out.moveTo(p.x,p.gy-p.z);out.lineTo(p.x-p.vx*0.025,p.gy-p.z+p.vz*0.025-p.vy*0.025);out.stroke();out.restore();
    }
    if(P.flash){out.fillStyle=`rgba(255,248,230,${0.45*P.flash})`;out.fillRect(-20,-20,360,240);}
    if(c.key==='enh'&&now-c.flashAt<150){out.fillStyle=`rgba(235,240,255,${0.32*(1-(now-c.flashAt)/150)})`;out.fillRect(-20,-20,360,240);}
    out.restore();
    out.save();out.setTransform(1,0,0,1,0,0);out.globalCompositeOperation='source-over';out.drawImage(this.ui,0,0,out.canvas.width,out.canvas.height);out.restore();
    for(const p of this.particles){
      p.x+=p.vx*dt/1000;p.gy+=p.vy*dt/1000;p.z+=p.vz*dt/1000;p.vz-=420*(p.g??1)*dt/1000;
      if(p.z<0){if(p.rock&&!p.landed){p.landed=1;for(let i=0;i<3&&this.particles.length<400;i++){const a=Math.random()*Math.PI*2;this.particles.push({x:p.x,gy:p.gy,z:1,vx:Math.cos(a)*25,vy:Math.sin(a)*12,vz:30,life:0.7,dust:true});}}p.z=0;p.vz=-p.vz*0.35;p.vx*=0.6;p.vy*=0.6;}
      p.life-=dt/(p.dust?900:700);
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
    if(!this.enabled||!this.inBattle||!this.scars?.length||state.id!==this.sceneId)return;
    const now=performance.now();this.scars=this.scars.filter(q=>now-q.at<q.life);
    const ctx=state.context,sc=state.high.width/state.native.width;ctx.save();ctx.setTransform(sc,0,0,sc,0,0);
    for(const q of this.scars)if(now>=q.at)drawScar(ctx,q,now);ctx.restore();
  }
  impact(h,fx,now){
    if(h.big)this.scar(h.x,h.y,'crater',46,{life:5000});else if(h.ground&&this.cast?.key==='xiaoyao')this.scar(h.x,h.y,'crater',9);
    const near=[...this.enemies,...(this.prevEnemies??[])].some(([x,y])=>Math.abs(x-h.x)<34&&Math.abs(y-h.y)<24);
    const k=near||h.k>0.9?h.k:Math.min(h.k,0.25),{x,y}=h;this.stats.hits++;
    if(h.big){this.kick(4.6,650);   // 逍遥神剑巨剑砸地：重震 + 碎石尘土
      for(let i=0;i<40&&this.particles.length<400;i++){const an=Math.random()*Math.PI*2,v=40+Math.random()*120;this.particles.push({x:h.x,gy:h.y,z:4,vx:Math.cos(an)*v,vy:Math.sin(an)*v*0.4,vz:80+Math.random()*160,g:1,col:i%3?[150,115,75]:[255,230,170],w:i%3?2.8:1.4,rock:i%3?1:0,life:1.3});}}
    if(h.tpl&&this.cast?.key==='enh')this.elemHit(h);
    if(this.cast?.m?.plain)return;   // 原版模式：只要 elemHit 里的小亮光和火花，不加地面光圈
    if(k<0.3){
      for(let i=0;i<(h.ground?4:3);i++){const a=Math.random()*Math.PI*2,v=20+Math.random()*40;this.particles.push({x,gy:y,z:2,vx:Math.cos(a)*v,vy:Math.sin(a)*v*0.5,vz:40+Math.random()*60,life:0.7,dust:h.ground&&i%2===0});}
      return;
    }
    this.rings.push({x:x+(Math.random()-0.5)*6,y:y+(Math.random()-0.5)*3,at:now,shake:fx.shake*Math.min(1.6,k),k});
    const n=k>0.9?30:14;
    for(let i=0;i<n;i++){const a=Math.random()*Math.PI*2,v=(30+Math.random()*70)*(k>0.9?1.5:1);this.particles.push({x,gy:y,z:4+Math.random()*18,vx:Math.cos(a)*v,vy:Math.sin(a)*v*0.5,vz:60+Math.random()*110,life:1});}
    if(this.particles.length>400)this.particles.splice(0,this.particles.length-400);
  }
  // 敌人受击闪白（在原引擎这一帧画敌人时叠上）
  afterSprite(state,e,draw){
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
  goldBody(state,e,draw){
    const sc=state.high.width/state.native.width,t=this.goldCanvas??=mk(1,1);t.width=Math.ceil(e.width*sc);t.height=Math.ceil(e.height*sc);
    const g=t.getContext('2d');g.setTransform(sc,0,0,sc,0,0);if(!draw(g))return;g.setTransform(1,0,0,1,0,0);g.globalCompositeOperation='source-in';
    const gr=g.createLinearGradient(0,0,t.width,t.height);gr.addColorStop(0,'#fff2b0');gr.addColorStop(0.5,'#f0b840');gr.addColorStop(1,'#a8701a');g.fillStyle=gr;g.fillRect(0,0,t.width,t.height);
    const ctx=state.context;ctx.save();ctx.globalCompositeOperation='color';ctx.drawImage(t,e.x,e.y,e.width,e.height);ctx.globalCompositeOperation='lighter';ctx.globalAlpha=0.28;ctx.drawImage(t,e.x,e.y,e.width,e.height);ctx.restore();
  }
  sword(out,q,trail){
    const len=swordLen(q),wid=len*SW.ar,x=q.gx,y=q.gy-q.h;
    const far=q.far||(persp(q.gy,Math.max(0,q.h))<0.95&&q.size<=1.05);
    out.save();out.translate(x,y);out.rotate(q.ang);out.scale(Math.max(0.12,Math.abs(q.spin)),1);
    out.globalAlpha=q.a*(far?0.8:1);
    out.drawImage(far?SW.blur:SW.tex,-wid/2,-len/2,wid,len);
    out.globalCompositeOperation='lighter';out.globalAlpha=q.a*(q.glowK??(q.size>1.5?0.7:0.45));
    out.drawImage(SW.glow,-wid,-len*0.75,wid*2,len*1.5);
    out.restore();
    for(const o of trail){
      const ql=swordLen(o);
      out.save();out.globalCompositeOperation='lighter';out.globalAlpha=o.a*o.fade*0.24;
      out.translate(o.gx,o.gy-o.h);out.rotate(o.ang);out.drawImage(SW.glow,-ql*SW.ar,-ql*0.6,ql*SW.ar*2,ql*1.2);out.restore();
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
