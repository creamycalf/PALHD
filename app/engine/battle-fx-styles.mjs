// 全部攻击演出的画法（2026-12-06）：投掷武器、灵符、蛊罐、钱串、鞭、剑气后裂、龙形剑气、虫群、花雨、合击汇聚、神降临，
// 以及元素模板加强版（乌云分叉雷、冰柱、火环火柱、龙卷风、地隆落石、金色神影）。只画画面，不碰原引擎。
// 设计：pal-25d/docs/DESIGN_全部攻击演出编排_2026-12-06.md
const ease=k=>k<0?0:k>1?1:k*k*(3-2*k);
const clamp01=k=>k<0?0:k>1?1:k;
const lerp=(a,b,k)=>a+(b-a)*k;
const rnd=(i,k=0)=>{const v=Math.sin(i*12.9898+k*78.233)*43758.5453;return v-Math.floor(v);};
const rgba=(c,a)=>`rgba(${c[0]|0},${c[1]|0},${c[2]|0},${Math.max(0,Math.min(1,a))})`;
const TAU=Math.PI*2;

// ---------- 小部件 ----------
function glow(out,x,y,r,col,a){if(a<=0.01||r<=0)return;out.save();out.globalCompositeOperation='lighter';const g=out.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,rgba(col,0.7*a));g.addColorStop(0.45,rgba(col,0.25*a));g.addColorStop(1,'rgba(0,0,0,0)');out.fillStyle=g;out.fillRect(x-r,y-r,r*2,r*2);out.restore();}
function ellipseGlow(out,x,y,r,col,a,sy=0.42){if(a<=0.01)return;out.save();out.translate(x,y);out.scale(1,sy);glow(out,0,0,r,col,a);out.restore();}
// 黄纸朱砂符：竖长条，红色符文；burn=从下往上烧掉的比例
function talisman(out,x,y,ang,s,a,gl,burn=0){
  if(a<=0)return;out.save();out.translate(x,y);out.rotate(ang);
  const w=5.2*s,h=13*s,b=clamp01(burn);
  if(gl>0)glow(out,0,0,h*1.25,[255,215,120],gl*a);
  out.globalAlpha=a;const top=-h/2,bot=h/2-h*b;
  if(bot>top){
    const g=out.createLinearGradient(0,top,0,bot);g.addColorStop(0,'#f6e08a');g.addColorStop(1,'#e6c25a');out.fillStyle=g;out.fillRect(-w/2,top,w,bot-top);
    out.save();out.beginPath();out.rect(-w/2,top,w,bot-top);out.clip();
    out.strokeStyle='#b3241b';out.lineWidth=0.75*s;out.lineCap='round';out.beginPath();
    out.moveTo(-w*0.32,-h*0.36);out.lineTo(w*0.32,-h*0.36);out.moveTo(0,-h*0.44);out.lineTo(0,h*0.36);
    out.moveTo(-w*0.3,-h*0.14);out.quadraticCurveTo(0,-h*0.02,w*0.3,-h*0.16);out.moveTo(-w*0.26,h*0.06);out.lineTo(w*0.26,h*0.2);out.moveTo(w*0.26,h*0.06);out.lineTo(-w*0.26,h*0.22);
    out.stroke();out.strokeStyle='rgba(160,40,25,0.7)';out.lineWidth=0.35*s;out.strokeRect(-w/2+0.5*s,top+0.5*s,w-s,bot-top-s);out.restore();
    if(b>0){out.globalCompositeOperation='lighter';out.strokeStyle='rgba(255,160,60,0.95)';out.lineWidth=1.1*s;out.beginPath();out.moveTo(-w/2,bot);for(let i=1;i<=4;i++)out.lineTo(-w/2+w*i/4,bot+(i%2?-0.8:0.4)*s);out.stroke();}
  }
  out.restore();
}
// 投掷武器（局部坐标：剑尖朝 +y，长 len）
function weapon(out,fx,kind,x,y,ang,len,tint,a){
  if(a<=0)return;out.save();out.translate(x,y);out.rotate(ang);out.globalAlpha=a;
  if(kind==='sword'){const S=fx.swordTex();const w=len*S.ar;out.drawImage(S.tex,-w/2,-len/2,w,len);
    if(tint){out.globalCompositeOperation='lighter';out.globalAlpha=a*0.4;const g=out.createLinearGradient(0,-len/2,0,len/2);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(0.5,rgba(tint,0.8));g.addColorStop(1,'rgba(0,0,0,0)');out.fillStyle=g;out.fillRect(-len*0.05,-len*0.25,len*0.1,len*0.7);}}
  else if(kind==='dao'){
    const L=len;out.fillStyle='#2b1d12';out.fillRect(-L*0.028,-L/2,L*0.056,L*0.27);                      // 柄
    if(tint){out.fillStyle=rgba(tint,1);out.beginPath();out.moveTo(0,-L/2);out.lineTo(-L*0.06,-L*0.62);out.lineTo(L*0.05,-L*0.6);out.fill();}   // 红缨/刀穗
    out.fillStyle='#c9a24a';out.beginPath();out.ellipse(0,-L*0.22,L*0.075,L*0.028,0,0,TAU);out.fill();       // 护手
    const g=out.createLinearGradient(-L*0.06,0,L*0.1,0);g.addColorStop(0,'#7c8792');g.addColorStop(0.5,'#e9eef3');g.addColorStop(1,'#9aa6b1');
    out.fillStyle=g;out.beginPath();out.moveTo(-L*0.04,-L*0.2);out.quadraticCurveTo(-L*0.075,L*0.22,L*0.05,L*0.5);
    out.quadraticCurveTo(L*0.11,L*0.1,L*0.055,-L*0.2);out.closePath();out.fill();
    out.strokeStyle='rgba(255,255,255,0.9)';out.lineWidth=Math.max(0.4,L*0.012);out.beginPath();out.moveTo(L*0.05,-L*0.18);out.quadraticCurveTo(L*0.1,L*0.1,L*0.05,L*0.48);out.stroke();}
  else{   // 杖
    const L=len,g=out.createLinearGradient(-L*0.03,0,L*0.03,0);g.addColorStop(0,'#3a2817');g.addColorStop(0.5,'#8a6440');g.addColorStop(1,'#2a1c10');
    out.fillStyle=g;out.fillRect(-L*0.026,-L*0.42,L*0.052,L*0.92);
    const c=tint??[200,200,180];out.fillStyle=rgba(c,1);out.beginPath();out.ellipse(0,-L*0.46,L*0.07,L*0.07,0,0,TAU);out.fill();
    out.strokeStyle=rgba(c,1);out.lineWidth=L*0.03;out.beginPath();out.arc(-L*0.06,-L*0.4,L*0.06,-1.2,1.4);out.stroke();out.beginPath();out.arc(L*0.06,-L*0.4,L*0.06,1.7,4.4);out.stroke();
    out.globalCompositeOperation='lighter';glow(out,0,-L*0.46,L*0.16,c,0.6*a);}
  out.restore();
}
function jarShape(out,kind,x,y,ang,s,col,a){
  out.save();out.translate(x,y);out.rotate(ang);out.globalAlpha=a;
  if(kind==='orb'){glow(out,0,0,7*s,col,0.9);out.fillStyle=rgba(col,1);out.beginPath();out.arc(0,0,2.6*s,0,TAU);out.fill();out.fillStyle='rgba(255,255,255,0.8)';out.beginPath();out.arc(-0.8*s,-0.8*s,0.9*s,0,TAU);out.fill();}
  else if(kind==='pouch'){out.fillStyle='#8a6a48';out.beginPath();out.ellipse(0,0.6*s,3*s,2.6*s,0,0,TAU);out.fill();out.fillStyle=rgba(col,1);out.fillRect(-1.2*s,-2.6*s,2.4*s,1.2*s);}
  else if(kind==='hive'){out.fillStyle='#b98a3a';for(let i=0;i<3;i++){out.beginPath();out.ellipse(0,(i-1)*1.6*s,(3.2-Math.abs(i-1)*0.8)*s,1*s,0,0,TAU);out.fill();}out.fillStyle='#3a2410';out.beginPath();out.arc(0,0.4*s,0.7*s,0,TAU);out.fill();}
  else{out.fillStyle='#6e4a2c';out.beginPath();out.ellipse(0,0.8*s,3*s,2.8*s,0,0,TAU);out.fill();out.fillStyle='#4a301c';out.fillRect(-1.4*s,-2.6*s,2.8*s,1.4*s);out.fillStyle=rgba(col,0.9);out.fillRect(-1.6*s,0,3.2*s,0.8*s);}
  out.restore();
}
function boltPath(out,x0,y0,x1,y1,seed,segs,jit){out.moveTo(x0,y0);for(let s=1;s<=segs;s++){const k=s/segs;out.lineTo(lerp(x0,x1,k)+(s<segs?(rnd(seed,s)-0.5)*jit:0),lerp(y0,y1,k));}}
function bolt(out,x0,y0,x1,y1,seed,col,a,w=1){
  out.save();out.globalCompositeOperation='lighter';out.lineJoin='round';
  for(const [lw,cc,al] of [[5*w,col,0.3],[1.6*w,[255,255,255],0.95]]){
    out.strokeStyle=rgba(cc,al*a);out.lineWidth=lw;out.beginPath();boltPath(out,x0,y0,x1,y1,seed,10,16*w);
    for(let b=0;b<2;b++){const k=0.3+rnd(seed,b+20)*0.4,bx=lerp(x0,x1,k)+(rnd(seed,b+30)-0.5)*10,by=lerp(y0,y1,k);   // 分叉
      boltPath(out,bx,by,bx+(rnd(seed,b+40)-0.5)*40,by+16+rnd(seed,b+50)*18,seed+b+7,4,8*w);}
    out.stroke();
  }
  out.restore();
}
function cloud(out,cx,cy,w,a,t){
  if(a<=0)return;out.save();
  for(let i=0;i<9;i++){const x=cx+(i/8-0.5)*w+Math.sin(t/900+i)*4,y=cy+Math.sin(i*1.7)*4,r=14+rnd(i,3)*12;
    const g=out.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,`rgba(28,30,48,${0.75*a})`);g.addColorStop(1,'rgba(20,22,40,0)');out.fillStyle=g;out.fillRect(x-r,y-r,r*2,r*2);}
  out.restore();
}
function silhouette(out,x,y,s,a,swing,col){   // 金色神影：头、肩、身、举刀的手臂
  if(a<=0)return;out.save();out.translate(x,y);out.scale(s,s);out.globalCompositeOperation='lighter';
  const f=rgba(col,0.45*a),e=rgba([255,250,230],0.7*a);
  glow(out,0,-38,46,col,0.55*a);out.fillStyle=f;
  out.beginPath();out.arc(0,-62,7,0,TAU);out.fill();
  out.beginPath();out.moveTo(-15,-52);out.quadraticCurveTo(0,-57,15,-52);out.lineTo(11,-24);out.lineTo(16,0);out.lineTo(-16,0);out.lineTo(-11,-24);out.closePath();out.fill();
  const arm=lerp(-2.4,0.6,swing);out.save();out.translate(12,-50);out.rotate(arm);out.fillStyle=f;out.fillRect(-2.5,0,5,18);
  out.strokeStyle=e;out.lineWidth=2.4;out.beginPath();out.moveTo(0,16);out.lineTo(0,58);out.stroke();out.strokeStyle=rgba(col,0.6*a);out.lineWidth=6;out.stroke();out.restore();
  out.strokeStyle=e;out.lineWidth=0.8;out.beginPath();out.arc(0,-62,7,0,TAU);out.stroke();
  out.restore();
}

