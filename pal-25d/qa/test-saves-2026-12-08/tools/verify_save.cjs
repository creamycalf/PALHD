const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises');const [SAVE,OUT,URLQ]=process.argv.slice(2);
(async()=>{const b=await chromium.launch({headless:true});try{await fs.mkdir(OUT,{recursive:true});
 const p=await b.newPage({viewport:{width:1440,height:900}}),errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.goto('http://127.0.0.1:4173/app/full-game.html?test=1&qa=1&'+URLQ);await p.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:90000});
 const save=await fs.readFile(SAVE);await p.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...save]);await p.locator('#start').click();
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await p.waitForTimeout(1000);await p.keyboard.press('Enter',{delay:180});
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await p.waitForTimeout(3000);
 for(const k of ['ArrowDown','Enter','Enter']){await p.keyboard.press(k,{delay:130});await p.waitForTimeout(300);}
 const st=()=>p.evaluate(()=>{Module._PAL_HD_ReadState();const s=Module.palNativeState;return {scene:s.scene,x:s.x,y:s.y,inBattle:s.inBattle,main:s.inMainGame,party:s.party.map(m=>m.name+' '+m.hp+'/'+m.maxHp)};});
 await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.inMainGame&&Module.palNativeState.scene>0;},{},{timeout:30000});
 console.log('after load',JSON.stringify(await st()));await p.waitForTimeout(800);await p.screenshot({path:OUT+'/a-loaded.png'});
 let t0=Date.now(),s;for(let i=0;i<120;i++){s=await st();if(s.inBattle)break;await p.keyboard.press('Enter',{delay:100});await p.waitForTimeout(400);}
 console.log('battle?',s.inBattle,'after',Math.round((Date.now()-t0)/1000),'s',JSON.stringify(s));await p.waitForTimeout(1500);await p.screenshot({path:OUT+'/b-battle.png'});
 // 打几回合：轮到就攻击
 for(let i=0;i<150;i++){const r=await p.evaluate(()=>{Module._PAL_HD_ReadState();const s=Module.palNativeState;return {b:s.inBattle,ready:(s.battle?.players||[]).findIndex(x=>x.state===1)};});if(!r.b)break;if(r.ready>=0){await p.keyboard.press('Enter',{delay:130});await p.waitForTimeout(300);await p.keyboard.press('Enter',{delay:130});await p.waitForTimeout(300);}else{await p.keyboard.press('Enter',{delay:80});await p.waitForTimeout(250);}}
 console.log('end',JSON.stringify(await st()),'errors',errors);await p.screenshot({path:OUT+'/c-end.png'});
}finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1);});
