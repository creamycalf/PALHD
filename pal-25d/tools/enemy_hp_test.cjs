// 敌人血量显示实测（2026-12-16）：普通战（QA 蜜蜂，打两下看掉血和残影）＋ Boss 战（测试存档 5，苗人首领，看上方大血条）。
// 用法：[W=1920 H=1080 MOBILE=1 ATB=1] node pal-25d/tools/enemy_hp_test.cjs <输出目录>   需要 pal-game 预览服务器（4173）
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs/promises'),path=require('path');
const ROOT=path.resolve(__dirname,'../..')+'/',OUT=process.argv[2];
const W=+(process.env.W||1920),H=+(process.env.H||1080),MOBILE=!!process.env.MOBILE,ATB=!!process.env.ATB;
async function boot(b,save){
 const p=await b.newPage({viewport:{width:W,height:H},deviceScaleFactor:MOBILE?3:1,isMobile:MOBILE,hasTouch:MOBILE}),errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.goto('http://127.0.0.1:4173/app/full-game.html?test=1'+(process.env.PLAIN?'':'&qa=1')+(ATB?'&atb=1':''));
 await p.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:90000});
 const bytes=await fs.readFile(save);await p.evaluate(b=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(b)),[...bytes]);
 await p.locator('#start').click();
 const key=async(k,w=400)=>{await p.keyboard.press(k,{delay:130});await p.waitForTimeout(w);};
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await p.waitForTimeout(1000);await key('Enter',700);
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await p.waitForTimeout(3000);
 for(const k of ['ArrowDown','Enter','Enter'])await key(k,300);
 await p.waitForTimeout(3000);return {p,errors,key};
}
const st=p=>p.evaluate(()=>{Module._PAL_HD_ReadState();const s=Module.palNativeState;return {battle:s.inBattle,boss:s.battle?.boss,menu:Module.palMenuState?.kind||null,enemies:(s.enemies||[]).filter(e=>e.id).map(e=>({n:e.name,hp:e.hp,max:e.maxHp,x:e.x,y:e.y}))};});
(async()=>{const b=await chromium.launch({headless:true});const rep={};try{
 await fs.mkdir(OUT,{recursive:true});
 // 普通战（正式版没有 QA 开战接口，PLAIN=1 时跳过）
 if(!process.env.PLAIN){const {p,errors,key}=await boot(b,ROOT+'pal-25d/qa/test-saves-2026-12-06/4.rpg');
  await p.evaluate(()=>{Module._PAL_HD_QA_AddMember(1);Module._PAL_HD_QA_AddMember(2);Module._PAL_HD_QA_AddMember(3);Module._PAL_HD_QA_PrepareMagic(328,6);return Module._PAL_HD_QA_QueueBattle(6);});   // 四人：底部四个状态框都出来
  await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.inBattle;},{},{timeout:30000});await p.waitForTimeout(2000);
  rep.normalStart=await st(p);await p.screenshot({path:`${OUT}/normal-0.png`});
  // 连拍：每按一次回车拍一张（选目标、伤害数字、放招都会被拍到）
  for(let i=0;i<24;i++){const s=await st(p);if(!s.battle)break;await key('Enter',260);await p.screenshot({path:`${OUT}/normal-s${String(i).padStart(2,'0')}.png`});}
  rep.normalEnd=await st(p);rep.normalErrors=errors;await p.close();}
 // Boss 战：存档 5 在苗人首领前，按回车推进到开战
 {const {p,errors,key}=await boot(b,ROOT+'pal-25d/qa/test-saves-2026-12-08/5.rpg');
  for(let i=0;i<40;i++){const s=await st(p);if(s.battle)break;await key('Enter',400);}
  await p.waitForTimeout(2500);rep.bossStart=await st(p);await p.screenshot({path:`${OUT}/boss-0.png`});
  for(let i=0;i<+(process.env.BOSSN||16);i++){await key('Enter',380);if(i>=+(process.env.BOSSFROM||0))await p.screenshot({path:`${OUT}/boss-s${String(i).padStart(2,'0')}.png`});}
  rep.bossMid=await st(p);rep.bossErrors=errors;await p.close();}
 console.log(JSON.stringify(rep,null,1));await fs.writeFile(`${OUT}/report.json`,JSON.stringify(rep,null,1));
}finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1);});