// ---------- 公共：目标、手的位置 ----------
export function aimsOf(c){
  if(c._aims)return c._aims;
  const F=c.foes;let A;
  if(c.m.whole||c.m.st?.many)A=F;   // 乾坤一掷：数据不是全体型，但实际打全体
  else if(c.targets.length){const p=c.targets[0];A=[[...F].sort((a,b)=>Math.hypot(a[0]-p[0],a[1]-p[1])-Math.hypot(b[0]-p[0],b[1]-p[1]))[0]];}
  else return [F[Math.min(1,F.length-1)]];
  c._aims=A;return A;
}
const hand=c=>[c.hero[0]-8,c.hero[1]-30];
const body=f=>[f[0],f[1]-Math.max(12,(f[2]??40)*0.45)];
const arc=(p0,p1,k,hump)=>[lerp(p0[0],p1[0],k),lerp(p0[1],p1[1],k)-hump*Math.sin(Math.PI*clamp01(k))];

// 各风格的关键时刻（ms，t=0 为本招第一帧特效）
export function styleTimes(c){
  const d=c.dur,s=c.m.style;
  if(s==='weapon')return {imp:Math.max(200,Math.min(320,d*0.6))};
  if(s==='tianshi')return {pin:d*0.32,stick:d*0.58,boom:d*0.9};
  if(s==='jar')return {imp:Math.max(180,Math.min(280,d*0.4))};
  if(s==='fu')return {arr:Math.max(220,Math.min(330,d*0.4))};
  if(s==='coins')return {arr:Math.max(160,Math.min(280,d*0.55))};
  if(s==='whip')return {crack:Math.max(160,Math.min(260,d*0.55))};
  if(s==='qi')return {sweep:Math.min(220,d*0.35),split:Math.min(220,d*0.35)+170};
  if(s==='dragon')return {dive:d*0.55,hit:d*0.78};
  if(s==='coop')return {join:Math.max(200,d*0.5)};
  if(s==='swordwave')return {go:d*0.12,step:Math.max(140,d*0.16),fly:300};
  if(s==='gourd')return {rise:d*0.15,close:d*0.82};
  if(s==='sweep')return {charge:d*0.25,end:d*0.78};
  if(s==='hellfire')return {erupt:d*0.42};
  if(s==='gubomb')return {land:d*0.3,boom:d*0.68};
  if(s==='winegod')return {smash:Math.min(220,d*0.3)};
  return {};
}
// 风格自带的命中（原版帧被藏起来、或命中要跟编排对齐时）
export function styleHits(c){
  const T=styleTimes(c),A=aimsOf(c),s=c.m.style,tpl=c.m.tpl,H=[];
  const each=(t,k,o={})=>A.forEach((f,j)=>H.push({x:f[0],y:f[1],t:t+j*(o.gap??0),k,tpl,...o}));
  if(s==='weapon')each(T.imp,0.85);
  else if(s==='tianshi'){each(T.pin,0.6,{tpl:'slash'});each(T.boom,1,{boom:1});}
  else if(s==='jar')each(T.imp,0.7,{shatter:1});
  else if(s==='fu')each(T.arr+80,0.8,{gap:40});
  else if(s==='coins'){if(c.m.st?.many){for(let q=0;q<4;q++)each(T.arr+q*130,q===3?0.8:0.4,{tpl:'coin',gap:10});}else each(T.arr,0.55,{tpl:'coin',gap:70});}
  else if(s==='whip')each(T.crack,0.75);
  else if(s==='qi')each(T.split,0.85,{split:1,gap:35});
  else if(s==='dragon')each(T.hit,0.95,{gap:30});
  else if(s==='coop')each(T.join+60,1,{boom:1});
  else if(s==='swordwave'){for(let q=0;q<3;q++)each(T.go+q*T.step+T.fly,q===2?0.95:0.55,{tpl:'slash',gap:25});}
  else if(s==='gourd')each(T.close,0.6,{tpl:'talisman'});
  else if(s==='laser')laserShots(c).forEach(q=>{const f=A[q.j];H.push({x:f[0],y:f[1],t:q.t+30,k:q.last?0.85:0.45,tpl:'laser',col:q.col});});
  else if(s==='sweep'){const P=sweepPath(c);A.forEach(f=>H.push({x:f[0],y:f[1],t:T.charge+(T.end-T.charge)*P.frac(f)+30,k:0.55,tpl:'laser'}));}   // k<0.6：不闪白
  else if(s==='hellfire')each(T.erupt,1,{boom:1});
  else if(s==='gubomb')each(T.boom,1,{boom:1,big2:1});
  else if(s==='winegod')each(T.smash,0.9,{boom:1,gap:40});
  return H;
}
// 这些风格的原版帧全藏（由编排代替）；这些只在投掷物飞行时藏
export const HIDE_ALL=new Set(['weapon','tianshi','coins','gourd','hellfire','gubomb','swordwave']);   // 月如 laser/sweep 不藏：原版剑气照常显示，只叠激光质感
export const HIDE_UNTIL={jar:'imp',fu:'arr'};

