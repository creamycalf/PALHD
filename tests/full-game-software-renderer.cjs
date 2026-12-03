const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises');const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch({headless:true,args:['--disable-webgl']});try{
  const page=await browser.newPage({viewport:{width:1440,height:1050}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
  await page.goto('http://127.0.0.1:4176/app/full-game.html?test=1');
  await page.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:60000});
  await page.screenshot({path:'qa/software-game-welcome.png'});await page.locator('#start').click();
  for(let i=0;i<30;i++){
    const state=await page.evaluate(()=>palFullTest.state());if(state.scene===2)break;
    await page.keyboard.down('Enter');await page.waitForTimeout(140);await page.keyboard.up('Enter');await page.waitForTimeout(700);
  }
  await page.waitForTimeout(1200);
  assert.equal(await page.evaluate(()=>Module.palSoftwareRenderer),true,'software renderer must be used');const hd=await page.evaluate(()=>palFullTest.state());assert.equal(hd.scene,2);assert(hd.stats.frames>0);assert(hd.stats.glyphs>0);assert.equal(hd.stats.overflows,0);
  await page.screenshot({path:'qa/software-game-hd-opening.png'});
  const check=await page.evaluate(()=>{const before=palFullTest.state();palFullTest.setMode('original');const after=palFullTest.state();return{before,after};});
  assert.equal(check.before.nativeHash,check.after.nativeHash);assert.deepEqual(check.before.viewport,check.after.viewport);
  await page.screenshot({path:'qa/software-game-original-opening.png'});
  await page.evaluate(()=>palFullTest.setMode('hd'));
  await page.locator('#settings-toggle').click();assert(await page.locator('#settings').isVisible());await page.locator('#settings-close').click();
  await page.setViewportSize({width:700,height:920});await page.screenshot({path:'qa/software-game-mobile.png'});
  const resources=await page.evaluate(()=>[...palFullTest.presenter.coverage.values()]);
  assert.deepEqual(errors,[]);await fs.writeFile('qa/software-game-report.json',JSON.stringify({state:hd,compare:check,resources,errors},null,2));console.log(JSON.stringify(hd));
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1});

