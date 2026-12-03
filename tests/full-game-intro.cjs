const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert=require('node:assert/strict'),fs=require('node:fs/promises');
(async()=>{const b=await chromium.launch({headless:true});try{
 const p=await b.newPage({viewport:{width:1440,height:1050}}),errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.goto('http://127.0.0.1:4176/?test=1');await p.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:60000});await p.locator('#start').click();
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('mgo:73:0'),{},{timeout:60000});
 await p.waitForTimeout(5000);await p.screenshot({path:'qa/full-game-intro-reveal.png'});
 await p.waitForTimeout(12000);await p.screenshot({path:'qa/full-game-intro.png'});
 await p.evaluate(()=>palFullTest.setMode('original'));await p.screenshot({path:'qa/full-game-intro-original.png'});await p.evaluate(()=>palFullTest.setMode('hd'));
 const result=await p.evaluate(()=>({state:palFullTest.state(),coverage:[...palFullTest.presenter.coverage.keys()].filter(k=>k.startsWith('mgo:73:')||k==='mgo:71:0'||k.startsWith('fbp:'))}));
 assert.equal(result.coverage.filter(k=>k.startsWith('mgo:73:')).length,8);assert.ok(result.coverage.includes('mgo:71:0'));assert.deepEqual(errors,[]);assert.equal(result.state.stats.overflows,0);
 await fs.writeFile('qa/full-game-intro-report.json',JSON.stringify({...result,errors},null,2));console.log('PASS original intro, eight crane frames and title, no errors or bridge overflow.');
}finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1});