// ---------- 每帧画法 ----------
export function drawStyle(fx,out,t,c,now){
  const s=c.m.style,st=c.m.st??{},T=styleTimes(c),A=aimsOf(c),col=c.m.color,H=hand(c);
  if(EXTRA[s])return EXTRA[s](fx,out,t,c,now,T,A,col,H,st);
  if(s==='weapon'){
    const len=40*(st.scale??1)*(st.kind==='staff'?1.2:1),spins=st.kind==='staff'?1.75:st.kind==='dao'?2.5:3;
    A.forEach((f,j)=>{
      const B=body(f),dx=B[0]-H[0],dy=B[1]-H[1],D=Math.hypot(dx,dy)||1,u=[dx/D,dy/D],aim=Math.atan2(-u[0],u[1]);
      const pos=tt=>{const k=clamp01(tt/T.imp),p=arc(H,B,k*k*0.3+k*0.7,st.kind==='dao'?26:16);return [p,aim+(1-k)*spins*TAU*(st.kind==='dao'?-1:1)];};
      if(t<T.imp){
        out.save();out.globalCompositeOperation='lighter';out.lineCap='round';   // 飞行光痕
        for(const [w,cc,al] of [[7,st.tint??[200,220,255],0.25],[2,[255,255,255],0.6]]){out.strokeStyle=rgba(cc,al*clamp01(t/60));out.lineWidth=w;out.beginPath();for(let g=0;g<=8;g++){const [q]=pos(Math.max(0,t-g*12));out[g?'lineTo':'moveTo'](q[0],q[1]);}out.stroke();}
        out.restore();
        for(let g=3;g>=1;g--){const [p,an]=pos(t-g*14);out.save();out.globalCompositeOperation='lighter';weapon(out,fx,st.kind,p[0],p[1],an,len,st.tint,0.25*(4-g)/3);out.restore();}
        const [p,an]=pos(t);weapon(out,fx,st.kind,p[0],p[1],an,len,st.tint,clamp01(t/60));
        ellipseGlow(out,p[0],f[1]+(p[1]-B[1])*0.2,10,[0,0,0],0);
      }else{
        const e=t-T.imp,tip=len*0.28,cx=B[0]-u[0]*(len/2-tip),cy=B[1]-u[1]*(len/2-tip);
        const wob=Math.sin(e/22)*0.16*Math.exp(-e/140),out1=clamp01((e-260)/260);
        const x=cx-u[0]*24*ease(out1),y=cy-u[1]*24*ease(out1)-18*Math.sin(Math.PI*out1);
        weapon(out,fx,st.kind,x,y,aim+wob+out1*1.4,len,st.tint,1-out1);
        if(e<200)glow(out,B[0],B[1],18,[255,250,230],(1-e/200)*0.8);
      }
    });
  }
  else if(s==='tianshi'){
    A.forEach((f,j)=>{
      const B=body(f),len=30,dx=B[0]-H[0],dy=B[1]-H[1],D=Math.hypot(dx,dy)||1,u=[dx/D,dy/D],aim=Math.atan2(-u[0],u[1]);
      const tipIn=len*0.32,pin=[B[0]-u[0]*(len/2-tipIn),B[1]-u[1]*(len/2-tipIn)],hilt=[pin[0]-u[0]*len*0.36,pin[1]-u[1]*len*0.36];
      const gone=t>T.boom+60;
      if(t<T.pin){const k=ease(t/T.pin),p=arc(H,pin,k,10);
        for(let g=3;g>=1;g--){const kk=ease((t-g*16)/T.pin),q=arc(H,pin,kk,10);out.save();out.globalCompositeOperation='lighter';weapon(out,fx,'sword',q[0],q[1],aim,len,[255,215,120],0.18*(4-g)/3);out.restore();}
        weapon(out,fx,'sword',p[0],p[1],aim,len,[255,215,120],clamp01(t/50));}
      else if(!gone){const e=t-T.pin;weapon(out,fx,'sword',pin[0],pin[1],aim+Math.sin(e/20)*0.1*Math.exp(-e/100),len,[255,215,120],1);
        if(e<160)glow(out,B[0],B[1],16,[255,240,210],(1-e/160)*0.7);}
      // 符：剑钉住后追上来，贴在剑柄上，符文越来越亮
      const tf=T.pin-60;
      if(t>tf&&!gone){
        const k=ease((t-tf)/(T.stick-tf)),p=arc([H[0]-4,H[1]-6],hilt,k,22),fl=k<1?Math.sin(t/40)*0.6:0,charge=clamp01((t-T.stick)/(T.boom-T.stick));
        talisman(out,p[0],p[1],(k<1?fl+(1-k)*3:aim*0.15),1.1,1,0.3+charge*1.2);
        if(charge>0){out.save();out.translate(B[0],f[1]);out.scale(1,0.4);out.rotate(t/180);out.globalCompositeOperation='lighter';out.strokeStyle=rgba([255,215,120],0.8*charge);out.lineWidth=1.2;
          const R=14+12*charge;out.beginPath();out.arc(0,0,R,0,TAU);out.stroke();out.beginPath();out.arc(0,0,R*0.65,0,TAU);out.stroke();
          for(let i=0;i<8;i++){const a=i*TAU/8;out.beginPath();out.moveTo(Math.cos(a)*R*0.65,Math.sin(a)*R*0.65);out.lineTo(Math.cos(a)*R,Math.sin(a)*R);out.stroke();}out.restore();}
      }
      if(t>=T.boom){const e=(t-T.boom)/420;if(e<1){glow(out,B[0],B[1],30+60*e,[255,200,110],(1-e));glow(out,B[0],B[1],14+20*e,[255,250,230],(1-e)*1.2);
        out.save();out.globalCompositeOperation='lighter';out.strokeStyle=rgba([255,220,150],0.9*(1-e));out.lineWidth=2.5*(1-e)+0.5;out.translate(B[0],f[1]);out.scale(1,0.4);out.beginPath();out.arc(0,0,10+70*e,0,TAU);out.stroke();out.restore();}}
    });
  }
  else if(s==='jar'){
    if(t<T.imp)A.slice(0,1).forEach(f=>{const k=t/T.imp,p=arc(H,body(f),k,40);jarShape(out,st.jar,p[0],p[1],t/70,2.4,col,1);glow(out,p[0],p[1],12,col,0.5);});
  }
  else if(s==='fu'){
    A.forEach((f,j)=>{
      const top=[f[0],f[1]-(f[2]??40)-8],dt=j*40,k=ease((t-dt)/T.arr);
      if(t<dt)return;
      const burn=clamp01((t-T.arr-dt-80)/220),p=arc([H[0],H[1]-4],top,k,30);
      if(burn<1)talisman(out,p[0]+(k<1?Math.sin(t/35+j)*3:0),p[1]+(k>=1?Math.sin(t/90)*1.2:0),k<1?Math.sin(t/45+j)*0.8:0,1.2,1,k>=1?0.6+0.8*Math.sin(t/40)**2:0.2,burn);
      if(burn>0&&burn<1)glow(out,p[0],p[1]+6*(1-burn),10,[255,170,80],0.8);
      const ring=clamp01((t-T.arr-dt)/250),fade=1-clamp01((t-c.dur)/400);
      if(ring>0){out.save();out.translate(f[0],f[1]);out.scale(1,0.4);out.rotate(-t/260);out.globalCompositeOperation='lighter';
        const R=12+16*ease(ring);out.strokeStyle=rgba(col,0.75*fade);out.lineWidth=1.3;out.beginPath();out.arc(0,0,R,0,TAU);out.stroke();
        out.strokeStyle=rgba([255,215,120],0.7*fade);out.beginPath();for(let i=0;i<5;i++){const a=i*TAU*2/5;out[i?'lineTo':'moveTo'](Math.cos(a)*R*0.8,Math.sin(a)*R*0.8);}out.closePath();out.stroke();out.restore();}
    });
  }
  else if(s==='swordwave'){   // 第六轮：逍遥合击——三道新月形剑气从人物处横扫向敌阵，越飞越大，命中后碎成光屑
    A.forEach((f,j)=>{const B=body(f);
      for(let q=0;q<3;q++){const t0=T.go+q*T.step+j*25,k=(t-t0)/T.fly;if(k<0||k>1.25)continue;
        const kk=Math.min(1,k),x=lerp(H[0]-4,B[0],ease(kk)),y=lerp(H[1]-6,B[1],ease(kk)),R=lerp(10,q===2?30:22,kk),al=k<=1?1:1-(k-1)/0.25;
        const ang=Math.atan2(B[1]-H[1],B[0]-H[0]);
        out.save();out.translate(x,y);out.rotate(ang);out.globalCompositeOperation='lighter';out.lineCap='round';
        for(const [w,cc,a2] of [[7,col,0.25],[3.2,col,0.6],[1.2,[255,255,255],0.95]]){out.strokeStyle=rgba(cc,a2*al);out.lineWidth=w*(q===2?1.3:1);out.beginPath();out.arc(-R*0.55,0,R,-1.05,1.05);out.stroke();}
        for(let r=1;r<=3;r++){out.strokeStyle=rgba(col,0.22*al*(1-r/4));out.lineWidth=2;out.beginPath();out.arc(-R*0.55-r*7,0,R*(1-r*0.08),-0.9,0.9);out.stroke();}
        out.restore();glow(out,x,y,R*0.7,col,0.35*al);}
    });
  }
  else if(s==='coins'){   // 第二轮：铜钱更大、金色拖尾；乾坤一掷（many）从天上砸下金钱雨
    const coin=(x,y,r,spin,al)=>{out.save();out.globalAlpha=al;out.translate(x,y);out.scale(Math.max(0.15,Math.abs(spin)),1);
      out.fillStyle='#f0c858';out.beginPath();out.arc(0,0,r,0,TAU);out.fill();out.strokeStyle='#9a7424';out.lineWidth=0.8;out.stroke();
      out.strokeStyle='#fff0b0';out.lineWidth=0.5;out.beginPath();out.arc(0,0,r*0.72,0,TAU);out.stroke();out.fillStyle='#5a3c10';out.fillRect(-r*0.28,-r*0.28,r*0.56,r*0.56);out.restore();};
    const n=st.many?22:3;   // 第六轮：铜钱镖只投几枚；乾坤一掷成片平射（像万箭齐发）
    A.forEach((f,j)=>{const B=body(f);
      for(let i=0;i<n;i++){const t0=st.many?i*26+rnd(i,j+11)*40+j*10:i*70+j*30,k=clamp01((t-t0)/T.arr);if(t<t0||k>=1&&t>t0+T.arr+160)continue;
        const tgt=[B[0]+(rnd(i,j)-0.5)*14,B[1]+(rnd(i,j+3)-0.5)*12];
        const S0=[H[0]+(rnd(i,j+5)-0.5)*10,H[1]+(rnd(i,j+7)-0.5)*44];
        const P=kk=>st.many?arc(S0,tgt,kk,6+rnd(i,j+8)*8):arc(H,tgt,kk,10+i*3);
        const p=P(k),spin=Math.cos(t/16+i);
        if(k<1){out.save();out.globalCompositeOperation='lighter';out.lineCap='round';for(let q=1;q<=5;q++){const a=P(Math.max(0,k-q*0.05)),b=P(Math.max(0,k-(q-1)*0.05));out.strokeStyle=rgba([255,200,90],0.5*(1-q/6));out.lineWidth=3.6-q*0.5;out.beginPath();out.moveTo(a[0],a[1]);out.lineTo(b[0],b[1]);out.stroke();}out.restore();
          glow(out,p[0],p[1],st.many?11:8,[255,210,110],st.many?0.7:0.5);coin(p[0],p[1],st.many?5.6:5.2,spin,1);}
        else{const e=(t-t0-T.arr)/160;glow(out,p[0],p[1],10+12*e,[255,250,220],1-e);
          out.save();out.globalCompositeOperation='lighter';out.strokeStyle=rgba([255,235,170],1-e);out.lineWidth=1;for(let q=0;q<5;q++){const a=q*TAU/5+i;out.beginPath();out.moveTo(p[0]+Math.cos(a)*4,p[1]+Math.sin(a)*4);out.lineTo(p[0]+Math.cos(a)*(8+12*e),p[1]+Math.sin(a)*(8+12*e));out.stroke();}out.restore();
          if(st.many)coin(p[0]+(rnd(i,j+9)-0.5)*20*e,p[1]+8*e,5,spin,1-e);}
      }});
  }
  else if(s==='whip'){
    A.slice(0,1).forEach(f=>{const B=body(f),ext=ease(t/T.crack),ret=ease((t-T.crack-120)/200),L=ext*(1-ret);
      if(L<=0.01)return;
      out.save();out.lineCap='round';
      for(const [w,cc,al] of [[2.4,[60,40,25],1],[1,st.color??col,0.9]]){out.strokeStyle=rgba(cc,al);out.lineWidth=w;out.beginPath();out.moveTo(H[0],H[1]);
        for(let i=1;i<=16;i++){const k=i/16*L,x=lerp(H[0],B[0],k),y=lerp(H[1],B[1],k)-Math.sin(k*Math.PI)*22*(1-ext*0.6)+Math.sin(k*9-t/30)*5*(1-k)*(1-ext*0.5);out.lineTo(x,y);}
        out.stroke();}
      out.restore();
      if(t>=T.crack&&t<T.crack+160){const e=(t-T.crack)/160;glow(out,B[0],B[1],12+10*e,[255,240,200],1-e);
        out.save();out.globalCompositeOperation='lighter';out.strokeStyle=rgba([255,250,220],1-e);out.lineWidth=1;for(let i=0;i<6;i++){const a=i*TAU/6+0.3;out.beginPath();out.moveTo(B[0]+Math.cos(a)*4,B[1]+Math.sin(a)*4);out.lineTo(B[0]+Math.cos(a)*(8+12*e),B[1]+Math.sin(a)*(8+12*e));out.stroke();}out.restore();}
    });
  }
  else if(s==='qi'){   // 一道长剑光划过 → 停一拍 → 每个敌人身上裂开亮缝
    const xs=A.map(f=>f[0]),ys=A.map(f=>body(f)[1]),x0=Math.min(...xs)-50,x1=Math.max(...xs)+40,yc=ys.reduce((a,b)=>a+b,0)/ys.length;
    const k=clamp01(t/T.sweep),fade=1-clamp01((t-T.sweep)/160);
    if(k>0&&fade>0){out.save();out.globalCompositeOperation='lighter';out.lineCap='round';const xe=lerp(x1+30,x0,ease(k)),xs0=Math.min(x1+30,xe+120);
      for(const [w,cc,a] of [[7,col,0.35],[2,[255,255,255],0.95]]){out.strokeStyle=rgba(cc,a*fade);out.lineWidth=w;out.beginPath();out.moveTo(xs0,yc-14);out.lineTo(xe,yc+10);out.stroke();}out.restore();}
    A.forEach((f,j)=>{const B=body(f),e=(t-T.split-j*35)/360;if(e<0||e>1)return;const open=ease(e*3),a=1-ease((e-0.5)*2);
      out.save();out.translate(B[0],B[1]);out.rotate(-0.45);out.globalCompositeOperation='lighter';
      for(const [w,cc,al] of [[3+5*open,col,0.45],[1+1.5*open,[255,255,255],1]]){out.strokeStyle=rgba(cc,al*a);out.lineWidth=w;out.beginPath();out.moveTo(-18-8*open,0);out.lineTo(18+8*open,0);out.stroke();}
      out.restore();});
  }
  else if(s==='dragon'){   // 龙形剑气：在敌阵上空绕一圈 → 俯冲
    const F=A,cx=F.reduce((a,f)=>a+f[0],0)/F.length,cy=F.reduce((a,f)=>a+f[1],0)/F.length;
    const head=tt=>{if(tt<0)return null;if(tt<T.dive){const k=tt/T.dive,a=Math.PI*0.9+k*TAU*1.1;return [cx+Math.cos(a)*70,cy-48+Math.sin(a)*20-(1-k)*10];}
      const k=ease((tt-T.dive)/(T.hit-T.dive)),a=Math.PI*0.9+TAU*1.1,s=[cx+Math.cos(a)*70,cy-48+Math.sin(a)*20];return [lerp(s[0],cx,k),lerp(s[1],cy-6,k)];};
    const fade=1-clamp01((t-T.hit-80)/220);if(fade<=0)return;
    const pts=[];for(let i=0;i<22;i++){const p=head(t-i*16);if(p)pts.push(p);}
    if(pts.length>1){out.save();out.globalCompositeOperation='lighter';out.lineCap='round';out.lineJoin='round';
      for(let i=pts.length-1;i>0;i--){const w=(1-i/pts.length);out.strokeStyle=rgba(col,0.35*fade*w);out.lineWidth=9*w+2;out.beginPath();out.moveTo(...pts[i]);out.lineTo(...pts[i-1]);out.stroke();
        out.strokeStyle=rgba([255,255,255],0.85*fade*w);out.lineWidth=2.2*w+0.4;out.stroke();
        if(i%3===0){const dx=pts[i-1][0]-pts[i][0],dy=pts[i-1][1]-pts[i][1],n=Math.hypot(dx,dy)||1;out.strokeStyle=rgba(col,0.5*fade*w);out.lineWidth=1;out.beginPath();out.moveTo(pts[i][0],pts[i][1]);out.lineTo(pts[i][0]-dy/n*6*w,pts[i][1]+dx/n*6*w);out.stroke();}}   // 鳍
      const h0=pts[0],h1=pts[1],ang=Math.atan2(h0[1]-h1[1],h0[0]-h1[0]);
      out.translate(h0[0],h0[1]);out.rotate(ang);glow(out,0,0,12,col,fade);out.strokeStyle=rgba([255,255,255],fade);out.lineWidth=1.2;
      out.beginPath();out.moveTo(-2,-2);out.lineTo(-9,-7);out.moveTo(-2,2);out.lineTo(-9,7);out.moveTo(4,0);out.lineTo(-1,-3);out.lineTo(-1,3);out.closePath();out.stroke();out.restore();}
  }
  else if(s==='swarm'){
    const n=st.ants?40:30;A.forEach((f,j)=>{for(let i=0;i<n/A.length+6;i++){const id=i+j*50,k=clamp01((t-i*10)/500),e=ease(k);
      const ox=Math.sin(t/80+id*1.7)*(8+rnd(id)*12),oy=st.ants?Math.cos(t/60+id)*3:Math.cos(t/70+id*2.3)*(6+rnd(id,1)*8);
      const x=lerp(H[0],f[0],e)+ox,y=lerp(st.ants?c.hero[1]:H[1],st.ants?f[1]:f[1]-16,e)+oy;out.fillStyle=st.ants?'#1a120a':'#20301a';out.fillRect(x-0.8,y-0.6,1.6,1.2);}
      ellipseGlow(out,f[0],f[1]-6,34,col,0.35*clamp01(t/300));
      for(let q=0;q<4;q++){const x=f[0]+Math.sin(t/400+q*2+j)*14,y=f[1]-10-q*5+Math.cos(t/500+q)*3;glow(out,x,y,14,[90,150,70],0.18*clamp01(t/300));}});
  }
  else if(s==='petals'){
    for(let i=0;i<90;i++){const sp=40+rnd(i,2)*40,x=(rnd(i)*360-20+t/1000*sp*0.6+Math.sin(t/300+i)*12)%360-10,y=((rnd(i,1)*220+t/1000*sp)%240)-20;
      out.save();out.translate(x,y);out.rotate(t/200+i);out.scale(1,Math.abs(Math.sin(t/150+i))+0.2);out.fillStyle=rgba(i%3?[255,180,210]:[255,230,240],0.85*clamp01(t/250)*(1-clamp01((t-c.dur)/400)));
      out.beginPath();out.ellipse(0,0,2.2,1.2,0,0,TAU);out.fill();out.restore();}
  }
  else if(s==='coop'){   // 全队脚下亮起，光线汇到敌人上空成一颗光球，再砸下去
    const F=A,cx=F.reduce((a,f)=>a+f[0],0)/F.length,cy=F.reduce((a,f)=>a+f[1],0)/F.length,P=[cx+18,cy-58];
    const hs=fx.partyFeet(),k=clamp01(t/T.join),drop=clamp01((t-T.join)/60);
    hs.forEach((h,i)=>{ellipseGlow(out,h[0],h[1],22,col,0.8*(1-drop));
      out.save();out.globalCompositeOperation='lighter';out.lineCap='round';const q=[lerp(h[0],P[0],ease(k)),lerp(h[1]-20,P[1],ease(k))];
      for(const [w,cc,a] of [[5,col,0.35],[1.4,[255,255,255],0.9]]){out.strokeStyle=rgba(cc,a*(1-drop));out.lineWidth=w;out.beginPath();out.moveTo(h[0],h[1]-20);out.quadraticCurveTo((h[0]+P[0])/2,Math.min(h[1],P[1])-40,q[0],q[1]);out.stroke();}out.restore();});
    if(drop<1){const r=4+14*ease(k);glow(out,P[0],P[1],r*2.4,col,0.9);glow(out,P[0],P[1],r,[255,255,255],1);}
    else{const e=clamp01((t-T.join-60)/80);if(e<1){const p=[lerp(P[0],cx,e),lerp(P[1],cy-10,e)];glow(out,p[0],p[1],20,[255,255,255],1);}}
  }
}
// 暗场：合击、天师符蓄力、神降临
export function styleDim(c,t){
  const s=c.m.style,T=styleTimes(c);
  if(s==='coop')return 0.35*clamp01(t/150)*(1-clamp01((t-T.join-200)/400));
  if(s==='tianshi')return 0.22*clamp01((t-T.stick)/200)*(1-clamp01((t-T.boom-100)/300));
  if(s==='laser')return 0.1*clamp01(t/120)*(1-clamp01((t-c.dur)/300));
  if(s==='sweep')return 0.1*clamp01(t/150)*(1-clamp01((t-c.dur)/300));
  if(s==='gubomb')return 0.3*clamp01((t-T.land)/300)*(1-clamp01((t-T.boom-200)/300));
  if(s==='gourd')return 0.25*clamp01(t/200)*(1-clamp01((t-c.dur)/300));
  if(c.m.god)return 0.3*(1-clamp01((t-c.dur)/400));
  return 0;
}

