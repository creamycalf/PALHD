// Isolated visual QA: only the test browser's copy of the native save changes.
// Product data, scripts and actual user saves are never written by this tool.
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises'),assert=require('node:assert/strict');
const [scene,map,x,y]=process.argv.slice(2).map(Number);
const role=process.argv[6]===undefined?null:Number(process.argv[6]);
if(role!==null&&(!Number.isInteger(role)||role<0||role>5))throw Error('Invalid QA party role');
const suffix=`${map}-${x}-${y}${role===null?'':`-role-${role}`}`;
if(![scene,map,x,y].every(Number.isFinite))throw Error('Usage: node tests/full-game-scene.cjs SCENE MAP WORLD_X WORLD_Y');
(async()=>{const browser=await chromium.launch({headless:true});try{
 const page=await browser.newPage({viewport:{width:1440,height:1050}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:4176/?test=1');await page.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:60000});
 const save=await fs.readFile('engine/qa-opening-save.rpg');save.writeUInt16LE(x-160,2);save.writeUInt16LE(y-112,4);save.writeUInt16LE(scene,8);
 // A loaded save does not run the destination's entry script. Copy only its
 // initial straight-line field/music settings into this isolated fixture;
 // otherwise a random encounter can inherit field0 (the equipment screen).
 const sss=await fs.readFile('resources/pal98-runtime/sss.mkf');
 const chunk=i=>sss.subarray(sss.readUInt32LE(i*4),sss.readUInt32LE((i+1)*4));
 const scenes=chunk(1),scripts=chunk(4),fixtureContext=[];
 assert.equal(scenes.readUInt16LE((scene-1)*8),map,'Original scene/map mapping');
 for(let at=scenes.readUInt16LE((scene-1)*8+2),n=0;at&&n<16;at++,n++){
  const op=scripts.readUInt16LE(at*8),value=scripts.readUInt16LE(at*8+2);
  if(op!==0x4a&&op!==0x45)break;
  save.writeUInt16LE(value,op===0x4a?18:14);fixtureContext.push({script:at,opcode:op,value});
 }
 // SAVEDGAME_COMMON: 20 WORD header + DWORD cash => PARTY[0] at byte44.
 // This is only an isolated QA save, never a product change or user save.
 if(role!==null)save.writeUInt16LE(role,44);
 await page.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...save]);await page.locator('#start').click();
 await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await page.waitForTimeout(1000);await page.keyboard.press('Enter',{delay:180});
 await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await page.waitForTimeout(3000);
 for(const key of ['ArrowDown','Enter','Enter']){await page.keyboard.press(key,{delay:130});await page.waitForTimeout(500);}
 await page.waitForFunction(expected=>{Module._PAL_HD_ReadState();return Module.palNativeState.scene===expected&&Module.palNativeState.inMainGame;},scene,{timeout:30000});await page.waitForTimeout(1400);
 await page.keyboard.down('ArrowDown');for(let i=0;i<20;i++){await page.waitForTimeout(200);if(await page.evaluate(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.scene===5}))break;}await page.keyboard.up('ArrowDown');await page.waitForTimeout(1000);await page.evaluate(()=>{window.transitionPerf=[];window.transitionHash={checked:0,mismatch:0};const p=palFullTest.presenter,original=p.present;p.present=function(packet){const hash=Module._PAL_HD_ScreenHash(),t=performance.now();original.call(this,packet);transitionPerf.push(performance.now()-t);transitionHash.checked++;if(hash!==Module._PAL_HD_ScreenHash())transitionHash.mismatch++;};});for(const key of ['ArrowDown','ArrowRight','ArrowUp','ArrowLeft']){await page.keyboard.down(key);await page.waitForTimeout(800);await page.keyboard.up(key);await page.waitForTimeout(200);}const perf=await page.evaluate(()=>({ms:transitionPerf,invariance:transitionHash}));await fs.writeFile('qa/inn-exit-performance.json',JSON.stringify(perf,null,2));assert.equal(perf.invariance.mismatch,0);console.log(await page.evaluate(()=>{Module._PAL_HD_ReadState();return {scene:Module.palNativeState.scene,x:Module.palNativeState.x,y:Module.palNativeState.y}}));await page.screenshot({path:'qa/inn-exit-transition.png'});
 const result=await page.evaluate(()=>{Module._PAL_HD_ReadState();const native=structuredClone(Module.palNativeState);return{native,presentation:palFullTest.state(),coverage:[...palFullTest.presenter.coverage.values()]};});
 assert.equal(result.native.map,1);assert.equal(result.presentation.stats.overflows,0);assert.deepEqual(errors,[]);
 if(role!==null){
  assert.equal(result.native.party[0].role,role);result.directions=[];
  for(const key of ['ArrowLeft','ArrowUp','ArrowRight','ArrowDown']){
   await page.keyboard.press(key,{delay:160});await page.waitForTimeout(300);
   const state=await page.evaluate(()=>{Module._PAL_HD_ReadState();return structuredClone(Module.palNativeState);});result.directions.push({key,direction:state.direction,x:state.x,y:state.y});
   await page.screenshot({path:`qa/full-game-map-${suffix}-${key}.png`});
  }
  assert.equal(new Set(result.directions.map(s=>s.direction)).size,4);
 }
 const sceneFrameAccepted=!result.native.inBattle;
 await fs.writeFile('qa/inn-exit-transition.json',JSON.stringify({...result,errors,syntheticSave:true,fixtureContext,sceneFrameAccepted},null,2));
 assert(sceneFrameAccepted,'An original enemy triggered battle; this capture cannot validate map art. Choose another position.');
 console.log(`PASS original scene ${scene}/map ${map} rendered at (${result.native.x},${result.native.y})${role===null?'':`, role ${role} four directions`}`);
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1});
