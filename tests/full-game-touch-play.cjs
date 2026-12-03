const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert=require('node:assert/strict'),fs=require('node:fs/promises');
(async()=>{const browser=await chromium.launch({headless:true});try{
  const page=await browser.newPage({viewport:{width:844,height:390},hasTouch:true,isMobile:true}),errors=[];page.on('pageerror',e=>errors.push(e.message));
  const cdp=await page.context().newCDPSession(page);
  await page.goto('http://127.0.0.1:4176/app/full-game.html?test=1');await page.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:60000});
  await page.locator('#start').click();await page.waitForTimeout(3000);
  const touchDown=async key=>{
    const box=await page.locator('[data-key='+key+']').boundingBox();
    await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x:box.x+box.width/2,y:box.y+box.height/2}]});
  };
  const touchUp=async()=>{await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});await page.waitForTimeout(130);};
  const state=()=>page.evaluate(()=>{Module._PAL_HD_ReadState();const s=structuredClone(Module.palNativeState);delete s.events;return s;});
  // Dialogue advances at the original engine's pace. Wait for the actual
  // exploration loop, rather than assuming a fixed number of presses finishes.
  for(let i=0;i<100;i++){
    const current=await state();if(current.scene===2&&current.frame>120)break;
    await page.locator('[data-key=Enter]').tap();await page.waitForTimeout(700);
  }
  const opening=await state();await page.screenshot({path:'qa/touch-game-free-walk.png'});
  assert.equal(opening.scene,2);assert.equal(opening.map,12);assert(opening.frame>120,'Opening dialogue must finish before testing movement');
  await touchDown('ArrowUp');await page.waitForTimeout(1800);await touchUp();const blocked=await state();
  await touchDown('ArrowUp');await page.waitForTimeout(1800);await touchUp();const held=await state();assert.equal(blocked.x,held.x);assert.equal(blocked.y,held.y);
  await page.screenshot({path:'qa/touch-game-bed-collision.png'});
  await page.locator('[data-key=Escape]').tap();await page.waitForTimeout(130);await page.waitForTimeout(350);await page.screenshot({path:'qa/touch-game-menu.png'});
  const menuBefore=await state();await page.evaluate(()=>palFullTest.setMode('original'));const menuAfter=await state();assert.deepEqual(menuBefore,menuAfter);
  await page.evaluate(()=>palFullTest.setMode('hd'));await page.locator('[data-key=Escape]').tap();await page.waitForTimeout(130);
  await touchDown('ArrowDown');for(let i=0;i<20;i++){await page.waitForTimeout(250);if((await state()).scene===4)break;}await touchUp();await page.waitForTimeout(500);
  const inn=await state();console.log(JSON.stringify({opening,blocked,held,inn}));await page.screenshot({path:'qa/touch-game-inn-native-story.png'});assert.equal(inn.scene,4);assert.equal(inn.map,10);
  const presentation=await page.evaluate(()=>palFullTest.state());assert(presentation.stats.replacements>20);assert.equal(presentation.stats.overflows,0);assert.deepEqual(errors,[]);
  await fs.writeFile('qa/touch-game-play-report.json',JSON.stringify({opening,blocked,held,menuBefore,menuAfter,inn,presentation,errors},null,2));console.log('PASS native story, HD walking, collision, menu state invariance, original door to inn.');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1});