// ---------- 神降临（召唤精灵在场时） ----------
export function drawGod(fx,out,t,c,now,overlay=false){
  const g=c.m.god,col=g.color,[x,y]=c.godFoot??[150,120],a=clamp01(t/250)*(1-clamp01((now-c.lastSeen)/300));
  out.fillStyle=`rgba(6,8,22,${(overlay?0.15:0.35)*a})`;   // 叠在淡入画面上时神也在底下，压暗轻一点out.fillRect(-20,-20,360,240);
  fx.beamAt(out,x,y,0.8*a*(0.8+0.2*Math.sin(t/80)),col);
  out.save();out.translate(x,y);out.scale(1,0.38);out.rotate(t/500);out.globalCompositeOperation='lighter';   // 脚下法阵
  for(const [R,w] of [[44,1.6],[32,1],[20,1]]){out.strokeStyle=rgba(col,0.75*a);out.lineWidth=w;out.beginPath();out.arc(0,0,R*ease(t/350),0,TAU);out.stroke();}
  for(let i=0;i<12;i++){const an=i*TAU/12;out.beginPath();out.moveTo(Math.cos(an)*32,Math.sin(an)*32);out.lineTo(Math.cos(an)*44,Math.sin(an)*44);out.stroke();}
  out.restore();
  glow(out,x,y-50,70,col,0.45*a);
  const sp=o=>fx.spawn(x+(Math.random()-0.5)*70,y,o);
  if(g.tpl==='thunder'&&Math.random()<0.12*a){c.bolts?.push?.({x:x+(Math.random()-0.5)*80,y:y-10,at:now,seed:Math.random()*100});}
  if(g.tpl==='fire'&&Math.random()<0.7*a)sp({z:Math.random()*30,vz:40+Math.random()*40,g:-0.1,col:[255,170,80],w:1.4,life:0.9});
  if(g.tpl==='ice'&&Math.random()<0.9*a)fx.spawn(Math.random()*340-10,Math.random()*60,{z:120,vx:-20,vz:-30,g:0.05,col:[230,245,255],w:1.4,life:1.4});
  if(g.tpl==='wind'&&Math.random()<0.6*a)sp({z:Math.random()*40,vx:(Math.random()-0.5)*90,vz:50,g:0.05,col:[120,170,80],w:1.6,life:0.8});
  if(g.tpl==='earth'&&Math.random()<0.3*a){sp({z:2,vz:60,g:1,col:[150,115,75],w:2.2,rock:1,life:1});if(Math.random()<0.2)fx.kick(0.8,120);}
  if((g.tpl==='holy'||g.tpl==='wine')&&Math.random()<0.6*a)sp({z:Math.random()*20,vz:50+Math.random()*30,g:-0.05,col:g.tpl==='wine'?[255,200,120]:[255,235,170],w:1.2,life:1});
  for(const b of c.bolts??[]){const e=(now-b.at)/200;if(e<1)bolt(out,b.x+(rnd(b.seed)-0.5)*30,-10,b.x,b.y,b.seed,col,1-e,0.8);}
  if(false&&g.drink&&c.godBox){   // 第六轮（用户：酒神为啥要出个葫芦）：不再画酒葫芦   // 酒神喝酒：手边酒葫芦倾斜，酒流成弧倒进嘴里
    const B=c.godBox,hand=[B.x+B.w*0.74,B.y+B.h*0.34],mouth=[B.x+B.w*0.5,B.y+B.h*0.17],k=clamp01((t-150)/250),pour=clamp01((t-400)/200)*(1-clamp01((t-1400)/250));
    gourdShape(out,hand[0],hand[1],lerp(0.3,-2.2,ease(k)),0.75,clamp01(t/200),0);
    const J=[hand[0]-Math.sin(-2.2*ease(k))*-14,hand[1]-Math.cos(2.2*ease(k))*14];
    if(pour>0){out.save();out.lineCap='round';for(const [w,cc,al] of [[3,[200,120,30],0.8],[1.2,[255,220,140],1]]){out.strokeStyle=rgba(cc,al*pour);out.lineWidth=w;out.beginPath();out.moveTo(J[0],J[1]);out.quadraticCurveTo((J[0]+mouth[0])/2,Math.min(J[1],mouth[1])-10,mouth[0],mouth[1]);out.stroke();}out.restore();
      glow(out,mouth[0],mouth[1],8,[255,210,120],0.6*pour);if(Math.random()<0.5*pour)fx.spawn(mouth[0],mouth[1]+40,{z:40,vx:(Math.random()-0.5)*30,vz:10,g:1,col:[255,200,110],w:1.4,life:0.6});}
  }
  if(c.bolts)c.bolts=c.bolts.filter(b=>now-b.at<200);
}

