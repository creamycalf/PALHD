// 四人存档后读档补测（2026-12-09，Claude）。需 node tools/server.mjs。
// 阶段一：开场存档 → 四人试玩入口补成四人 → 游戏内菜单 Esc→系统→存档→第 3 格 存档 → 取出 /data/3.rpg
// 阶段二：新开页面（不带 four 参数），把 3.rpg 放进去 → 读第 3 格 → 检查仍是四人 → 打一场蜜蜂
// 用法：node pal-25d/tools/atb_saveload.cjs [探路按键，逗号分隔]
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises');
const ROOT='F:/aiworkspace/codexworkspace/rea/PAL/',OUT=ROOT+'pal-25d/qa/atb-cases-2026-12-09/saveload/';
const SAVEKEYS=(process.argv[2]||'Escape,ArrowUp,Enter,Enter,ArrowDown,ArrowDown,Enter').split(',');
async function boot(b,saveBytes,slotKeys){
 const p=await b.newPage({viewport:{width:1440,height:900}}),errors=[];p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
 await p.goto('http://127.0.0.1:4173/app/full-game.html?test=1&qa=1&atb=1');await p.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:90000});
 await p.evaluate(([n,bytes])=>Module.FS.writeFile('/data/'+n+'.rpg',new Uint8Array(bytes)),saveBytes);await p.locator('#start').click();
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await p.waitForTimeout(1000);await p.keyboard.press('Enter',{delay:180});
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await p.waitForTimeout(3000);
 for(const k of slotKeys){await p.keyboard.press(k,{delay:130});await p.waitForTimeout(350);}
 await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.inMainGame&&Module.palNativeState.scene>0;},{},{timeout:30000});
 return {p,errors};
}
const st=p=>p.evaluate(()=>{Module._PAL_HD_ReadState();const s=Module.palNativeState;return {scene:s.scene,inBattle:s.inBattle,main:s.inMainGame,party:s.party.map(m=>m.name+' Lv'+m.level+' '+m.hp+'/'+m.maxHp)};});
(async()=>{const b=await chromium.launch({headless:true});try{
 await fs.rm(OUT,{recursive:true,force:true});await fs.mkdir(OUT,{recursive:true});
 const open=await fs.readFile(ROOT+'engine/qa-opening-save.rpg');
 // 阶段一
 let {p,errors}=await boot(b,[1,[...open]],['ArrowDown','Enter','Enter']);
 console.log('joined',await p.evaluate(()=>Module._PAL_HD_ATB_JoinFour(3)));await p.waitForTimeout(1500);
 const before=await st(p);console.log('before save',JSON.stringify(before));await p.screenshot({path:OUT+'a0-four.png'});
 let n=1;for(const k of SAVEKEYS){await p.keyboard.press(k,{delay:130});await p.waitForTimeout(700);await p.screenshot({path:OUT+'a'+(n++)+'-'+k+'.png'});}
 await p.waitForTimeout(1200);
 const files=await p.evaluate(()=>Module.FS.readdir('/data').filter(f=>/\d\.rpg$/.test(f)));console.log('save files',files);
 if(!files.includes('3.rpg')){console.log('NO 3.rpg; errors',errors);return;}
 const saved=await p.evaluate(()=>[...Module.FS.readFile('/data/3.rpg')]);await fs.writeFile(OUT+'3.rpg',Buffer.from(saved));
 console.log('nPartyMember field',Buffer.from(saved).readUInt16LE(6),'errors',errors);await p.close();
 // 阶段二：读第 3 格（开始菜单：读档 → 第 3 格）
 ({p,errors}=await boot(b,[3,saved],['ArrowDown','Enter','ArrowDown','ArrowDown','Enter']));
 await p.waitForTimeout(1500);const after=await st(p);console.log('after load',JSON.stringify(after));await p.screenshot({path:OUT+'b0-loaded.png'});
 await p.evaluate(()=>Module._PAL_HD_QA_QueueBattle(6));
 await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.inBattle;},{},{timeout:30000});await p.waitForTimeout(800);await p.screenshot({path:OUT+'b1-battle.png'});
 let turns=0;for(let i=0;i<500;i++){const r=await p.evaluate(()=>{Module._PAL_HD_ReadState();const s=Module.palNativeState;return {b:s.inBattle,n:(s.battle?.players||[]).length,ready:(s.battle?.players||[]).findIndex(x=>x.state===1)};});if(!r.b)break;if(i===0)console.log('battle players',r.n);if(r.ready>=0){turns++;await p.keyboard.press('Enter',{delay:120});await p.waitForTimeout(250);await p.keyboard.press('Enter',{delay:120});await p.waitForTimeout(250);}else await p.waitForTimeout(200);}
 await p.waitForTimeout(1500);await p.screenshot({path:OUT+'b2-end.png'});
 console.log(JSON.stringify({before:before.party,after:after.party,same:JSON.stringify(before.party.map(x=>x.split(' ')[0]))===JSON.stringify(after.party.map(x=>x.split(' ')[0])),turns,end:await st(p),errors}));
}finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1);});
