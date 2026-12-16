// 金手指实战测试（2026-12-16）：升级、一击必杀、经验加倍、战斗无敌、怪物不追人。
// 用法：[PLAIN=1 正式版] node pal-25d/tools/cheat_test.cjs <输出目录> [存档]   需要 pal-game 预览服务器（4173）
// 正式版没有 QA 开战接口，只测一次性项、不追人和菜单；测试版额外打三仗。
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs/promises'),path=require('path');
const ROOT=path.resolve(__dirname,'../..')+'/';
const OUT=process.argv[2],SAVE=process.argv[3]||ROOT+'pal-25d/qa/test-saves-2026-12-06/4.rpg',PLAIN=!!process.env.PLAIN;
(async()=>{const b=await chromium.launch({headless:true});try{
 await fs.mkdir(OUT,{recursive:true});
 const page=await b.newPage({viewport:{width:1920,height:1080}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:4173/app/full-game.html?test=1'+(PLAIN?'':'&qa=1'));
 await page.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:90000});
 await page.evaluate(()=>localStorage.removeItem('pal-cheats'));
 const key=async(k,settle=450)=>{await page.keyboard.press(k,{delay:120});await page.waitForTimeout(settle);};
 const save=await fs.readFile(SAVE);await page.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...save]);
 await page.locator('#start').click();
 await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await page.waitForTimeout(1000);await key('Enter',700);
 await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await page.waitForTimeout(3000);
 for(const k of ['ArrowDown','Enter','Enter'])await key(k,300);
 await page.waitForTimeout(3500);
 const st=()=>page.evaluate(()=>{Module._PAL_HD_ReadState();const s=Module.palNativeState;return {battle:s.inBattle,cash:s.cash,party:s.party.map(m=>({n:m.name,lv:m.level,hp:m.hp,maxHp:m.maxHp,mp:m.mp,maxMp:m.maxMp})),enemies:(s.enemies||[]).filter(e=>e.id).map(e=>e.hp),menu:Module.palMenuState?.kind||null};});
 const cheat=(op,arg=0)=>page.evaluate(([o,a])=>Module._PAL_HD_Cheat(o,a),[op,arg]);
 const report={build:PLAIN?'正式版':'测试版'};
 // 一次性项
 const s0=await st();
 report.cash=[s0.cash,(await cheat(1,10000),(await st()).cash)];
 await page.evaluate(()=>{Module._PAL_HD_ReadState();});
 const lv0=(await st()).party[0];await cheat(3,1);const lv1=(await st()).party[0];
 report.levelUp={before:lv0,after:lv1};
 const inv=async()=>page.evaluate(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.inventory.length;});
 const i0=await inv();await cheat(4);const i1=await inv();await cheat(5);const i2=await inv();report.items={before:i0,afterMed:i1,afterGu:i2};
 // 不追人
 const ch0=await cheat(10);await page.evaluate(()=>Module._PAL_HD_CheatTick(4));const ch1=await cheat(10);report.chaseRange=[ch0,ch1];
 // 菜单里打开金手指面板（真按键）
 await key('Escape',1200);for(let i=0;i<4;i++)await key('ArrowDown',250);await key('Enter',700);
 report.panelOpen=await page.evaluate(()=>!document.getElementById('cheat-panel').hidden);
 await page.screenshot({path:`${OUT}/panel.png`});await key('Escape',600);await key('Escape',900);
 if(!PLAIN){
  // 三仗：同一队怪（QA 队伍 6，蜜蜂），按回车自动打
  await page.evaluate(()=>{window.__f=0;window.__t=setInterval(()=>Module._PAL_HD_CheatTick(window.__f),100);});
  const fight=async(flags,tag)=>{
   await page.evaluate(f=>{window.__f=f;},flags);
   const ok=await page.evaluate(()=>Module._PAL_HD_QA_QueueBattle(6));let s=await st();
   for(let i=0;i<40&&!s.battle;i++){await page.waitForTimeout(300);s=await st();}
   await page.waitForTimeout(1500);const startEnemies=(await st()).enemies;let minHpPct=100,turns=0,shot=false;
   for(let i=0;i<120;i++){s=await st();if(!s.battle&&!s.menu&&i>3)break;
    for(const m of s.party)if(m.maxHp)minHpPct=Math.min(minHpPct,Math.round(m.hp/m.maxHp*100));
    if(s.menu==='battle-actions'){turns++;if(!shot){await page.screenshot({path:`${OUT}/${tag}.png`});shot=true;}}
    if(flags===1&&turns>12)await page.evaluate(()=>{window.__f=3;});   // 无敌那一仗：挨够打以后开一击必杀收尾
    await key('Enter',350);}
   return {ok,startEnemies,turns,minHpPct,exp:await cheat(9),end:(await st()).party[0]};
  };
  report.fightOneHit=await fight(2,'fight-onehit');
  report.fightOneHitExp2=await fight(10,'fight-exp2');
  report.fightInvincible=await fight(1,'fight-invincible');
  report.fightPlain=await fight(0,'fight-plain');
 }
 report.errors=errors;
 console.log(JSON.stringify(report,null,1));
 await fs.writeFile(`${OUT}/report.json`,JSON.stringify(report,null,1));
}finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1);});