// ---------- 元素模板（加强版）：灵儿法术、灵符、蛊、神出招都用 ----------
export function drawElem(fx,out,t,c,now){
  const m=c.m,col=m.color,P=m.power,G=m.god?1.6:1,T=c.targets.length?c.targets:aimsOf(c).map(([x,y])=>[x,y]);
  const t0=m.fireDelay*c.ms+(m.style&&HIDE_UNTIL[m.style]?styleTimes(c)[HIDE_UNTIL[m.style]]:0),env=clamp01((t-t0+150)/200)*(1-clamp01((t-c.dur)/400));
  if(m.plain||env<=0||m.style==='hellfire'||m.style==='gubomb')return;   // plain：原版模式不加环境层   // 这两招自带完整画面；通用火层会跟着被藏的原版帧位置乱冒火
  const spawn=(x,y,o)=>fx.spawn(x,y,o);
  if(m.tpl==='thunder'){   // 乌云压顶
    out.fillStyle=`rgba(5,8,25,${0.3*env})`;out.fillRect(-20,-20,360,240);
    const xs=T.map(q=>q[0]);cloud(out,(Math.min(...xs)+Math.max(...xs))/2,14,Math.max(...xs)-Math.min(...xs)+140*G,env,t);
  }
  if(m.tpl==='wine'){out.fillStyle=`rgba(40,20,0,${0.18*env})`;out.fillRect(-20,-20,360,240);}
  T.forEach(([x,y],i)=>{
    // 第三轮（用户：五灵自画贴图太假）：风冰火土不再画火柱、冰晶、龙卷、石笋，原版特效照常，只加地面微光和粒子
    if(m.tpl==='fire'){ellipseGlow(out,x,y,(40+30*P)*G,[255,120,50],env*(0.4+0.15*Math.sin(t/45+i*2)));
      if(Math.random()<0.6*env)spawn(x+(Math.random()-0.5)*30*G,y,{z:Math.random()*30,vz:35+Math.random()*55,vx:(Math.random()-0.5)*20,g:-0.12,col:[255,170+Math.random()*60|0,80],w:1.3,life:1});}
    else if(m.tpl==='ice'){ellipseGlow(out,x,y,(40+28*P)*G,[180,225,255],env*0.4);
      if(Math.random()<0.6*env)spawn(x+(Math.random()-0.5)*36*G,y,{z:20+Math.random()*50,vz:-10,vx:(Math.random()-0.5)*15,g:0.05,col:[225,245,255],w:1.3,life:1.1});
      if(m.god&&Math.random()<0.9)spawn(Math.random()*340-10,Math.random()*40,{z:100,vx:-40,vz:-40,g:0.03,col:[235,248,255],w:1.4,life:1.3});}
    else if(m.tpl==='poison'){ellipseGlow(out,x,y,(45+30*P)*G,[110,220,100],env*(0.45+0.2*Math.sin(t/90+i)));if(Math.random()<0.4*env)spawn(x+(Math.random()-0.5)*26,y,{z:Math.random()*10,vz:15+Math.random()*20,g:-0.06,col:[150,240,120],w:1.8,life:0.8});}
    else if(m.tpl==='wind'){ellipseGlow(out,x,y,36*G,[200,235,215],env*0.3);
      if(Math.random()<0.7*env){const a=Math.random()*TAU;spawn(x+Math.cos(a)*20*G,y+Math.sin(a)*6,{z:5+Math.random()*30,vx:-Math.sin(a)*60,vy:Math.cos(a)*20,vz:30+Math.random()*40,g:0.15,col:Math.random()<0.5?[150,190,90]:[225,245,235],w:1.3,life:0.8});}}
    else if(m.tpl==='talisman'){out.save();out.globalCompositeOperation='lighter';out.translate(x,y);out.scale(1,0.4);out.rotate(t/400);
      const R=16+10*P;out.strokeStyle=rgba(col,0.6*env);out.lineWidth=1.3;out.beginPath();out.arc(0,0,R,0,TAU);out.stroke();out.beginPath();out.arc(0,0,R*0.62,0,TAU);out.stroke();
      for(let k=0;k<8;k++){const a=k*Math.PI/4;out.beginPath();out.moveTo(Math.cos(a)*R*0.62,Math.sin(a)*R*0.62);out.lineTo(Math.cos(a)*R,Math.sin(a)*R);out.stroke();}out.restore();}
    else if(m.tpl==='sky'){ellipseGlow(out,x,y,(50+30*P)*G,[255,220,150],env*0.45);}
    else if(m.tpl==='wine'){for(let b=0;b<3;b++){const k=((t/700+b/3+i*0.2)%1);glow(out,x+Math.sin(b*2+t/300)*14,y-8-k*40,8,[255,200,120],0.5*env*(1-k));}}
    else if(m.tpl==='earth'){ellipseGlow(out,x,y,(40+30*P)*G,[200,160,110],env*0.3);if(Math.random()<0.35*env)spawn(x+(Math.random()-0.5)*40*G,y,{z:2,vx:(Math.random()-0.5)*30,vz:20+Math.random()*30,g:0.6,col:[150,120,85],w:1.6,rock:1,life:0.8});}
    else if(m.tpl==='holy'||m.tpl==='thunder')ellipseGlow(out,x,y,(40+30*P)*G,col,env*0.3);
  });
  if(m.tpl==='bees'){
    const cx=T.reduce((a,q)=>a+q[0],0)/T.length,cy=T.reduce((a,q)=>a+q[1],0)/T.length,n=36;
    for(let i=0;i<n;i++){const k=clamp01((t-t0-i*12)/600),e=ease(k),tg=T[i%T.length];
      const ox=Math.sin(t/90+i*1.7)*(10+rnd(i)*14),oy=Math.cos(t/70+i*2.3)*(6+rnd(i,1)*8);
      const x=lerp(c.hero[0],lerp(cx,tg[0],0.6),e)+ox,y=lerp(c.hero[1]-24,tg[1]-18,e)+oy;
      out.globalAlpha=env;out.fillStyle='#2a2010';out.fillRect(x-0.9,y-0.6,1.8,1.2);out.fillStyle='rgb(250,210,80)';out.fillRect(x-0.5,y-0.4,1,0.8);out.globalAlpha=1;}
    ellipseGlow(out,cx,cy,70,[240,200,90],env*0.35);
  }
  if(m.tpl==='sky'&&c.lastFoot){const [x,y]=c.lastFoot;out.save();out.globalCompositeOperation='lighter';const g=out.createLinearGradient(0,y-120,0,y);g.addColorStop(0,'rgba(255,220,150,0)');g.addColorStop(1,rgba([255,225,160],0.55*env));out.fillStyle=g;out.fillRect(x-10,y-120,20,120);out.restore();glow(out,x,y-20,26,[255,230,170],0.6*env);}
  for(const w of c.waves??[]){const e=(now-w.at)/w.ms;if(e<0||e>1)continue;out.save();out.globalCompositeOperation='lighter';out.translate(w.x,w.y);out.scale(1,0.38);
    out.strokeStyle=rgba(w.col,0.8*(1-e));out.lineWidth=6*(1-e)+0.8;out.beginPath();out.arc(0,0,8+w.r*ease(e),0,TAU);out.stroke();out.strokeStyle=rgba([255,255,240],0.9*(1-e));out.lineWidth=1.6*(1-e)+0.4;out.stroke();out.restore();}
  for(const q of c.lbeams??[]){const e=(now-q.at)/380;if(e<0||e>1)continue;fx.beamAt(out,q.x,q.y,(1-e)*Math.min(1,e*6),q.col);}
  for(const q of c.iceboxes??[]){const e=now-q.at,end=c.t0+c.dur-60;if(e<0)continue;   // 冰晶整块冻住敌人，招式结束时炸碎
    if(now>end){if(!q.broke){q.broke=1;for(let i=0;i<18;i++){const an=Math.random()*TAU;fx.spawn(q.x+(Math.random()-0.5)*q.w,q.y,{z:Math.random()*q.h,vx:Math.cos(an)*70,vy:Math.sin(an)*25,vz:80+Math.random()*90,g:1,col:[215,240,255],w:2.6+Math.random()*2,life:1});}fx.kick(1.4,200);}continue;}
    const k=ease(e/220),h=q.h*k,w=q.w;out.save();out.translate(q.x,q.y);
    const pts=[[-w,0],[-w*1.05,-h*0.55],[-w*0.6,-h],[w*0.15,-h*1.08],[w*0.8,-h*0.8],[w*1.05,-h*0.3],[w*0.9,0]];
    const g=out.createLinearGradient(-w,-h,w,0);g.addColorStop(0,'rgba(220,245,255,0.55)');g.addColorStop(0.5,'rgba(150,205,250,0.35)');g.addColorStop(1,'rgba(200,235,255,0.55)');
    out.fillStyle=g;out.beginPath();pts.forEach((p,j)=>out[j?'lineTo':'moveTo'](p[0],p[1]));out.closePath();out.fill();
    out.strokeStyle='rgba(240,252,255,0.9)';out.lineWidth=1;out.stroke();out.strokeStyle='rgba(255,255,255,0.5)';out.lineWidth=0.7;out.beginPath();out.moveTo(-w*0.6,-h);out.lineTo(-w*0.1,-h*0.2);out.lineTo(w*0.8,-h*0.8);out.moveTo(-w*0.1,-h*0.2);out.lineTo(w*0.9,0);out.stroke();
    const sh=((now/700)%1);out.globalCompositeOperation='lighter';out.strokeStyle='rgba(255,255,255,0.6)';out.lineWidth=3;out.beginPath();out.moveTo(-w+2*w*sh,-h);out.lineTo(-w+2*w*sh+8,0);out.stroke();out.restore();}
  for(const q of c.spikes??[]){const e=now-q.at;if(e<0||e>800)continue;const up=ease(e/110),dn=ease((e-550)/250);   // 地刺
    q.list.forEach(([dx,h,w,lean])=>{const H=h*up*(1-dn);if(H<=0.5)return;out.save();out.translate(q.x+dx,q.y+Math.abs(dx)*0.15);
      out.fillStyle='#6e5a44';out.beginPath();out.moveTo(-w,0);out.lineTo(lean*H*0.3,-H);out.lineTo(w,0);out.closePath();out.fill();
      out.fillStyle='#a08a6a';out.beginPath();out.moveTo(-w,0);out.lineTo(lean*H*0.3,-H);out.lineTo(-w*0.1,0);out.closePath();out.fill();out.restore();});}
  for(const q of c.dusts??[]){const e=(now-q.at)/900;if(e<0||e>1)continue;for(let i=0;i<5;i++){const x=q.x+Math.cos(i*1.3)*(8+26*e),y=q.y-6-10*e+Math.sin(i*2.1)*4,r=10+16*e;const g=out.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,`rgba(120,98,72,${0.45*(1-e)})`);g.addColorStop(1,'rgba(120,98,72,0)');out.fillStyle=g;out.fillRect(x-r,y-r,r*2,r*2);}}
  for(const q of c.arcs??[]){const e=(now-q.at)/320;if(e<0||e>1)continue;out.save();out.globalCompositeOperation='lighter';out.translate(q.x,q.y-22);out.rotate(q.ang);   // 武神：巨大金色刀弧
    const R=q.r,sw=lerp(-1.6,1.4,ease(e*1.4)),a=1-ease((e-0.5)*2);out.lineCap='round';
    for(const [w,cc,al] of [[14,col,0.3],[6,[255,230,160],0.7],[2,[255,255,240],1]]){out.strokeStyle=rgba(cc,al*a);out.lineWidth=w;out.beginPath();out.arc(0,0,R,sw-1.3,sw);out.stroke();}
    out.restore();glow(out,q.x,q.y-20,R*0.9,col,0.5*a);}
  for(const q of c.wblades??[]){const e=(now-q.at)/300;if(e<0||e>1)continue;const x=lerp(q.x-60,q.x+60,e),y=q.y-14+q.dy;out.save();out.globalCompositeOperation='lighter';out.translate(x,y);out.rotate(-0.2);
    for(const [w,al] of [[4,0.35],[1.4,0.95]]){out.strokeStyle=rgba([225,250,240],al*(1-Math.abs(e-0.5)*1.6));out.lineWidth=w;out.beginPath();out.arc(0,0,14,-1.1,1.1);out.stroke();}out.restore();}
  for(const q of c.hglows??[]){const e=(now-q.at)/240;if(e<0||e>1)continue;glow(out,q.x,q.y-14,q.r*(0.7+0.5*e),q.col,1-e);glow(out,q.x,q.y-14,q.r*0.35,[255,255,255],(1-e)*0.9);}
  for(const q of c.gcracks??[]){const e=now-q.at;if(e<0||e>900)continue;const k=ease(e/160),a=1-clamp01((e-500)/400);   // 武神地裂：发金光的放射裂缝
    out.save();out.translate(q.x,q.y);out.scale(1,0.42);out.lineCap='round';
    for(let i=0;i<q.n;i++){const an=i*TAU/q.n+q.seed,L=q.r*(0.7+rnd(i,q.seed*7)*0.6)*k;const pts=[[0,0]];for(let s=1;s<=4;s++){const r=L*s/4,j=(rnd(i,s+q.seed)-0.5)*0.5;pts.push([Math.cos(an+j)*r,Math.sin(an+j)*r]);}
      for(const [w,cc,al,op] of [[4,[25,15,8],0.85,'source-over'],[2.2,q.col,0.9,'lighter'],[0.8,[255,255,230],1,'lighter']]){out.globalCompositeOperation=op;out.strokeStyle=rgba(cc,al*a);out.lineWidth=w;out.beginPath();pts.forEach((p,j)=>out[j?'lineTo':'moveTo'](p[0],p[1]));out.stroke();}}
    out.restore();ellipseGlow(out,q.x,q.y,q.r*0.8,q.col,0.5*a*(1-clamp01(e/400)));}
  // 命中时生成的持续物：闪电、焦痕、冰柱、火柱、地裂、神影、刀光
  c.bolts=(c.bolts??[]).filter(b=>now-b.at<260);
  for(const b of c.bolts){if(now<b.at)continue;const a=1-(now-b.at)/260;bolt(out,b.x+(rnd(b.seed)-0.5)*40,m.tpl==='thunder'?20:-10,b.x,b.y-6,b.seed,col,a,b.w??1);}
  for(const q of c.scorch??[]){const a=1-clamp01((now-q.at-600)/900);if(a<=0)continue;out.save();out.translate(q.x,q.y);out.scale(1,0.38);
    const g=out.createRadialGradient(0,0,0,0,0,14);g.addColorStop(0,`rgba(15,10,8,${0.6*a})`);g.addColorStop(1,'rgba(15,10,8,0)');out.fillStyle=g;out.fillRect(-14,-14,28,28);
    out.globalCompositeOperation='lighter';out.strokeStyle=rgba([255,170,90],0.5*a*(1-clamp01((now-q.at)/500)));out.lineWidth=1;out.beginPath();out.arc(0,0,10,0,TAU);out.stroke();out.restore();}
  for(const q of c.pillars??[]){const e=now-q.at;if(e<0||e>520)continue;const up=ease(e/110),a=e<400?1:1-(e-400)/120;
    out.save();out.translate(q.x,q.y);const h=q.h*up,w=q.w;
    const g=out.createLinearGradient(-w,0,w,0);g.addColorStop(0,rgba([150,200,240],0.85*a));g.addColorStop(0.5,rgba([235,250,255],0.95*a));g.addColorStop(1,rgba([120,170,220],0.85*a));
    out.fillStyle=g;out.beginPath();out.moveTo(-w,0);out.lineTo(-w*0.6,-h);out.lineTo(0,-h-w*1.6);out.lineTo(w*0.6,-h);out.lineTo(w,0);out.closePath();out.fill();
    out.globalCompositeOperation='lighter';glow(out,0,-h*0.6,w*3,[200,235,255],0.4*a);out.restore();
    if(e>400&&!q.broke){q.broke=1;for(let i=0;i<8;i++){const an=Math.random()*TAU;fx.spawn(q.x,q.y,{z:q.h*Math.random(),vx:Math.cos(an)*50,vy:Math.sin(an)*20,vz:60+Math.random()*60,g:1,col:[220,245,255],w:1.6,life:0.8});}}}
  for(const q of c.fpillars??[]){const e=now-q.at;if(e<0||e>420)continue;const a=e<300?1:1-(e-300)/120,h=q.h*ease(e/90);
    out.save();out.globalCompositeOperation='lighter';const g=out.createLinearGradient(0,q.y,0,q.y-h);g.addColorStop(0,rgba([255,230,150],0.9*a));g.addColorStop(0.5,rgba([255,130,50],0.6*a));g.addColorStop(1,'rgba(255,40,10,0)');
    out.fillStyle=g;const w=q.w*(1+0.15*Math.sin(e/25));out.beginPath();out.moveTo(q.x-w,q.y);out.quadraticCurveTo(q.x-w*0.4,q.y-h*0.6,q.x+Math.sin(e/40)*3,q.y-h);out.quadraticCurveTo(q.x+w*0.4,q.y-h*0.6,q.x+w,q.y);out.fill();out.restore();}
  for(const q of c.heaves??[]){const e=now-q.at;if(e<0||e>900)continue;const a=1-clamp01((e-500)/400),k=ease(e/140);
    out.save();out.translate(q.x,q.y);out.scale(1,0.42);out.fillStyle=`rgba(90,62,36,${0.55*a})`;out.beginPath();out.ellipse(0,-6*Math.sin(Math.PI*clamp01(e/350)),q.r*k,q.r*0.7*k,0,0,TAU);out.fill();
    out.strokeStyle=`rgba(30,18,8,${0.7*a})`;out.lineWidth=1.4;for(let i=0;i<6;i++){const an=i*TAU/6+q.seed;out.beginPath();out.moveTo(0,0);for(let s=1;s<=3;s++)out.lineTo(Math.cos(an+(rnd(i,s)-0.5)*0.5)*q.r*1.3*k*s/3,Math.sin(an+(rnd(i,s)-0.5)*0.5)*q.r*1.3*k*s/3);out.stroke();}out.restore();}
  for(const q of c.gods??[]){const e=(now-q.at)/520;if(e<0||e>1)continue;const a=Math.min(1,e*5)*(1-ease((e-0.7)/0.3));silhouette(out,q.x+14,q.y,q.s,a,ease(e*1.6),col);
    if(e>0.55){const k=(e-0.55)/0.45;out.save();out.globalCompositeOperation='lighter';out.translate(q.x,q.y-20);out.strokeStyle=rgba([255,245,210],1-k);out.lineWidth=3*(1-k)+0.6;out.beginPath();out.arc(0,0,26+12*k,-2.4,0.5);out.stroke();out.restore();}}
  c.slashes=(c.slashes??[]).filter(q=>now-q.at<180);
  for(const q of c.slashes){const k=(now-q.at)/180;out.save();out.globalCompositeOperation='lighter';out.translate(q.x,q.y-14);out.rotate(q.ang);
    out.strokeStyle=rgba([255,255,255],0.9*(1-k));out.lineWidth=2.2*(1-k)+0.5;out.beginPath();out.arc(0,0,14+10*k,-0.9,0.9);out.stroke();
    out.strokeStyle=rgba(col,0.5*(1-k));out.lineWidth=5*(1-k)+1;out.beginPath();out.arc(0,0,13+10*k,-0.8,0.8);out.stroke();out.restore();}
}
// ---------- 地面破坏贴花（画在战斗背景上，人物下面；扁椭圆透视 0.42） ----------
export function drawScar(g,q,now){
  const e=now-q.at,grow=ease(clamp01(e/160)),a=1-clamp01((e-(q.life-1200))/1200),R=q.r*grow;if(a<=0||R<=0.5)return;
  g.save();g.globalAlpha=0.65;g.translate(q.x,q.y);g.scale(1,0.42);   // 第五轮（用户：地面效果参考原版）：痕迹压淡，主次让给原版特效和原版抖屏
  const cracks=(n,len,w,dark,lit)=>{g.lineCap='round';for(let i=0;i<n;i++){const an=i*TAU/n+q.seed,L=len*(0.6+rnd(i,q.seed)*0.6);const pts=[[0,0]];for(let s=1;s<=4;s++){const r=L*s/4,j=(rnd(i,s+q.seed*3)-0.5)*0.6;pts.push([Math.cos(an+j)*r,Math.sin(an+j)*r]);}
    for(const [ww,cc] of [[w+1.4,dark],[w,lit]]){if(!cc)continue;g.strokeStyle=cc;g.lineWidth=ww;g.beginPath();pts.forEach((p,k)=>g[k?'lineTo':'moveTo'](p[0],p[1]));g.stroke();}
    if(i%2===0){const m=pts[2],an2=an+(rnd(i,7)-0.5)*1.6;g.strokeStyle=dark;g.lineWidth=w;g.beginPath();g.moveTo(m[0],m[1]);g.lineTo(m[0]+Math.cos(an2)*L*0.35,m[1]+Math.sin(an2)*L*0.35);g.stroke();}}};
  if(q.type==='crater'){   // 坑：中心深、边缘翻起一圈亮土，外加放射裂缝
    const gr=g.createRadialGradient(0,0,0,0,0,R);gr.addColorStop(0,`rgba(18,12,8,${0.8*a})`);gr.addColorStop(0.6,`rgba(40,28,18,${0.6*a})`);gr.addColorStop(0.85,`rgba(150,120,85,${0.45*a})`);gr.addColorStop(1,'rgba(0,0,0,0)');
    g.fillStyle=gr;g.beginPath();g.arc(0,0,R,0,TAU);g.fill();cracks(7,R*2.1,1.1,`rgba(20,12,6,${0.75*a})`,null);}
  else if(q.type==='crack')cracks(6,R*2,1,`rgba(20,12,6,${0.75*a})`,null);
  else if(q.type==='scorch'){const gr=g.createRadialGradient(0,0,0,0,0,R);gr.addColorStop(0,`rgba(12,8,6,${0.75*a})`);gr.addColorStop(0.7,`rgba(30,18,10,${0.45*a})`);gr.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=gr;g.beginPath();g.arc(0,0,R,0,TAU);g.fill();
    const em=1-clamp01(e/1800);if(em>0){g.globalCompositeOperation='lighter';for(let i=0;i<6;i++){const an=rnd(i,q.seed)*TAU,r=R*0.6*rnd(i,q.seed+1);g.fillStyle=`rgba(255,${120+rnd(i,3)*80|0},40,${0.6*em*a*(0.6+0.4*Math.sin(now/90+i))})`;g.beginPath();g.arc(Math.cos(an)*r,Math.sin(an)*r,1.2,0,TAU);g.fill();}}}
  else if(q.type==='frost'){const gr=g.createRadialGradient(0,0,0,0,0,R);gr.addColorStop(0,`rgba(225,242,255,${0.55*a})`);gr.addColorStop(0.7,`rgba(185,220,250,${0.3*a})`);gr.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=gr;g.beginPath();g.arc(0,0,R,0,TAU);g.fill();
    cracks(6,R*1.6,0.7,`rgba(120,160,200,${0.5*a})`,`rgba(240,250,255,${0.8*a})`);}
  else if(q.type==='scratch'){g.lineCap='round';for(let i=0;i<4;i++){const y=(i-1.5)*R*0.35,bend=(rnd(i,q.seed)-0.5)*R*0.4;for(const [w,cc] of [[2.2,`rgba(25,16,8,${0.6*a})`],[0.8,`rgba(170,145,110,${0.6*a})`]]){g.strokeStyle=cc;g.lineWidth=w;g.beginPath();g.moveTo(-R,y);g.quadraticCurveTo(0,y+bend,R,y+bend*0.3);g.stroke();}}}
  else if(q.type==='gold'){cracks(7,R*2,1.2,`rgba(20,12,6,${0.8*a})`,null);g.globalCompositeOperation='lighter';cracks(7,R*2,0.6,null,null);}
  g.restore();
}
export function elemHit(fx,c,h){
  const m=c.m,now=performance.now(),P=m.power,G=m.god?1.5:1,tpl=h.tpl??m.tpl;
  const spawn=o=>fx.spawn(h.x,h.y,o);
  if(m.plain){   // 第六轮：原版 + 质感命中——一小团亮光、元素色火花和碎屑、轻震，不留地面痕迹
    const cc=m.color,hi=[Math.min(255,cc[0]+70),Math.min(255,cc[1]+70),Math.min(255,cc[2]+70)];
    (c.hglows??=[]).push({x:h.x,y:h.y-10,at:now,r:12+8*h.k,col:hi});
    for(let i=0;i<8+8*h.k;i++){const a=Math.random()*TAU,v=35+Math.random()*70;spawn({z:8+Math.random()*16,vx:Math.cos(a)*v,vy:Math.sin(a)*v*0.4,vz:30+Math.random()*60,g:0.7,col:i%3?cc:[255,250,235],w:1+Math.random()*0.9,life:0.45+Math.random()*0.25});}
    fx.kick(0.5+0.9*h.k,130);return;}
  if(h.shatter){for(let i=0;i<10;i++){const a=Math.random()*TAU;spawn({z:12,vx:Math.cos(a)*45,vy:Math.sin(a)*20,vz:50+Math.random()*50,g:1,col:m.st?.jar==='orb'?m.color:[120,90,60],w:1.8,rock:m.st?.jar!=='orb'?1:0,life:0.8});}
    for(let i=0;i<6;i++)spawn({z:8,vx:(Math.random()-0.5)*30,vz:20,g:-0.05,col:m.color,w:3,life:0.9});}
  if(h.boom){c.flashAt=now;fx.kick(2.6,360);for(let i=0;i<24;i++){const a=Math.random()*TAU,v=40+Math.random()*80;spawn({z:14,vx:Math.cos(a)*v,vy:Math.sin(a)*v*0.4,vz:60+Math.random()*90,g:0.6,col:[255,200+Math.random()*50|0,110],w:1.6,life:1});}}
  if(h.split)fx.kick(1.6,200);
  if(tpl==='thunder'){const n=(h.k>0.6?3:1)+(m.god?2:0);for(let i=0;i<n;i++)c.bolts.push({x:h.x+(i?(Math.random()-0.5)*24*G:0),y:h.y,at:now+i*45,seed:Math.random()*100,w:m.god?1.6:1});
    (c.scorch??=[]).push({x:h.x,y:h.y,at:now});fx.scar(h.x,h.y+2,'scorch',12*G);fx.scar(h.x,h.y+2,'crack',10*G);c.flashAt=now;if(m.god)fx.kick(1.8,200);}
  // 第三轮：风冰火土命中只出闪光、粒子、震动（不再生成石笋、冰晶、冰柱、火柱、风刃）
  else if(tpl==='earth'){(c.hglows??=[]).push({x:h.x,y:h.y,at:now,r:20*G,col:[230,190,130]});fx.scar(h.x,h.y+2,'crater',(14+8*P)*G);
    for(let i=0;i<(6+8*P)*G;i++)spawn({x:h.x+(Math.random()-0.5)*30*G,z:4,vx:(Math.random()-0.5)*70,vy:(Math.random()-0.5)*20,vz:60+Math.random()*90,g:1,col:[150,115,75],w:(1.8+Math.random()*2)*G,rock:1,life:1});
    (c.dusts??=[]).push({x:h.x,y:h.y,at:now});fx.kick((1+1.5*P)*G,240);}
  else if(tpl==='ice'){(c.hglows??=[]).push({x:h.x,y:h.y,at:now,r:22*G,col:[180,225,255]});fx.scar(h.x,h.y+2,'frost',(18+8*P)*G);
    for(let i=0;i<14;i++){const a=Math.random()*TAU,v=30+Math.random()*60;spawn({z:10+Math.random()*20,vx:Math.cos(a)*v,vy:Math.sin(a)*v*0.4,vz:40+Math.random()*70,g:1,col:i%3?[215,240,255]:[255,255,255],w:1.4+Math.random()*1.4,life:0.8});}fx.kick(0.9*G,160);}
  else if(tpl==='fire'){(c.hglows??=[]).push({x:h.x,y:h.y,at:now,r:24*G,col:[255,150,60]});fx.scar(h.x,h.y+2,'scorch',(16+8*P)*G);
    for(let i=0;i<16;i++){const a=Math.random()*TAU,v=15+Math.random()*55;spawn({z:6+Math.random()*16,vx:Math.cos(a)*v,vy:Math.sin(a)*v*0.4,vz:40+Math.random()*70,g:-0.1,col:[255,170+Math.random()*70|0,80],w:1.4,life:0.9});}fx.kick(0.9*G,160);}
  else if(tpl==='wind'){(c.hglows??=[]).push({x:h.x,y:h.y,at:now,r:18*G,col:[210,240,225]});fx.scar(h.x,h.y+2,'scratch',(16+6*P)*G);
    for(let i=0;i<14;i++){const a=Math.random()*TAU;spawn({z:Math.random()*30,vx:Math.cos(a)*80,vy:Math.sin(a)*25,vz:40,g:0.1,col:i%3?[200,235,215]:[140,180,90],w:1.3,life:0.7});}fx.kick(0.7*G,140);}
  else if(tpl==='holy'){for(let i=0;i<(m.god?3:2);i++)(c.arcs??=[]).push({x:h.x,y:h.y,at:now+i*90,ang:(i%2?2.6:-0.5)+(Math.random()-0.5)*0.4,r:(30+12*i)*G});c.flashAt=now;
    if(m.god){   // 第三轮：武神加地裂天崩——金光裂缝、大块碎石飞起、尘土、重震
      (c.gcracks??=[]).push({x:h.x,y:h.y+2,at:now+120,r:52,n:7,seed:Math.random()*6,col:[255,200,110]});fx.scar(h.x,h.y+2,'crater',30,{delay:120,life:5000});(c.dusts??=[]).push({x:h.x,y:h.y,at:now+120});
      for(let i=0;i<22;i++)spawn({x:h.x+(Math.random()-0.5)*40,z:2,vx:(Math.random()-0.5)*90,vy:(Math.random()-0.5)*30,vz:90+Math.random()*130,g:1,col:i%4?[140,108,72]:[255,210,130],w:2+Math.random()*3,rock:1,life:1.2});
      fx.kick(3.4,420);}else fx.kick(1.4*G,200);}   // 第二轮：去掉方块人形，改巨大金色刀弧
  else if(tpl==='sky'){fx.scar(h.x,h.y+2,'crater',22*G);(c.waves??=[]).push({x:h.x,y:h.y,at:now,ms:500,r:110*G,col:[255,215,140]});(c.lbeams??=[]).push({x:h.x,y:h.y,at:now,col:[255,225,160]});
    (c.heaves??=[]).push({x:h.x,y:h.y,at:now,r:16*G,seed:Math.random()*6});c.flashAt=now;fx.kick(2.2*G,300);
    for(let i=0;i<16;i++){const a=Math.random()*TAU;spawn({z:6,vx:Math.cos(a)*60,vy:Math.sin(a)*25,vz:70+Math.random()*80,g:0.8,col:[255,225,160],w:1.4,life:0.9});}}
  else if(tpl==='laser'){const cc=h.col??m.color;fx.scar(h.x,h.y+2,'scorch',9);fx.scar(h.x,h.y+2,'crack',9);for(let i=0;i<10;i++){const a=Math.random()*TAU,v=40+Math.random()*60;spawn({z:14,vx:Math.cos(a)*v,vy:Math.sin(a)*v*0.4,vz:30+Math.random()*60,g:0.4,col:cc,w:1.3,life:0.6});}fx.kick(h.k>0.6?1.6:0.7,140);}   // 第三轮：激光命中不再全屏闪白（用户嫌发白）
  else if(tpl==='wine'){fx.scar(h.x,h.y+2,'crater',20);(c.heaves??=[]).push({x:h.x,y:h.y,at:now,r:18,seed:Math.random()*6});for(let i=0;i<16;i++){const a=Math.random()*TAU;spawn({z:10,vx:Math.cos(a)*50,vy:Math.sin(a)*20,vz:60+Math.random()*60,g:1,col:i%2?[255,200,100]:[255,240,190],w:1.8,life:0.9});}fx.kick(2,260);}
  else if(tpl==='slash'||tpl==='coin'){c.slashes.push({x:h.x,y:h.y,at:now,ang:(Math.random()-0.5)*1.2+(tpl==='coin'?Math.PI/2:0)});}
  else if(tpl==='talisman'){c.flashAt=now;}
}

