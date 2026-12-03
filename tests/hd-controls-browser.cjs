const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch({headless:true});try{
 const page=await browser.newPage({viewport:{width:1500,height:1050}});const errors=[];page.on('pageerror',e=>errors.push(e.message));await page.goto('http://127.0.0.1:4173/?test=1');await page.waitForFunction(()=>window.hdTest?.snapshot().ready);
 const snap=()=>page.evaluate(()=>hdTest.snapshot());
 // Actual keyboard events: fixed 16x8 steps, no axis drift, even while a UI button has focus.
 for(const [key,sx,sy] of [['w',1,-1],['a',-1,-1],['s',-1,1],['d',1,1]]){
  await page.locator('#reset').click();const before=await snap();await page.keyboard.down(key);await page.waitForTimeout(235);await page.keyboard.up(key);await page.waitForTimeout(120);const after=await snap(),dx=after.pos[0]-before.pos[0],dy=after.pos[1]-before.pos[1];assert(dx*sx>0,`${key} must move on the original diagonal`);assert.equal(dx/16/sx,dy/8/sy);assert.equal(Math.abs(dx)%16,0);assert.equal(Math.abs(dy)%8,0);assert(after.onGrid);
 }
 // Last pressed direction wins. Holding W+D must not add vectors into horizontal motion.
 await page.locator('#reset').click();await page.keyboard.down('w');await page.keyboard.down('d');const before=await snap();await page.waitForTimeout(215);const during=await snap();await page.keyboard.up('d');await page.keyboard.up('w');assert.equal(during.direction,3);assert.equal(during.pos[0]-before.pos[0],2*(during.pos[1]-before.pos[1]));
 // Continuous input toward the bed/wall must settle and remain there; no sliding along it.
 await page.locator('#reset').click();await page.keyboard.down('w');await page.waitForTimeout(1200);const blocked=await snap();await page.waitForTimeout(500);assert.deepEqual((await snap()).pos,blocked.pos);await page.keyboard.up('w');assert.equal(await page.evaluate(()=>{const s=hdTest.snapshot();return hdTest.walkable(s.pos[0]+16,s.pos[1]-8);}),false);await page.screenshot({path:'qa/fix-bed-collision.png'});
 // Click path consists only of the same four diagonal steps; its nodes cannot cut corners.
 await page.locator('#reset').click();assert(await page.evaluate(()=>hdTest.walkTo(176,200)));let prev=await snap();for(let i=0;i<60;i++){await page.waitForTimeout(35);const now=await snap();const dx=now.pos[0]-prev.pos[0],dy=now.pos[1]-prev.pos[1];if(dx||dy){assert.equal(Math.abs(dx),16);assert.equal(Math.abs(dy),8);assert(now.onGrid);assert(await page.evaluate(p=>hdTest.walkable(...p),now.pos));}prev=now;if(!now.pathLength)break;}assert.equal((await snap()).pathLength,0);await page.screenshot({path:'qa/fix-bookshelf-hd.png'});await page.locator('[data-mode="original"]').click();await page.screenshot({path:'qa/fix-bookshelf-original.png'});
 assert.deepEqual(errors,[]);console.log('PASS: W/A/S/D original 16x8 diagonals, 100ms steps, button focus, latest-key priority, no wall slide, lattice-preserving click paths.');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1});

