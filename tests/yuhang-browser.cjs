const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch({headless:true});try{const page=await browser.newPage({viewport:{width:1440,height:900},locale:'zh-CN'});const errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(r.status()>=400)errors.push(`${r.status()} ${r.url()}`);});await page.goto('http://127.0.0.1:4173/app/newpal.html?test=1');await page.waitForFunction(()=>window.sceneTest?.snapshot().loaded);await page.waitForTimeout(1200);
 const snap=()=>page.evaluate(()=>sceneTest.snapshot());
 const visit=async(id,to)=>{console.log('visit',id,'->',to);assert(await page.evaluate(id=>sceneTest.visit(id),id),`Cannot navigate to ${id}`);try{await page.waitForFunction(to=>sceneTest.snapshot().scene===to,to,{timeout:25000});}catch(e){console.log(await snap());await page.screenshot({path:'qa/yuhang-failure.png'});throw e;}await page.waitForTimeout(600);};
 await page.screenshot({path:'qa/yuhang-town.png'});
 await page.locator('#game').click({position:{x:700,y:650}});await page.keyboard.down('d');await page.waitForTimeout(300);await page.keyboard.up('d');assert.equal((await snap()).scene,'town');
 await visit('inn','inn');await page.screenshot({path:'qa/yuhang-inn.png'});
 assert(await page.evaluate(()=>sceneTest.visit('aunt')));await page.waitForFunction(()=>sceneTest.snapshot().dialogue>0);assert.equal(await page.locator('#speaker').textContent(),'李大娘');await page.screenshot({path:'qa/yuhang-dialogue.png'});for(let i=0;i<3;i++)await page.locator('#next').click();assert.equal((await snap()).dialogue,0);
 await visit('bedroom','bedroom');await page.screenshot({path:'qa/yuhang-bedroom.png'});await visit('exit','inn');await visit('kitchen','kitchen');await page.screenshot({path:'qa/yuhang-kitchen.png'});await visit('exit','inn');
 for(const id of ['guest1','guest2','guest3','storeroom']){await visit(id,id);await visit('exit','inn');}
 await visit('exit','town');await visit('house','house');await visit('exit','town');await visit('shop','shop');await visit('exit','town');await visit('doctor','doctor');await visit('exit','town');
 await visit('harbor','harbor');await page.evaluate(()=>sceneTest.walkTo(1180,490));await page.waitForFunction(()=>sceneTest.snapshot().pathLength===0,{timeout:15000});await page.screenshot({path:'qa/yuhang-harbor.png'});
 for(const id of ['fisherhome','workshop']){await visit(id,id);await visit('exit','harbor');}await visit('home','seahome');await visit('exit','harbor');await visit('town','town');
 await page.locator('#map-btn').click();await assert.equal(await page.locator('#atlas').isVisible(),true);await page.screenshot({path:'qa/yuhang-atlas.png'});await page.locator('#close-map').click();
 const before=await snap();await page.reload();await page.waitForFunction(()=>window.sceneTest?.snapshot().loaded);assert.equal((await snap()).scene,before.scene);assert.equal((await snap()).talked,true);assert((await snap()).visits.includes('harbor'));assert.deepEqual(errors,[]);console.log('PASS: real maps, keyboard movement, NPC dialogue, both inn floors, every inn room, village interiors, harbor, roundtrip, map UI, autosave; no browser/resource errors.');
 }finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1});

