const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert=require('node:assert/strict');const fs=require('node:fs');
(async()=>{const browser=await chromium.launch({headless:true});try{
 const page=await browser.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:4173/app/audio/index.html');await page.locator('#status').filter({hasText:'曲库已就绪'}).waitFor();
 assert.equal(await page.locator('#music option').count(),86);assert.equal(await page.locator('#sfx option').count(),363);
 await page.locator('#play').click();await page.waitForFunction(()=>window.audioPlayer.currentTrack===1);
 const result=await page.evaluate(async()=>{
  await audioPlayer.dispose();const {createPalAudio}=await import('/app/audio/pal-audio.mjs');window.ownership=[];window.q=createPalAudio({onMusicOwnership:(v,d)=>ownership.push({v,id:d.id})});await q.init();await q.unlock();
  const missing=await q.playMusic(29,true),firstSfx=q.playSound(2);await q.prepareSound(2);const cachedSfx=q.playSound(2),emptySfx=q.playSound(0);
  const started=await q.playMusic(3,true,.3),startGain=q.musicState.volume;await new Promise(r=>setTimeout(r,900));const afterGain=q.musicState.volume;
  const looping=q.musicState,eventsBeforeRepeat=ownership.length;ownership.push({v:false,id:3,simulatedNativeReset:true});const repeated=await q.playMusic(3,true),repeatEvents=ownership.slice(eventsBeforeRepeat);
  await q.pause();const paused=q.state;await q.resume();const resumed=q.state;
  return {missing,firstSfx,cachedSfx,emptySfx,started,startGain,afterGain,looping,repeated,repeatEvents,paused,resumed};
 });
 console.log(JSON.stringify(result));
 assert.equal(result.missing,false);assert.equal(result.firstSfx,false);assert.equal(result.cachedSfx,true);assert.equal(result.emptySfx,false);assert.equal(result.started,true);assert(result.afterGain>=result.startGain);assert(result.afterGain>0);assert.equal(result.looping.loop,true);assert(result.looping.loopEnd<=result.looping.duration);assert.equal(result.paused,'suspended');assert.equal(result.resumed,'running');
 assert.equal(result.repeated,true);assert.deepEqual(result.repeatEvents,[{v:false,id:3,simulatedNativeReset:true},{v:true,id:3}]);
 await page.route('**/music/005.ogg',async route=>{await new Promise(r=>setTimeout(r,500));await route.continue();});
 const race=await page.evaluate(async()=>{const a=q.playMusic(5,true);await new Promise(r=>setTimeout(r,15));const b=q.playMusic(6,false);return {results:await Promise.all([a,b]),track:q.currentTrack,events:ownership};});
 assert.deepEqual(race.results,[false,true]);assert.equal(race.track,6);assert.equal(race.events.at(-1).id,6);assert.equal(race.events.at(-1).v,true);
 await page.evaluate(async()=>{q.stopMusic(.15);await new Promise(r=>setTimeout(r,200));await q.dispose();});assert.deepEqual(errors,[]);
 const cache=await page.evaluate(async()=>{const {createPalAudio}=await import('/app/audio/pal-audio.mjs');const p=createPalAudio({cacheLimits:{musicEntries:1,musicBytes:20000000,soundEntries:1,soundBytes:1000000,loopEntries:1,loopBytes:20000000}});await p.init();await p.unlock();await p.playMusic(3,true);await p.prepareMusic(6);await p.prepareSound(2);await p.prepareSound(3);const before=p.cacheState,current=p.currentTrack,evictedSfx=p.playSound(2);await p.prepareSound(2);const restoredSfx=p.playSound(2),after=p.cacheState;await p.dispose();return{before,current,evictedSfx,restoredSfx,after};});
 assert.equal(cache.current,3);assert.equal(cache.evictedSfx,false);assert.equal(cache.restoredSfx,true);for(const v of [cache.before,cache.after]){assert(v.musicEntries<=1);assert(v.soundEntries<=1);assert(v.loopEntries<=1);assert(v.musicBytes<=20000000);assert(v.soundBytes<=1000000);assert(v.loopBytes<=20000000);}
 fs.writeFileSync('resources/pal98-hd/audio/player-verification.json',JSON.stringify({result,race,cache,browserErrors:errors},null,2));
 console.log('PASS: 86/363 manifests, real playback, same-ID ownership reacquisition, bounded LRU preserving active source, cache miss fallback vs hit, missing IDs, loop period, fades, pause/resume, rapid request cancellation.');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1});
