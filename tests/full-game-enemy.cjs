// Native enemy animation QA. Routes only this isolated browser to QA WASM,
// loads an isolated high-HP save and selects an unmodified original enemy team.
// Original enemy data, AI, frames, timing and damage rules are never rewritten.
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises'),path=require('node:path'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const abc=Number(process.argv[2]),selectedTeam=process.argv[3]===undefined?null:Number(process.argv[3]);
assert(Number.isInteger(abc)&&abc>0);
const port=Number(process.env.PAL_TEST_PORT||4176);
const out=process.env.PAL_ENEMY_TRACE_DIR||'qa';
const finishBattle=process.env.PAL_ENEMY_FINISH_BATTLE==='1';
(async()=>{
 const catalog=JSON.parse(await fs.readFile('resources/pal98-hd/enemy-battle/native-context.json','utf8'));
 const enemy=catalog.enemies.find(e=>e.abc===abc);assert(enemy?.teams.length);
 const readArt=async()=>{
  const root='resources/pal98-hd';
  const readPack=async file=>JSON.parse(await fs.readFile(path.join(root,file),'utf8'));
  const manifest=await readPack('manifest.json');
  const packs=await Promise.all((manifest.packs??[]).map(readPack));
  const assets=Object.assign({},manifest.assets,...packs.map(pack=>pack.assets));
  const entries=Object.entries(assets).filter(([id])=>id.startsWith(`abc:${abc}:`));
  const registration=Object.fromEntries(entries);
  const images=Object.fromEntries(await Promise.all([...new Set(entries.map(([,a])=>a.image))].map(async image=>[image,crypto.createHash('sha256').update(await fs.readFile('resources/pal98-hd/'+image)).digest('hex')])));
  return {registration,images};
 };
 const art=await readArt();
 const ids=new Set(enemy.objects.map(o=>o.id));
 const candidates=enemy.teams.filter(t=>t.objects.every(id=>id===65535||ids.has(id)));
 const team=selectedTeam??candidates.sort((a,b)=>a.objects.filter(id=>id!==65535).length-b.objects.filter(id=>id!==65535).length)[0]?.team;
 assert(enemy.teams.some(t=>t.team===team),'Team must come from original DATA2');
 const expected=Array.from({length:enemy.idleFrames+enemy.magicFrames+enemy.attackFrames},(_,i)=>i);
 const registeredActive=expected.filter(frame=>art.registration[`abc:${abc}:${frame}`]);
 const browser=await chromium.launch({headless:true});try{
  const page=await browser.newPage({viewport:{width:1440,height:1050}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/engine/dist/bridge/sdlpal.*',r=>r.fulfill({path:path.resolve('engine/dist/qa/'+new URL(r.request().url()).pathname.split('/').pop())}));
  await page.goto(`http://127.0.0.1:${port}/?test=1`);await page.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:60000});
  const save=await fs.readFile('engine/qa-opening-save.rpg');save.writeUInt16LE(12,18);
  // PLAYERROLES begins at508: maxHP is array7 and HP array9 (six WORDs each).
  save.writeUInt16LE(9999,592);save.writeUInt16LE(9999,616);
  if(finishBattle)save.writeUInt16LE(5000,712);
  await page.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...save]);
  await page.locator('#start').click();await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});
  await page.waitForTimeout(1000);await page.keyboard.press('Enter',{delay:180});
  await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await page.waitForTimeout(3000);
  for(const key of ['ArrowDown','Enter','Enter']){await page.keyboard.press(key,{delay:130});await page.waitForTimeout(500);}
  await page.waitForFunction(()=>{Module._PAL_HD_ReadState();const s=Module.palNativeState;return s.scene===2&&s.inMainGame&&!s.enteringScene&&s.frame>1;},{},{timeout:60000});
  const queued=await page.evaluate(async({abc,team})=>{
   const {surfacePixels,rgbaPixels}=await import('/app/engine/graphics.mjs');
   window.enemyShots=new Map();window.enemyTrace=[];window.enemyInvariance={checked:0,mismatches:0};
   window.drawnEnemyFrames=new Set();
   window.enemyFinish={phase:'active',events:[],shots:new Map(),won:false,fadeSteps:[]};
   const assets=palFullTest.presenter.assets;
   const draw=assets.draw.bind(assets);
   assets.draw=(context,archive,chunk,frame,...args)=>{
    const rendered=draw(context,archive,chunk,frame,...args);
    if(rendered&&archive==='abc'&&chunk===abc)drawnEnemyFrames.add(frame);
    return rendered;
   };
   const present=palFullTest.presenter.present.bind(palFullTest.presenter);
   palFullTest.presenter.present=packet=>{
    const before=Module._PAL_HD_ScreenHash()>>>0;present(packet);
    if(enemyFinish.phase==='finish'){
     for(const e of packet.events.filter(e=>e.op==='battle-fade'&&e.stage==='step')){
      enemyFinish.fadeSteps.push(e.step);
      if(e.step===35&&!enemyFinish.shots.has('fade-middle'))enemyFinish.shots.set('fade-middle',palFullTest.presenter.output.toDataURL());
      if(e.step===35&&!enemyFinish.shots.has('fade-middle-original')){
       const snapshot=packet.surfaces.findLast(s=>s.id===packet.screen&&!s.initial);
       if(snapshot?.depth===8){
        const bitmap=surfacePixels(snapshot),c=document.createElement('canvas');
        c.width=bitmap.width;c.height=bitmap.height;
        c.getContext('2d').putImageData(new ImageData(rgbaPixels(bitmap,snapshot.palette??packet.palette??palFullTest.presenter.palette),bitmap.width,bitmap.height),0,0);
        enemyFinish.shots.set('fade-middle-original',c.toDataURL());
       }
      }
     }
    }
    if(enemyFinish.phase==='finish'&&packet.inBattle){
     Module._PAL_HD_ReadState();
     if(Module.palNativeState.battle.result===3)enemyFinish.won=true;
     for(const event of packet.events.filter(e=>e.archive==='abc'&&e.chunk===abc&&!e.shadow)){
      if(event.colorShift>0&&!enemyFinish.shots.has('hit')){
       enemyFinish.events.push({kind:'hit',frame:event.frame,colorShift:event.colorShift,packet:packet.frame});
       enemyFinish.shots.set('hit',palFullTest.presenter.output.toDataURL());
      }
     }
     const targets=Module.palNativeState.enemies;
     if(enemyFinish.events.at(-1)?.targetsJSON!==JSON.stringify(targets)){
      enemyFinish.events.push({kind:'hp',targetsJSON:JSON.stringify(targets),packet:packet.frame});
     }
     if(targets.every(e=>e.id===0||e.hp===0)&&!enemyFinish.shots.has('cleared')){
      enemyFinish.shots.set('cleared',palFullTest.presenter.output.toDataURL());
     }
    }
    if(packet.inBattle){enemyInvariance.checked++;if((Module._PAL_HD_ScreenHash()>>>0)!==before)enemyInvariance.mismatches++;}
    const frames=[...new Set(packet.events.filter(e=>e.archive==='abc'&&e.chunk===abc).map(e=>e.frame))];
    for(const frame of frames){if(!enemyShots.has(frame))enemyShots.set(frame,palFullTest.presenter.output.toDataURL('image/png'));}
    if(frames.length&&enemyTrace.length<1200)enemyTrace.push({frame:packet.frame,poses:frames});
   };
   return Module._PAL_HD_QA_QueueBattle(team);
  },{abc,team});assert.equal(queued,1);
  await page.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.inBattle;},{},{timeout:30000});
  const until=Date.now()+120000;
  while(Date.now()<until){
   const current=await page.evaluate(()=>{Module._PAL_HD_ReadState();return {poses:[...enemyShots.keys()],drawn:[...drawnEnemyFrames],inBattle:Module.palNativeState.inBattle,checked:enemyInvariance.checked};});
   if(expected.every(f=>current.poses.includes(f))&&registeredActive.every(f=>current.drawn.includes(f))&&current.checked>20)break;
   if(!current.inBattle)break;
   await page.keyboard.press('d',{delay:90});await page.waitForTimeout(900);
  }
  if(finishBattle){
   await page.evaluate(()=>{enemyFinish.phase='finish';});
   const deadline=Date.now()+90000;
   while(Date.now()<deadline){
    const ended=await page.evaluate(()=>enemyFinish.won);
    if(ended)break;
    await page.keyboard.press('Enter',{delay:100});await page.waitForTimeout(350);
   }
  }
  const data=await page.evaluate(()=>{Module._PAL_HD_ReadState();return {shots:[...enemyShots],trace:enemyTrace,drawn:[...drawnEnemyFrames].sort((a,b)=>a-b),finish:{won:enemyFinish.won,events:enemyFinish.events,shots:[...enemyFinish.shots],fadeSteps:enemyFinish.fadeSteps},invariance:enemyInvariance,native:Module.palNativeState,presentation:palFullTest.state()};});
  await fs.mkdir(out,{recursive:true});
  for(const [kind,url] of data.finish.shots)await fs.writeFile(path.join(out,`abc-${abc}-${kind}.png`),Buffer.from(url.split(',')[1],'base64'));
  for(const [frame,url] of data.shots)await fs.writeFile(path.join(out,`abc-${abc}-native-frame-${frame}.png`),Buffer.from(url.split(',')[1],'base64'));
  const observed=data.shots.map(([f])=>f).sort((a,b)=>a-b),missing=expected.filter(f=>!observed.includes(f));
  assert.deepEqual(await readArt(),art,'Enemy art changed during native QA; rerun with a stable registration');
  const report={qaOnly:true,abc,enemy,team,art,fixture:{playerHP:9999,battlefield:12},expectedActiveFrames:expected,observed,missing,drawnHDFrames:data.drawn,
   native:data.native,presentation:data.presentation,invariance:data.invariance,trace:data.trace,errors,
   finish:finishBattle?{won:data.finish.won,events:data.finish.events,captured:data.finish.shots.map(([kind])=>kind),fadeSteps:data.finish.fadeSteps}:null,
   scope:'Native engine battle playback with original team/AI/timing; isolated high-HP player fixture. Not a normal-story encounter or balance acceptance.'};
  await fs.writeFile(path.join(out,`abc-${abc}-native-report.json`),JSON.stringify(report,null,2));
  assert.deepEqual(errors,[]);assert.deepEqual(missing,[],'Original active animation frames not all observed');
  if(finishBattle){
   assert(data.finish.won,'Enemy defeat did not reach original victory state');
   assert(data.finish.shots.some(([kind])=>kind==='cleared'),'Enemy removal was not captured');
   assert([0,35,71].every(step=>data.finish.fadeSteps.includes(step)),'Enemy fade did not exercise the observed HD transition');
  }
  assert(registeredActive.every(frame=>data.drawn.includes(frame)),'Registered active frame fell back to native art');
  assert(data.invariance.checked>20);assert.equal(data.invariance.mismatches,0);assert.equal(data.presentation.stats.overflows,0);
  console.log(`PASS ABC${abc}, original team${team}, active frames ${observed.join(',')}, ${data.invariance.checked} unchanged native frames.`);
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
