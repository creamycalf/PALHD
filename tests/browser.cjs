const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
async function main(){
  fs.mkdirSync('qa',{recursive:true});
  const browser=await chromium.launch({headless:true});
  try {
    const page=await browser.newPage({viewport:{width:1440,height:1100},locale:'zh-CN'});
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    await page.goto('http://127.0.0.1:4173');
    await page.locator('#engine-link').waitFor({state:'visible'});
    await page.locator('#game').focus();
    for(const key of ['ArrowUp','ArrowLeft',' '])await page.keyboard.press(key);
    // Left turn from (6,6) reaches (5,6); face north toward the keeper.
    if(await page.locator('#dialogue').isHidden()){await page.keyboard.press('ArrowUp');await page.keyboard.press(' ');}
    assert.equal(await page.locator('#speaker').textContent(),'掌柜');
    await page.locator('#close-dialogue').click();
    await page.locator('#save').click();
    const before=await page.evaluate(()=>localStorage.getItem('pal-fusion-sample-v1'));
    await page.locator('#logic').click();await page.locator('#save').click();
    assert.equal(await page.evaluate(()=>localStorage.getItem('pal-fusion-sample-v1')),before);
    await page.locator('#painted').click();
    await page.locator('#game').focus();
    for(const key of ['ArrowRight','ArrowDown','ArrowDown'])await page.keyboard.press(key);
    assert.match(await page.locator('#scene-name').textContent(),/庭院/);
    const {scenes}=await import('../app/core.mjs');
    const map=scenes.garden, queue=[{p:[6,1],path:[]}], seen=new Set();let route;
    while(queue.length){const {p:[x,y],path}=queue.shift();if(seen.has(`${x},${y}`))continue;seen.add(`${x},${y}`);if(x===5&&y===7){route=path;break;}for(const [dx,dy,key] of [[1,0,'ArrowRight'],[-1,0,'ArrowLeft'],[0,1,'ArrowDown'],[0,-1,'ArrowUp']])if(map.rows[y+dy]?.[x+dx]==='.')queue.push({p:[x+dx,y+dy],path:[...path,key]});}
    assert.ok(route);for(const key of route)await page.keyboard.press(key);
    await page.keyboard.press('ArrowRight');await page.keyboard.press(' ');
    assert.match(await page.locator('#speech').textContent(),/测试信物/);
    await page.locator('#close-dialogue').click();await page.locator('#save').click();
    await page.locator('#reset').click();await page.locator('#load').click();
    assert.match(await page.locator('#check-chest').getAttribute('class'),/done/);
    await page.locator('#reset').click();
    // The PNG is a synthetic test fixture, not game art.
    const png=Buffer.from(await page.evaluate(()=>{const c=document.createElement('canvas');c.width=c.height=4;const g=c.getContext('2d');g.fillStyle='#789';g.fillRect(0,0,4,4);return c.toDataURL().split(',')[1];}),'base64');
    await page.locator('#texture').setInputFiles({name:'test.png',mimeType:'image/png',buffer:png});
    await page.waitForFunction(()=>document.querySelector('#texture-status').textContent.includes('已应用'));
    await page.locator('#clear-texture').click();
    await page.screenshot({path:'qa/desktop.png',fullPage:true});
    await page.setViewportSize({width:390,height:844});
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await page.screenshot({path:'qa/mobile.png',fullPage:true});
    await page.goto('http://127.0.0.1:4173/vendor/sdlpal-web/sdlpal.html');
    await page.waitForFunction(()=>document.getElementById('status').textContent==='完成。',{},{timeout:30000});
    await page.locator('#btnLaunch').click();
    assert.match(await page.locator('#status').textContent(),/游戏数据未上传/);
    await page.screenshot({path:'qa/engine.png',fullPage:true});
    assert.deepEqual(errors,[]);
    fs.writeFileSync('qa/browser-result.json',JSON.stringify({passed:true,checks:['dialogue','scene transition','reachable chest','save/load','visual switch preserves state','texture import','mobile layout','WASM initialization','missing resource message'],pageErrors:errors},null,2));
    console.log('PASS: browser interactions, mobile layout, SDLPAL WASM initialization; no page errors.');
  }finally{await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1});