// ================= 第二轮（2026-12-06 晚，用户第二轮意见） =================
const finger=c=>[c.hero[0]-14,c.hero[1]-36];
const LASER_HUES=[[255,120,120],[255,200,110],[150,255,170],[140,210,255],[200,150,255],[255,150,220]];   // 六脉：一脉一色
export function laserShots(c){
  const A=aimsOf(c),d=c.dur,st=c.m.st??{},N=st.single?4:Math.max(6,A.length*2),t0=170,gap=Math.max(200,d*0.75-t0)/N;
  return Array.from({length:N},(_,i)=>({t:t0+i*gap,j:st.single?0:i%A.length,last:i>=N-(st.single?1:A.length),col:st.single?c.m.color:LASER_HUES[i%6]}));
}
function sweepPath(c){
  const A=aimsOf(c),xs=A.map(f=>f[0]),ys=A.map(f=>body(f)[1]);
  const p0=[Math.min(...xs)-36,Math.max(...ys)+18],p1=[Math.max(...xs)+24,Math.min(...ys)-26];   // 2026-12-16：改成左下→右上，和原版斩龙诀印在地上的那道斩痕同方向（用户：落地接不上）
  return {at:u=>[lerp(p0[0],p1[0],u),lerp(p0[1],p1[1],u)],frac:f=>clamp01((f[0]-p0[0])/(p1[0]-p0[0]||1))};
}
// 地里冲出的激光（第三轮：顺着招式在地面的方向）：from 给出时，先有一道光从 from 沿地面窜到 (x,y)（RUN ms），
// 到了再顺着这个方向斜着往上冲出，贯穿目标；dir 只给方向（斩龙诀沿途那排）。e=0 为冲出时刻
const RUN=160;
function erupt(fx,out,e,x,y,col,w,c,hk=1,from=null,dir=null){
  const pre=from?RUN:140;if(e<-pre||e>320)return;   // 无起点时：地面先亮 140ms 再冲起
  const D=from?[x-from[0],y-from[1]]:dir??[-1,0],n=Math.hypot(D[0],D[1])||1,u=[D[0]/n,D[1]/n],fade=1-clamp01((e-200)/120);
  if(from){const k=clamp01((e+RUN)/RUN),tail=clamp01(k-0.4),tip=[lerp(from[0],x,k),lerp(from[1],y,k)],t0=[lerp(from[0],x,tail),lerp(from[1],y,tail)],al=e<0?1:1-clamp01(e/160);
    if(al>0){out.save();out.globalCompositeOperation='lighter';out.lineCap='round';for(const [lw,cc,a] of [[5,col,0.35],[1.6,[255,255,255],0.95]]){out.strokeStyle=rgba(cc,a*al);out.lineWidth=lw;out.beginPath();out.moveTo(t0[0],t0[1]);out.lineTo(tip[0],tip[1]);out.stroke();}out.restore();
      if(e<0){glow(out,tip[0],tip[1],9,col,0.9);if(Math.random()<0.6)fx.spawn(tip[0],tip[1],{z:2,vx:-u[0]*30+(Math.random()-0.5)*20,vz:30+Math.random()*30,g:0.8,col:[255,240,220],w:1.1,life:0.35});}}}
  const pr=clamp01((e+140)/140);ellipseGlow(out,x,y,12+8*pr,col,0.6*pr*fade);
  if(e<0)return;
  const grow=clamp01(e/70),H=(70+30*hk)*hk,base=[x,y+3],top=[x,base[1]-H*grow];   // 第四轮：从敌人脚下竖直往上冲（用户）
  qiBeam(out,base,top,col,w*(1-0.5*clamp01((e-140)/180)),fade);
  const mid=[x,y-26*hk];glow(out,mid[0],mid[1],12*hk+6,col,0.8*fade*grow);glow(out,mid[0],mid[1],6,[255,255,255],fade*grow);
  if(e<60&&Math.random()<0.7)fx.spawn(x+(Math.random()-0.5)*10,y,{z:4,vx:u[0]*40+(Math.random()-0.5)*30,vz:60+Math.random()*80,g:0.6,col:[255,240,220],w:1.2,life:0.5});
}
// 剑气形激光：指尖细、中段鼓、前端剑尖，外层彩光、白芯
function qiBeam(out,a,b,col,w,al){
  const dx=b[0]-a[0],dy=b[1]-a[1],L=Math.hypot(dx,dy)||1,u=[dx/L,dy/L],n=[-u[1],u[0]],tip=Math.min(16,L*0.25);
  const pt=(s,o)=>[a[0]+u[0]*s+n[0]*o,a[1]+u[1]*s+n[1]*o];
  out.save();out.globalCompositeOperation='lighter';
  for(const [k,cc,al0] of [[2.6,col,0.25],[1.5,col,0.55],[0.6,[255,255,255],0.95]]){const W=w*k;out.fillStyle=rgba(cc,al0*al);out.beginPath();
    const q=[pt(0,W*0.25),pt(L*0.55,W),pt(L-tip,W*0.8),pt(L,0),pt(L-tip,-W*0.8),pt(L*0.55,-W),pt(0,-W*0.25)];q.forEach((v,i)=>out[i?'lineTo':'moveTo'](v[0],v[1]));out.closePath();out.fill();}
  out.strokeStyle=rgba([255,255,255],al);out.lineWidth=0.7;out.beginPath();out.moveTo(a[0],a[1]);out.lineTo(b[0],b[1]);out.stroke();
  out.restore();
}
function beamLine(out,a,b,col,w,al){
  out.save();out.globalCompositeOperation='lighter';out.lineCap='round';
  for(const [lw,cc,k] of [[w*3.2,col,0.28],[w*1.6,col,0.6],[w*0.6,[255,255,255],1]]){out.strokeStyle=rgba(cc,k*al);out.lineWidth=lw;out.beginPath();out.moveTo(a[0],a[1]);out.lineTo(b[0],b[1]);out.stroke();}
  out.restore();
}
// 多层翻卷火焰柱（火系、炎杀咒共用）
function flameColumn(out,x,y,h,w,t,a,seed=0){
  if(a<=0||h<=1)return;out.save();out.globalCompositeOperation='lighter';
  for(const [k,c0,c1] of [[1,[255,70,20],[180,20,0]],[0.75,[255,150,40],[255,60,10]],[0.5,[255,220,120],[255,140,40]],[0.28,[255,255,230],[255,220,140]]]){
    const H=h*(0.55+0.45*k),W=w*k,g=out.createLinearGradient(0,y,0,y-H);g.addColorStop(0,rgba(c0,0.85*a));g.addColorStop(0.6,rgba(c1,0.55*a));g.addColorStop(1,'rgba(0,0,0,0)');
    out.fillStyle=g;out.beginPath();out.moveTo(x-W,y);
    for(let i=1;i<=6;i++){const u=i/6,sw=Math.sin(t/70+u*5+seed)*W*0.35*u;out.lineTo(x-W*(1-u*0.85)+sw,y-H*u);}
    out.lineTo(x+Math.sin(t/50+seed)*W*0.3,y-H*1.05);
    for(let i=6;i>=1;i--){const u=i/6,sw=Math.sin(t/60+u*6+seed+2)*W*0.35*u;out.lineTo(x+W*(1-u*0.85)+sw,y-H*u);}
    out.closePath();out.fill();
  }
  out.restore();
}
function gourdShape(out,x,y,ang,s,a,open){
  out.save();out.translate(x,y);out.rotate(ang);out.globalAlpha=a;
  const g=out.createLinearGradient(-12*s,0,12*s,0);g.addColorStop(0,'#7a4a18');g.addColorStop(0.4,'#e6b052');g.addColorStop(1,'#6a3c12');
  out.fillStyle=g;out.beginPath();out.ellipse(0,6*s,11*s,12*s,0,0,TAU);out.fill();out.beginPath();out.ellipse(0,-9*s,7*s,7.5*s,0,0,TAU);out.fill();
  out.fillStyle='#b8281c';out.fillRect(-5*s,-3*s,10*s,2.2*s);                                   // 腰间红绳
  out.fillStyle='#5a3410';out.fillRect(-2.4*s,-19*s,4.8*s,4*s);                                  // 口
  if(open<1){out.save();out.translate(0,-19*s);out.rotate(-open*1.8);out.fillStyle='#3a2208';out.fillRect(-3*s,-3*s,6*s,3*s);out.restore();}   // 盖子掀开
  out.restore();
}
const EXTRA={
  tianjian(){},   // 原版帧照画，加强在元素模板 sky 里
  gourd(fx,out,t,c,now,T,A,col,H){   // 葫芦浮起 → 开口 → 漩涡把敌人的光吸进去 → 合盖闪光
    const f=A[0],B=body(f),G=[lerp(H[0],B[0],0.42),Math.min(H[1],B[1])-34],up=ease(t/T.rise),cl=clamp01((t-T.close)/120),back=clamp01((t-T.close-200)/250);
    const pos=[lerp(H[0],G[0],up),lerp(H[1],G[1],up)-Math.sin(t/160)*2],mouthAng=Math.atan2(B[1]-pos[1],B[0]-pos[0])+Math.PI/2;
    const ang=lerp(0,mouthAng*0.9,up)+(cl>0&&cl<1?Math.sin(t/18)*0.15:0),M=[pos[0]+Math.sin(ang)*19*1.3,pos[1]-Math.cos(ang)*19*1.3];
    const suck=clamp01((t-T.rise)/150)*(1-cl);
    if(suck>0){
      glow(out,B[0],B[1],26,[200,150,255],0.6*suck);
      out.save();out.globalCompositeOperation='lighter';out.lineCap='round';
      for(let i=0;i<6;i++){out.strokeStyle=rgba(i%2?[220,190,255]:col,0.55*suck);out.lineWidth=1.6;out.beginPath();
        for(let k=0;k<=20;k++){const u=k/20,sw=(1-u)*14*Math.sin(u*9-t/50+i*1.05),x=lerp(B[0],M[0],u)+Math.cos(i*1.05+t/120)*sw,y=lerp(B[1],M[1],u)+Math.sin(i*1.05+t/120)*sw*0.6;out[k?'lineTo':'moveTo'](x,y);}out.stroke();}
      out.restore();
      for(let i=0;i<16;i++){const u=((t/600+i/16)%1),e=u*u,sw=(1-e)*16;const x=lerp(B[0],M[0],e)+Math.cos(i*2.4+t/90)*sw,y=lerp(B[1],M[1],e)+Math.sin(i*2.4+t/90)*sw*0.6;glow(out,x,y,4,i%3?[230,200,255]:[255,240,200],0.9*suck);}
      glow(out,M[0],M[1],12,[255,230,170],0.8*suck);
    }
    const V=c.victim;   // 敌人本体被慢慢吸进葫芦：先被拉长、转向葫芦口，再沿螺旋缩小进口，身后拖残影
    if(V&&t>=T.rise&&t<T.close+60){const F=V.foot,drawV=(pp,al)=>{const e=pp*pp,r=(1-e)*16*Math.sin(e*TAU*1.5),D=[M[0]-F[0],M[1]-F[1]],n=Math.hypot(D[0],D[1])||1,N=[-D[1]/n,D[0]/n];
        const x=lerp(F[0],M[0],e)+N[0]*r,y=lerp(F[1],M[1],e)+N[1]*r,turn=Math.atan2(D[0],-D[1])*clamp01(pp*3),st=clamp01(pp*2.5),sx=(1-e)*lerp(1,0.55,st)+0.02,sy=(1-e)*lerp(1,1.7,st)+0.02;
        out.save();out.globalAlpha=al;out.translate(x,y);out.rotate(turn+Math.sin(t/40)*0.08*st);out.scale(sx,sy);fx.p.assets.draw(out,V.archive,V.chunk,V.frame,-V.w/2,-V.h,V.w,V.h);out.restore();};
      const pp=clamp01((t-T.rise)/(T.close-T.rise));for(let g=3;g>=1;g--)if(pp-g*0.05>0)drawV(pp-g*0.05,0.22*(1-g/4));if(pp<1)drawV(pp,1);
      glow(out,M[0],M[1],10+14*pp,[220,180,255],0.7*pp);}
    if(V&&t>=T.close+60&&t<T.close+360){const e=(t-T.close-60)/300;glow(out,V.foot[0],V.foot[1]-14,18+10*e,[230,210,255],0.6*(1-e));}
    gourdShape(out,lerp(pos[0],H[0],back),lerp(pos[1],H[1],back),ang,1.3*(1-back*0.6),1-back*0.9,clamp01((t-T.rise)/120)*(1-cl));
    if(cl>0&&cl<1)glow(out,M[0],M[1],30,[255,240,200],1-cl);
  },
  // 月如剑气（用户 2026-12-06 第三次澄清）：原版剑气照常显示；敌人脚下地面先亮起，再从地里竖直射出剑形激光贯穿敌人（不再从人物处窜地光）
  laser(fx,out,t,c,now,T,A,col){
    const W=c.m.st?.single?2.6:2.1;
    for(const q of laserShots(c)){const f=A[q.j];erupt(fx,out,t-q.t,f[0]+(rnd(q.t|0,3)-0.5)*8,f[1],q.col,W,c,1);}   // 第五轮（用户：不要从人物那发气波）：只在敌人脚下地面亮起再竖直上冲
  },
  sweep(fx,out,t,c,now,T,A,col){   // 斩龙诀（第三轮返工：用户嫌白条、乱光、发白）：按扫过顺序，一道粗光沿地面窜到每个敌人脚下，再斜着冲起一根大光束
    const P=sweepPath(c),span=T.end-T.charge;
    A.forEach(f=>erupt(fx,out,t-(T.charge+span*P.frac(f)),f[0],f[1],col,3.4,c,1.15));
  },
  hellfire(fx,out,t,c,now,T,A){   // 炎杀咒：红色火阵 → 巨大火柱，画面泛红
    out.fillStyle=`rgba(90,10,0,${0.22*clamp01(t/200)*(1-clamp01((t-c.dur)/300))})`;out.fillRect(-20,-20,360,240);
    A.forEach((f,j)=>{const [x,y]=f,g=clamp01(t/T.erupt),fade=1-clamp01((t-c.dur)/300);
      out.save();out.translate(x,y);out.scale(1,0.4);out.rotate(t/300);out.globalCompositeOperation='lighter';const R=10+22*ease(g);
      out.strokeStyle=rgba([255,60,20],0.9*fade);out.lineWidth=1.6;out.beginPath();out.arc(0,0,R,0,TAU);out.stroke();out.beginPath();for(let i=0;i<6;i++){const a=i*TAU*2/5;out[i?'lineTo':'moveTo'](Math.cos(a)*R*0.85,Math.sin(a)*R*0.85);}out.stroke();out.restore();
      ellipseGlow(out,x,y,40,[255,60,10],0.6*g*fade);
      const e=t-T.erupt;if(e>=0){const k=clamp01(e/120);flameColumn(out,x,y+2,(70+20*Math.sin(e/90))*k,16,t,fade*(1-clamp01((e-500)/300)),j*3);
        if(Math.random()<0.9)fx.spawn(x+(Math.random()-0.5)*24,y,{z:20+Math.random()*40,vz:60+Math.random()*60,vx:(Math.random()-0.5)*30,g:-0.15,col:[255,150+Math.random()*80|0,60],w:1.4,life:1});}});
  },
  gubomb(fx,out,t,c,now,T,A,col,H){   // 爆炸蛊：蛊虫飞去钻进敌人 → 敌人体内红光鼓胀 → 大爆炸
    const f=A[0],B=body(f);
    if(t<T.land){const k=t/T.land,p=arc(H,B,k,30);for(let g=1;g<=5;g++){const q=arc(H,B,Math.max(0,k-g*0.04),30);glow(out,q[0],q[1],5,[255,90,40],0.4*(1-g/6));}
      glow(out,p[0],p[1],9,[255,100,50],1);out.save();out.translate(p[0],p[1]);out.fillStyle='#3a0c04';out.beginPath();out.ellipse(0,0,3,2,0,0,TAU);out.fill();
      out.fillStyle='rgba(255,200,160,0.8)';const fl=Math.abs(Math.sin(t/12))*3;out.beginPath();out.ellipse(-1,-2,1.2,fl,0.4,0,TAU);out.fill();out.beginPath();out.ellipse(1,-2,1.2,fl,-0.4,0,TAU);out.fill();out.restore();}
    else if(t<T.boom){const k=(t-T.land)/(T.boom-T.land),pulse=0.5+0.5*Math.sin(t/(60-40*k));glow(out,B[0],B[1],14+20*k,[255,60,20],(0.4+0.6*k)*pulse);glow(out,B[0],B[1],6+6*k,[255,220,160],k*pulse);
      out.save();out.globalCompositeOperation='lighter';out.strokeStyle=rgba([255,120,60],0.7*k);out.lineWidth=1.2;for(let i=0;i<7;i++){const a=i*TAU/7+t/200,r=8+10*k;out.beginPath();out.moveTo(B[0]+Math.cos(a)*r*0.4,B[1]+Math.sin(a)*r*0.4);out.lineTo(B[0]+Math.cos(a)*r,B[1]+Math.sin(a)*r);out.stroke();}out.restore();}
    else{if(!c._boomed){c._boomed=1;for(let i=0;i<36;i++){const a=Math.random()*TAU,v=40+Math.random()*110;fx.spawn(B[0],f[1],{z:f[1]-B[1]+(Math.random()-0.5)*10,vx:Math.cos(a)*v,vy:Math.sin(a)*v*0.45,vz:40+Math.random()*120,g:1,col:i%3?[255,150+Math.random()*90|0,50]:[90,70,60],w:i%3?1.6:2.4,life:0.9+Math.random()*0.5});}}
      const e=(t-T.boom)/520,fl=1-clamp01((t-T.boom)/160);if(fl>0){out.fillStyle=`rgba(255,240,210,${0.55*fl})`;out.fillRect(-20,-20,360,240);}
      if(e<1){const R=16+95*ease(e);glow(out,B[0],B[1],R,[255,140,40],1-e);glow(out,B[0],B[1],R*0.55,[255,230,150],(1-e)*1.2);glow(out,B[0],B[1],R*0.25,[255,255,255],(1-e)*1.4);
        out.save();out.globalCompositeOperation='lighter';out.translate(B[0],f[1]);out.scale(1,0.4);out.strokeStyle=rgba([255,200,120],0.9*(1-e));out.lineWidth=4*(1-e)+0.6;out.beginPath();out.arc(0,0,14+110*e,0,TAU);out.stroke();out.restore();}
      const sm=clamp01((t-T.boom-120)/600);if(sm>0&&sm<1)for(let i=0;i<6;i++){const x=B[0]+Math.cos(i*1.1)*(10+20*sm),y=B[1]-10-30*sm+Math.sin(i*2)*6,r=10+14*sm;const g=out.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,`rgba(40,32,28,${0.5*(1-sm)})`);g.addColorStop(1,'rgba(40,32,28,0)');out.fillStyle=g;out.fillRect(x-r,y-r,r*2,r*2);}}
  },
  winegod(fx,out,t,c,now,T,A,col){   // 酒神出招：金色冲击砸地，地裂，酒花溅到敌人身上
    const [gx,gy]=c.godFoot??[230,170],e=t-T.smash;
    if(e<0){glow(out,gx,gy-40,40,[255,210,120],0.5*clamp01(t/150));return;}
    const k=clamp01(e/450);glow(out,gx,gy,40+60*k,[255,210,120],1-k);
    out.save();out.globalCompositeOperation='lighter';out.translate(gx,gy);out.scale(1,0.38);for(let r=0;r<3;r++){const q=clamp01((e-r*70)/500);out.strokeStyle=rgba([255,220,140],0.8*(1-q));out.lineWidth=5*(1-q)+0.8;out.beginPath();out.arc(0,0,10+230*q,0,TAU);out.stroke();}out.restore();
  },
};
