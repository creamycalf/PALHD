// 战斗主指令一排玉章的左右键操作测试（2026-12-09，Claude）。需 node tools/server.mjs。
// 用法：node pal-25d/tools/atb_rowkeys.cjs [atb=1|x=1]   （默认身法槽版；x=1 为正式版）
// 三人满血（QA 加入，合击可用）打蜜蜂；第一次轮到时按四宫格走一圈 → ↓ ← ↑ ↓ → ↑ ←（2026-12-09 改四宫格），记录每步选中项，最后选回攻击出手，打完。
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises');
const ROOT='F:/aiworkspace/codexworkspace/rea/PAL/',Q=process.argv[2]||'atb=1',OUT=ROOT+'pal-25d/qa/battle-ui-2026-12-09/rowkeys-'+Q.replace('=','')+'/';
(async()=>{const b=await chromium.launch({headless:true});try{
 await fs.rm(OUT,{recursive:true,force:true});await fs.mkdir(OUT,{recursive:true});
 const p=await b.newPage({viewport:{width:1440,height:900}}),errors=[];p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
 await p.goto('http://127.0.0.1:4173/app/full-game.html?test=1&qa=1&'+Q);await p.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:90000});
 const save=await fs.readFile(ROOT+'engine/qa-opening-save.rpg');await p.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...save]);await p.locator('#start').click();
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await p.waitForTimeout(1000);await p.keyboard.press('Enter',{delay:180});
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await p.waitForTimeout(3000);
 const key=async(k,w=450)=>{await p.keyboard.press(k,{delay:110});await p.waitForTimeout(w);};
 for(const k of ['ArrowDown','Enter','Enter'])await key(k,300);
 await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.scene===2&&Module.palNativeState.inMainGame;},{},{timeout:30000});
 await p.evaluate(()=>{Module._PAL_HD_QA_AddMember(1);Module._PAL_HD_QA_AddMember(2);Module._PAL_HD_QA_PrepareMagic(345,6);Module._PAL_HD_QA_QueueBattle(6);});
 const menu=()=>p.evaluate(()=>{const m=Module.palMenuState;const sh=document.querySelector('#menu-shell');return m&&!sh.hidden?{kind:m.kind,sel:m.items?.find((it,i)=>(it.index??i)===m.selected)?.text,items:m.items?.map(i=>i.text+(i.enabled===false?'(灰)':''))}:null;});
 await p.waitForFunction(()=>{const m=Module.palMenuState;return m&&m.kind==='battle-actions'&&!document.querySelector('#menu-shell').hidden;},{},{timeout:60000});
 await p.waitForTimeout(400);const steps=[{key:'开始',...await menu()}];
 for(const k of ['ArrowRight','ArrowDown','ArrowLeft','ArrowUp','ArrowDown','ArrowRight','ArrowUp','ArrowLeft']){await key(k);const m=await menu();steps.push({key:k,kind:m?.kind,sel:m?.sel});if(k==='ArrowRight'&&steps.length===2)await p.screenshot({path:OUT+'right1.png'});}
 await p.screenshot({path:OUT+'after-keys.png'});
 // 选回攻击并出手，之后轮到就回车，打完
 for(let i=0;i<6;i++){const m=await menu();if(m?.sel==='攻击')break;await key(['合击','其他'].includes(m?.sel)?'ArrowUp':'ArrowLeft');}
 await key('Enter');await key('Enter');
 const placed=[];   // 面板是否跟着轮到的人走：记录每次主指令出现时的 actor 和面板中心相对画面的位置
 for(let i=0;i<400;i++){const r=await p.evaluate(()=>{Module._PAL_HD_ReadState();const s=Module.palNativeState,m=Module.palMenuState,sh=document.querySelector('#menu-shell');const box=sh.getBoundingClientRect(),host=sh.offsetParent?.getBoundingClientRect();return {b:s.inBattle,menu:!sh.hidden&&m?.kind==='battle-actions'&&m.items?.[0]?.text==='攻击',actor:s.battle?.actor,cx:host?Math.round((box.left+box.width/2-host.left)/host.width*320):null};});if(!r.b)break;
  if(r.menu&&placed.length<6&&placed.at(-1)?.actor!==r.actor){await p.waitForTimeout(250);placed.push({actor:r.actor,centerX320:r.cx,expect:91+77*r.actor+38});await p.screenshot({path:OUT+'actor'+r.actor+'-'+placed.length+'.png'});}
  await p.keyboard.press('Enter',{delay:100});await p.waitForTimeout(300);}
 console.log('placed',JSON.stringify(placed));
 console.log(JSON.stringify({Q,steps,errors}));
}finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1);});
