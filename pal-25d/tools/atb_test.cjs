// 身法槽战斗（?atb=1）高清游戏实测（2026-12-08，Claude）。需先运行 node tools/server.mjs（端口 4173）。
// 用法：node pal-25d/tools/atb_test.cjs [标签] [coop|four|fourcoop] [宽x高]
//   four：第四人默认巫后（角色 3），环境变量 FOURTH=4 换阿奴；用试玩入口 _PAL_HD_ATB_JoinFour 补成四人（李逍遥、灵儿、月如、阿奴），验证四人站位和状态框；fourcoop 改用 QA 加人（满血，濒死不能合击），谁先轮到谁放四人合击。
//   默认：李逍遥一人打三只蜜蜂（敌队 6、战场 6），轮到就普通攻击，记录每 200ms 的身法槽，截整页图。
//   coop：再加灵儿、月如入队，第一次轮到李逍遥时放合击，检查合击后队友的槽有没有被清零。
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises');
const ROOT='F:/aiworkspace/codexworkspace/rea/PAL/';
const tag=process.argv[2]||'atb',mode=process.argv[3]||'',coop=mode.endsWith('coop'),four=mode.startsWith('four'),[VW,VH]=(process.argv[4]||'1440x900').split('x').map(Number);
const OUT=ROOT+'pal-25d/qa/atb-2026-12-08/'+tag+'/';
(async()=>{const b=await chromium.launch({headless:true});try{
 await fs.rm(OUT,{recursive:true,force:true});await fs.mkdir(OUT,{recursive:true});
 const p=await b.newPage({viewport:{width:VW,height:VH}}),errors=[];p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
 await p.goto('http://127.0.0.1:4173/app/full-game.html?test=1&qa=1&atb=1');await p.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:90000});
 const save=await fs.readFile(ROOT+'engine/qa-opening-save.rpg');
 await p.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...save]);await p.locator('#start').click();
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await p.waitForTimeout(1000);await p.keyboard.press('Enter',{delay:180});
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await p.waitForTimeout(3000);
 const key=async k=>{await p.keyboard.press(k,{delay:130});await p.waitForTimeout(300);};for(const k of ['ArrowDown','Enter','Enter'])await key(k);
 await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.scene===2&&Module.palNativeState.inMainGame;},{},{timeout:30000});
 await p.evaluate(r=>{Module.palFourth=r;},Number(process.env.FOURTH||3));
 const ok=await p.evaluate(([coop,four])=>{if(four&&!coop){Module.palFourJoined=Module._PAL_HD_ATB_JoinFour(Module.palFourth);}else if(coop){Module._PAL_HD_QA_AddMember(1);Module._PAL_HD_QA_AddMember(2);if(four)Module._PAL_HD_QA_AddMember(Module.palFourth);}return Module._PAL_HD_QA_PrepareMagic(345,6)&&Module._PAL_HD_QA_QueueBattle(6);},[coop,four]);
 if(four){const party=await p.evaluate(()=>{Module._PAL_HD_ReadState();return {joined:Module.palFourJoined,party:Module.palNativeState.party.map(m=>({name:m.name,role:m.role,hp:m.hp,maxHp:m.maxHp,level:m.level,avatar:m.avatar,battleSprite:m.battleSprite}))};});console.log('four party',JSON.stringify(party));}
 if(!ok)throw Error('QA queue battle failed');
 await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.inBattle;},{},{timeout:30000});
 const snap=()=>p.evaluate(()=>{Module._PAL_HD_ReadState();const s=Module.palNativeState;return {t:Math.round(performance.now()),inBattle:s.inBattle,atb:!!s.battle?.atb,p:(s.battle?.players||[]).map(x=>[x.meter,x.state]),hp:(s.party||[]).map(x=>x.hp),e:(s.enemies||[]).map(x=>[x.meter,x.state,x.hp])};});
 const log=[];let shots=0,acted=0,coopDone=false,before=null;
 const shot=async name=>{await p.screenshot({path:OUT+String(shots++).padStart(2,'0')+'-'+name+'.png'});};
 await p.waitForTimeout(600);await shot('start');
 for(let i=0;i<220;i++){
  const s=await snap();log.push(s);if(!s.inBattle)break;
  const ready=s.p.findIndex(x=>x[1]===1);
  if(ready>=0){
   if(acted<3)await shot('ready-p'+ready);
   if(coop&&!coopDone&&(four||ready===0)){before=s;await key('ArrowRight');await key('Enter');await key('Enter');await key('Enter');coopDone=true;await p.waitForTimeout(200);await shot('coop-cast');}
   else {await key('Enter');await key('Enter');}
   acted++;await p.waitForTimeout(150);continue;
  }
  if(i%15===5&&shots<14)await shot('charge');
  await p.waitForTimeout(200);
 }
 await shot('end');
 // 检查
 const frozen=[];   // 有人待指令时，其他人的槽是否不动
 for(let i=1;i<log.length;i++){const a=log[i-1],c=log[i];if(a.p.some(x=>x[1]===1)&&c.p.some(x=>x[1]===1)){const moved=c.p.some((x,j)=>x[1]===0&&x[0]!==a.p[j][0])||c.e.some((x,j)=>x[2]>0&&a.e[j]&&x[0]>a.e[j][0]);if(moved)frozen.push(i);}}
 let coopCheck=null;
 if(before){const after=log.find(s=>s.t>before.t+300&&s.p.length>1);coopCheck={before:before.p,after:after?.p,caster:before.p.findIndex(x=>x[1]===1),note:'合击后只有发起者的槽清零，其余队友的槽应接近合击前'};}
 const res={tag,mode,viewport:[VW,VH],samples:log.length,acted,atbExported:log.some(s=>s.atb),meterMovedWhileWaiting:frozen.length,coopCheck,battleEnded:!log.at(-1)?.inBattle,errors};
 await fs.writeFile(OUT+'log.json',JSON.stringify({res,log},null,1));console.log(JSON.stringify(res));
}finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1);});
