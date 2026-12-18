// 选敌人照原版（不列名字、敌人闪烁）＋点敌人直接攻击 的实测（2026-12-17）
// 用法：[MOBILE=1 W=844 H=390 ATB=1] node pal-25d/tools/target_tap_test.cjs <输出目录>   需要 pal-game 预览服务器（4173）；用正式版引擎
// 存档 5：苗人首领战前。一直按回车直到出现战斗指令。
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs/promises'),path=require('path');
const ROOT=path.resolve(__dirname,'../..')+'/',OUT=process.argv[2]||ROOT+'pal-25d/qa/target-tap-'+Date.now();
const W=+(process.env.W||1920),H=+(process.env.H||1080),MOBILE=!!process.env.MOBILE,ATB=!!process.env.ATB;
(async()=>{const b=await chromium.launch({headless:true});const rep={steps:[]};const log=(k,v)=>{rep.steps.push([k,v]);console.log(k,JSON.stringify(v));};
 try{await fs.mkdir(OUT,{recursive:true});
  const p=await b.newPage({viewport:{width:W,height:H},deviceScaleFactor:MOBILE?3:1,isMobile:MOBILE,hasTouch:MOBILE}),errors=[];p.on('pageerror',e=>errors.push(e.message));
  await p.goto('http://127.0.0.1:4173/app/full-game.html?test=1'+(ATB?'&atb=1':''));
  await p.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:90000});
  const bytes=await fs.readFile(ROOT+'pal-25d/qa/test-saves-2026-12-08/5.rpg');await p.evaluate(b=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(b)),[...bytes]);
  await p.locator('#start').click();
  const key=async(k,w=400)=>{await p.keyboard.press(k,{delay:130});await p.waitForTimeout(w);};
  await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await p.waitForTimeout(1000);await key('Enter',700);
  await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await p.waitForTimeout(3000);
  for(const k of ['ArrowDown','Enter','Enter'])await key(k,300);await p.waitForTimeout(3000);
  const st=()=>p.evaluate(()=>{Module._PAL_HD_ReadState();const s=Module.palNativeState,m=Module.palMenuState;return {battle:s.inBattle,menu:m?.kind||null,items:(m?.items||[]).map(i=>({i:i.index,t:i.text,x:i.x,y:i.y})),sel:m?.selected,enemies:(s.enemies||[]).filter(e=>e.id).map(e=>({i:e.index,hp:e.hp,x:e.x,y:e.y,n:e.name}))};});
  let s;for(let i=0;i<80;i++){s=await st();if(s.battle&&s.menu==='battle-actions')break;await key('Enter',380);}
  log('actions',s);await p.screenshot({path:`${OUT}/1-指令.png`});
  // 选目标：看面板是否只剩“返回”，连拍两张看闪烁
  await key('Enter',500);s=await st();log('target',s);
  const vis=await p.evaluate(()=>{const r=document.getElementById('menu-shell');const v=el=>el&&el.offsetParent!==null&&getComputedStyle(el).display!=='none';return {shell:!r.hidden,enemyTarget:r.dataset.enemyTarget,list:v(r.querySelector('.menu-list')),back:v(r.querySelector('.menu-back')),backRect:r.querySelector('.menu-back')?.getBoundingClientRect().toJSON()};});
  log('targetDom',vis);
  log('blink',await p.evaluate(async()=>{const c=document.getElementById('hd-screen'),g=c.getContext('2d'),m=Module.palMenuState,it=m.items.find(i=>i.index===m.selected);
   const x=Math.round((it.x-14)/320*c.width),y=Math.round((it.y-50)/200*c.height),w=Math.round(28/320*c.width),h=Math.round(44/200*c.height),out=[];
   for(let f=0;f<24;f++){await new Promise(r=>requestAnimationFrame(r));const d=g.getImageData(x,y,w,h).data;let s=0;for(let i=0;i<d.length;i+=4)s+=d[i]+d[i+1]+d[i+2];out.push(Math.round(s/(d.length/4)/3));}return out;}));
  await p.screenshot({path:`${OUT}/2-选敌人a.png`});await p.waitForTimeout(90);await p.screenshot({path:`${OUT}/2-选敌人b.png`});
  await key('Escape',600);s=await st();log('afterEsc',s);
  // 指令阶段直接点一个敌人（挑体力最多的那个，屏幕坐标＝原版坐标按画布缩放）
  const foe=s.enemies.filter(e=>e.hp>0).sort((a,b)=>b.hp-a.hp)[0];
  const rect=await p.evaluate(()=>document.getElementById('hd-screen').getBoundingClientRect().toJSON());
  const cx=rect.left+foe.x/320*rect.width,cy=rect.top+(foe.y-22)/200*rect.height;log('tap',{foe,cx,cy});
  const actor=()=>p.evaluate(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.battle?.actor;});
  let lastActor=await actor();
  if(MOBILE)await p.touchscreen.tap(cx,cy);else await p.mouse.click(cx,cy);
  const seen=[];
  for(let i=0;i<30;i++){
    await p.waitForTimeout(250);
    const q=await st();
    seen.push([q.menu,q.sel,q.enemies.map(e=>e.hp).join('/')]);
    if(i===2)await p.screenshot({path:`${OUT}/3-点敌人后.png`});
    // 回合制全员下令才结算。让后续队员防御，只有点击的角色能贡献普通攻击伤害。
    if(!ATB && q.menu==='battle-actions'){
      const current=await actor();
      if(current>lastActor){
        lastActor=current;
        log('defend',current);
        await key('d',400);
      }
    }
  }
  log('afterTap',seen);
  const after=(await st()).enemies.find(e=>e.i===foe.i);log('foeHp',{before:foe.hp,after:after?.hp});
  rep.ok=Boolean(!vis.list&&vis.back&&after&&after.hp<foe.hp&&!errors.length);
  rep.errors=errors;log('result',{ok:rep.ok,errors});
  if(!rep.ok)process.exitCode=1;
 }finally{await fs.writeFile(OUT+'/report.json',JSON.stringify(rep,null,1));await b.close();}})();
