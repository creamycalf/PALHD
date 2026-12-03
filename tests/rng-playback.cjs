const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises'),path=require('node:path'),assert=require('node:assert/strict');
const chunk=Number(process.env.PAL_RNG_CHUNK||0);
const out=process.env.PAL_RNG_OUT||'qa/character-fixes/2026-11-24-character11-rng';
(async()=>{const b=await chromium.launch();try{
 const p=await b.newPage(),errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.route('**/engine/dist/bridge/sdlpal.*',r=>r.fulfill({path:path.resolve('engine/dist/qa/'+new URL(r.request().url()).pathname.split('/').pop())}));
 await p.goto(`http://127.0.0.1:${process.env.PAL_TEST_PORT||4173}/?test=1`);
 await p.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:60000});
 const save=await fs.readFile('engine/qa-opening-save.rpg');
 await p.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...save]);await p.locator('#start').click();
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await p.waitForTimeout(1000);await p.keyboard.press('Enter',{delay:180});
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await p.waitForTimeout(3000);
 for(const key of ['ArrowDown','Enter','Enter']){await p.keyboard.press(key,{delay:130});await p.waitForTimeout(400);}
 await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.scene===2&&Module.palNativeState.inMainGame;},{},{timeout:30000});
 const catalog=JSON.parse(await fs.readFile('resources/pal98-catalog/rng/manifest.json','utf8')).assets.find(g=>g.chunk===chunk);
 const expected=catalog.frames.filter(f=>!f.empty).map(f=>f.frame);
 await p.evaluate(({chunk})=>{
  const presenter=palFullTest.presenter,original=Module.palHDFrame;window.rngTrace=[];window.rngShots={};
  Module.palHDFrame=packet=>{const before=Module._PAL_HD_ScreenHash(),count=presenter.stats.replacements;original(packet);for(const e of packet.events.filter(e=>e.op==='rng')){
   window.rngTrace.push({frame:e.frame,chunk:e.chunk,time:performance.now(),nativeUnchanged:before===Module._PAL_HD_ScreenHash(),replacements:presenter.stats.replacements-count,corrections:presenter.lastCorrections.reduce((n,s)=>n+s.pixels,0)});
   window.rngShots[e.frame]=presenter.output.toDataURL();
  }};
  Module._PAL_HD_QA_QueueRNG(chunk);
 },{chunk});
 await p.waitForFunction(()=>Module.palQARNGDone,{},{timeout:30000});
 const result=await p.evaluate(()=>({trace:rngTrace,shots:rngShots,stats:palFullTest.state().stats}));
 for(const [frame,data] of Object.entries(result.shots))await fs.writeFile(`${out}/playback-${frame}.png`,Buffer.from(data.split(',')[1],'base64'));
 delete result.shots;await fs.writeFile(`${out}/playback.json`,JSON.stringify({...result,errors,isolatedNativePlayback:true,naturalStory:false},null,2));
 assert.deepEqual(errors,[]);assert.deepEqual(result.trace.map(e=>e.frame),expected);assert(result.trace.every(e=>e.nativeUnchanged&&e.replacements>=1&&e.corrections===0));assert.equal(result.stats.overflows,0);
 console.log(`PASS ${expected.length} native RNG${chunk} frames, HD replacements, unchanged native framebuffer, no reconciliation damage.`);
}finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1});
