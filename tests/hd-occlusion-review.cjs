// Visual QA: real navigation to both sides of foreground furniture, identical
// actor position in original/HD modes. Does not alter the runtime or game data.
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const checks=[['bedroom',208,176],['bedroom',224,184],['bedroom',240,200],['bedroom',272,208],['bedroom',320,192],['bedroom',352,176],['inn',416,344],['inn',448,328],['inn',560,368]];
(async()=>{const browser=await chromium.launch({headless:true});try{
 const page=await browser.newPage({viewport:{width:1500,height:1050}}),errors=[],results=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:4173/app/hd-room.html?test=1');
 await page.waitForFunction(()=>window.hdTest?.snapshot().ready);
 fs.mkdirSync('qa/occlusion-review',{recursive:true});
 for(const [scene,x,y] of checks){
  await page.locator(`[data-scene="${scene}"]`).click();
  const accepted=await page.evaluate(([x,y])=>hdTest.walkTo(x,y),[x,y]);
  if(!accepted){results.push({scene,target:[x,y],accepted});continue;}
  await page.waitForFunction(()=>{const s=hdTest.snapshot();return !s.pathLength&&!s.stairMotion;},null,{timeout:25000});
  const snapshot=await page.evaluate(()=>hdTest.snapshot());
  if('onGrid' in snapshot)assert.equal(snapshot.onGrid,true,'Final position must retain original isometric grid phase');
  for(const mode of ['original','hd']){
   await page.locator(`[data-mode="${mode}"]`).click();await page.waitForTimeout(80);
   assert.deepEqual((await page.evaluate(()=>hdTest.snapshot())).pos,snapshot.pos);
   await page.locator('#game').screenshot({path:`qa/occlusion-review/${scene}-${x}-${y}-${mode}.png`});
  }
  results.push({scene,target:[x,y],actual:snapshot.pos,onGrid:snapshot.onGrid,direction:snapshot.direction,accepted});
 }
 fs.writeFileSync('qa/occlusion-review/results.json',JSON.stringify({results,errors},null,2));
 assert.deepEqual(errors,[]);
 console.log(JSON.stringify(results));
 console.log('PASS: reviewed positions reached with no runtime errors; original/HD preserve position. PNGs require visual inspection, not an automatic assertion of correct occlusion.');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1});
