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
 const beforePresenter=await fs.readFile('qa/presenter-before-performance.mjs','utf8'),beforeMaps=await fs.readFile('qa/maps-before-performance.mjs','utf8');
 const comparison=await page.evaluate(async({beforePresenter,beforeMaps})=>{
 const load=async source=>{const url=URL.createObjectURL(new Blob([source],{type:'text/javascript'}));try{return await import(url)}finally{URL.revokeObjectURL(url)}};
 const {PALHDPresenter}=await load(beforePresenter.replaceAll("from './","from 'http://127.0.0.1:4176/app/engine/"));
 const {HDMaps}=await load(beforeMaps.replaceAll("from '../","from 'http://127.0.0.1:4176/app/"));
 const current=palFullTest.presenter,output=document.createElement('canvas'),maps=await new HDMaps().load();await maps.prepareMap(1);
 const baseline=new PALHDPresenter(output,{assets:current.assets,glyphs:current.glyphs,maps,ui:current.ui,palette:current.reference,palettes:current.references,scale:current.scale});
 for(const [id,state] of current.surfaces){const high=document.createElement('canvas');high.width=state.high.width;high.height=state.high.height;const context=high.getContext('2d',{willReadFrequently:true});context.drawImage(state.high,0,0);context.setTransform(4,0,0,4,0,0);baseline.surfaces.set(id,{...state,high,context,native:{...state.native,pixels:state.native.pixels.slice()},basis:state.basis.slice()});}
 return await new Promise(resolve=>{let count=0,mismatch=0,nativeMismatch=0,maxChannelDifference=0;const original=current.present;current.present=function(packet){const hash=Module._PAL_HD_ScreenHash();baseline.present(packet);original.call(this,packet);if(hash!==Module._PAL_HD_ScreenHash())nativeMismatch++;const a=output.getContext('2d').getImageData(0,0,output.width,output.height).data,b=current.context.getImageData(0,0,output.width,output.height).data;for(let i=0;i<a.length;i++)if(a[i]!==b[i]){mismatch++;maxChannelDifference=Math.max(maxChannelDifference,Math.abs(a[i]-b[i]));}if(++count===12){current.present=original;resolve({count,mismatch,nativeMismatch,maxChannelDifference});}};});
 },{beforePresenter,beforeMaps});await fs.writeFile('qa/presentation-regression.json',JSON.stringify(comparison,null,2));assert.equal(comparison.nativeMismatch,0);assert(comparison.maxChannelDifference<=2);console.log(comparison);await page.screenshot({path:'qa/village-regression.png'});
 const result=await page.evaluate(()=>{Module._PAL_HD_ReadState();const native=structuredClone(Module.palNativeState);return{native,presentation:palFullTest.state(),coverage:[...palFullTest.presenter.coverage.values()]};});
 assert.equal(result.native.map,map);assert.equal(result.presentation.stats.overflows,0);assert.deepEqual(errors,[]);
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
 await fs.writeFile(`qa/full-game-map-${suffix}.json`,JSON.stringify({...result,errors,syntheticSave:true,fixtureContext,sceneFrameAccepted},null,2));
 assert(sceneFrameAccepted,'An original enemy triggered battle; this capture cannot validate map art. Choose another position.');
 console.log(`PASS original scene ${scene}/map ${map} rendered at (${result.native.x},${result.native.y})${role===null?'':`, role ${role} four directions`}`);
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1});
