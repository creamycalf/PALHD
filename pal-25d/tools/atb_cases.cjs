// 身法槽战斗补测（2026-12-09，Claude）。需先运行 node tools/server.mjs（端口 4173），用身法槽 QA 版（?qa=1&atb=1）。
// 用法：node pal-25d/tools/atb_cases.cjs <case>
//   flee   ：李逍遥一人打蜜蜂，轮到就 其他→逃跑，直到离开战斗
//   auto   ：李逍遥一人打蜜蜂，第一次轮到选 其他→自动，之后不再按键，看能否自己打完
//   status ：四人（QA 加入，满血）打蜜蜂；开战即给 李逍遥昏睡3、灵儿混乱3、月如封咒3、巫后中毒（赤毒），蜜蜂1昏睡3、蜜蜂2混乱3；
//            蜜蜂血量调到 3000，前 24 次轮到都选防御，之后攻击；每次采样记录各状态剩余回合
//   buffs  ：同上，改为 李逍遥加速3、灵儿狂暴3、月如护体3、巫后双击3
//   boss   ：读进度五（四人，苗人首领），轮到就攻击，逐 100ms 记录敌人身法槽，数每个敌人出手次数
// 结果：pal-25d/qa/atb-cases-2026-12-09/<case>/（log.json＋截图）
// 2026-12-09 起高清主指令一排、只认左右键：从“攻击”按 ← 绕到“其他”
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises');
const ROOT='F:/aiworkspace/codexworkspace/rea/PAL/';
const CASE=process.argv[2]||'flee',OUT=ROOT+'pal-25d/qa/atb-cases-2026-12-09/'+CASE+'/';
const ST={confused:0,sleep:2,silence:3,bravery:5,protect:6,haste:7,dual:8};
(async()=>{const b=await chromium.launch({headless:true});try{
 await fs.rm(OUT,{recursive:true,force:true});await fs.mkdir(OUT,{recursive:true});
 const p=await b.newPage({viewport:{width:1440,height:900}}),errors=[];p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
 await p.goto('http://127.0.0.1:4173/app/full-game.html?test=1&qa=1&atb=1');await p.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:90000});
 const boss=CASE==='boss';
 const save=await fs.readFile(ROOT+(boss?'pal-25d/qa/test-saves-2026-12-08/5.rpg':'engine/qa-opening-save.rpg'));
 await p.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...save]);await p.locator('#start').click();
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await p.waitForTimeout(1000);await p.keyboard.press('Enter',{delay:180});
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await p.waitForTimeout(3000);
 const key=async(k,w=260)=>{await p.keyboard.press(k,{delay:120});await p.waitForTimeout(w);};
 for(const k of ['ArrowDown','Enter','Enter'])await key(k,300);
 await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.inMainGame&&Module.palNativeState.scene>0;},{},{timeout:30000});
 if(!boss){
  const party=CASE==='status'||CASE==='buffs';
  const ok=await p.evaluate(party=>{if(party){Module._PAL_HD_QA_AddMember(1);Module._PAL_HD_QA_AddMember(2);Module._PAL_HD_QA_AddMember(3);}return Module._PAL_HD_QA_PrepareMagic(345,6)&&Module._PAL_HD_QA_QueueBattle(6);},party);
  if(!ok)throw Error('QA queue battle failed');
 }else{for(let i=0;i<40;i++){const inB=await p.evaluate(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.inBattle;});if(inB)break;await key('Enter',400);}}
 await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.inBattle;},{},{timeout:30000});
 await p.waitForTimeout(700);
 let applied=null;
 if(boss)applied={dualMove:await p.evaluate(()=>{Module._PAL_HD_ReadState();const i=(Module.palNativeState.enemies||[]).findIndex(e=>e.hp===800);return [i,Module._PAL_HD_ATB_QA_Status(100+i,97,2)];})};   // 首领（800 血）设成必定连动
 if(CASE==='status'||CASE==='buffs')await p.evaluate(()=>{for(let i=0;i<5;i++)Module._PAL_HD_ATB_QA_Status(100+i,98,3000);});   // 蜜蜂血量调到 3000，拖长战斗看状态到期
 if(CASE==='status')applied=await p.evaluate(S=>{const f=Module._PAL_HD_ATB_QA_Status;return {p0sleep:f(0,S.sleep,3),p1conf:f(1,S.confused,3),p2sil:f(2,S.silence,3),p3poison:f(3,99,0x227),e0sleep:f(100,S.sleep,3),e1conf:f(101,S.confused,3)};},ST);
 if(CASE==='buffs')applied=await p.evaluate(S=>{const f=Module._PAL_HD_ATB_QA_Status;return {p0haste:f(0,S.haste,3),p1brave:f(1,S.bravery,3),p2prot:f(2,S.protect,3),p3dual:f(3,S.dual,3)};},ST);
 const snap=()=>p.evaluate(([S,track])=>{Module._PAL_HD_ReadState();const s=Module.palNativeState,f=Module._PAL_HD_ATB_QA_Status;const st={};
   if(track&&s.inBattle){for(let i=0;i<(s.party||[]).length;i++)st['p'+i]=Object.fromEntries(Object.entries(S).map(([k,v])=>[k,f(i,v,-1)]).filter(x=>x[1]>0));
     (s.enemies||[]).forEach((e,i)=>{if(e.hp&&e.hp<32768)st['e'+i]=Object.fromEntries(Object.entries(S).map(([k,v])=>[k,f(100+i,v,-1)]).filter(x=>x[1]>0));});}
   return {t:Math.round(performance.now()),inBattle:s.inBattle,result:s.battle?.result,p:(s.battle?.players||[]).map(x=>[x.meter,x.state]),hp:(s.party||[]).map(m=>m.hp),e:(s.enemies||[]).map(e=>[e.meter,e.state,e.hp]),st};},[ST,CASE==='status'||CASE==='buffs']);
 const log=[],acts=[];let shots=0,turns=0,autoOn=false,idleSince=null;
 const shot=async name=>{await p.screenshot({path:OUT+String(shots++).padStart(2,'0')+'-'+name+'.png'});};
 await shot('start');
 for(let i=0;i<900;i++){
  const s=await snap();log.push(s);if(!s.inBattle)break;
  const ready=s.p.findIndex(x=>x[1]===1);
  if(ready>=0&&!autoOn){
   turns++;acts.push({t:s.t,who:ready,turn:turns});
   if(turns<=3||turns%6===0)await shot('ready-p'+ready+'-t'+turns);
   if(CASE==='flee'){await key('ArrowLeft');await key('Enter',400);await shot('misc-menu');for(let k=0;k<3;k++)await key('ArrowDown',200);await shot('flee-pick');await key('Enter',600);}
   else if(CASE==='auto'){await key('ArrowLeft');await key('Enter',400);for(let k=0;k<2;k++)await key('ArrowDown',200);await shot('auto-pick');await key('Enter',600);autoOn=true;}
   else if((CASE==='status'||CASE==='buffs')&&turns<=24){await key('d',500);}   // D 键＝防御（菜单会记住上次位置，按方向键容易误选“围攻”）
   else {await key('Enter');await key('Enter');}
   continue;
  }
  if(boss&&s.result===1001&&i%4===0)await key('Enter',150);   // 首领战开打前的对话要按键推进
  if((CASE==='status'||CASE==='buffs')&&turns>24&&!s.p.some(x=>x[1]===1)&&i%5===0){}
  if(autoOn&&ready>=0){if(idleSince===null)idleSince=s.t;else if(s.t-idleSince>4000){await shot('auto-stuck');break;}}else idleSince=null;
  if(i%25===10&&shots<30)await shot('wait');
  await p.waitForTimeout(boss?100:180);
 }
 await p.waitForTimeout(800);await shot('end');
 const after=await p.evaluate(()=>{Module._PAL_HD_ReadState();const s=Module.palNativeState;return {scene:s.scene,inBattle:s.inBattle,main:s.inMainGame,party:s.party.map(m=>m.name+' '+m.hp+'/'+m.maxHp)};});
 // 汇总
 const enemyActs=[];for(let i=1;i<log.length;i++){const a=log[i-1],c=log[i];c.e.forEach((x,j)=>{const y=a.e[j];if(y&&y[1]!==2&&x[1]===2)enemyActs.push({t:c.t,enemy:j});});}
 const perEnemy={};enemyActs.forEach(x=>perEnemy[x.enemy]=(perEnemy[x.enemy]||0)+1);
 const playerActs={};acts.forEach(x=>playerActs[x.who]=(playerActs[x.who]||0)+1);
 const stTimeline=log.filter((s,i)=>i===0||JSON.stringify(s.st)!==JSON.stringify(log[i-1].st)).map(s=>({t:s.t,st:s.st,hp:s.hp}));
 let longestFrozen=0,last=null;for(const s of log){const sig=JSON.stringify([s.p,s.e]);if(sig===last?.sig){longestFrozen=Math.max(longestFrozen,s.t-last.t0);}else last={sig,t0:s.t};}
 const res={case:CASE,applied,turns,playerActs,enemyActs:perEnemy,battleEnded:!log.at(-1)?.inBattle,result:log.at(-2)?.result,after,longestNoChangeMs:longestFrozen,errors};
 await fs.writeFile(OUT+'log.json',JSON.stringify({res,stTimeline,acts,enemyActs,log},null,1));console.log(JSON.stringify(res));
 if(stTimeline.length>1)console.log('status timeline',JSON.stringify(stTimeline.slice(0,24)));
}finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1);});
