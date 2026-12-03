const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert=require('node:assert/strict'),fs=require('node:fs/promises');
(async()=>{const b=await chromium.launch({headless:true});try{const p=await b.newPage();const url='http://127.0.0.1:4173/app/full-game.html?trial=pre-suzhou&test=1';
await p.goto(url);await p.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:60000});
const r=await p.evaluate(()=>({mount:Module.FS.lookupPath('/data',{follow:true}).node.mount.mountpoint,slots:[1,2,3,4,5].map(n=>{const bytes=Module.FS.readFile('/data/'+n+'.rpg');return {slot:n,scene:bytes[8]+bytes[9]*256,size:bytes.length};})}));assert.equal(r.mount,'/trial-pre-suzhou');assert.deepEqual(r.slots.map(s=>s.scene),[19,12,15,5,22]);
await p.evaluate(async()=>{Module.FS.writeFile('/data/trial-marker',new Uint8Array([7]));await new Promise((a,z)=>Module.FS.syncfs(false,e=>e?z(e):a()));});
await p.reload();await p.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:60000});assert.equal(await p.evaluate(()=>Module.FS.readFile('/data/trial-marker')[0]),7);
await p.locator('#start').click();await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:30000});await p.waitForTimeout(1000);await p.keyboard.press('Enter',{delay:140});await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:30000});await p.waitForTimeout(2700);
for(const k of ['ArrowDown','Enter','Enter']){await p.keyboard.press(k,{delay:140});await p.waitForTimeout(500);}
await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.scene===19&&Module.palNativeState.inMainGame;},{},{timeout:30000});await p.waitForTimeout(1500);
await p.screenshot({path:'qa/character-fixes/2026-11-26-character15-pre-suzhou/trial-slot-one.png'});
await p.goto('http://127.0.0.1:4173/app/full-game.html?test=1');await p.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:60000});assert.equal(await p.evaluate(()=>Module.FS.analyzePath('/data/trial-marker').exists),false);assert.equal(await p.evaluate(()=>Module.FS.analyzePath('/data/1.rpg').exists),false);
await fs.writeFile('qa/character-fixes/2026-11-26-character15-pre-suzhou/trial-verification.json',JSON.stringify({slots:r.slots,independentStorage:true,persistencePassed:true,slotOneLoadedScene:19,normalSaveSpaceUntouched:true},null,2));console.log('PASS five trial saves, persistence, original slot load and separate normal saves.');}finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1;});

