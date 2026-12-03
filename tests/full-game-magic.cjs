// Native battle animation in an isolated QA-only build. Product exports and
// actual user saves are never modified. Commands still use the original UI.
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises'),assert=require('node:assert/strict'),path=require('node:path');
const spell=Number(process.argv[2]||345),effect=Number(process.argv[3]||5),field=Number(process.argv[4]||6);
const role=Number(process.argv[5]||0),form=process.argv[6]===undefined?null:Number(process.argv[6]);
const action=process.argv[7]||'magic';assert.ok(['magic','attack','defeat','guard'].includes(action));
assert.ok(Number.isInteger(role)&&role>=0&&role<6);
assert.ok(form===null||(Number.isInteger(form)&&form>=0&&form<19));
const suffix=`${effect}${role||form!==null?`-role-${role}-form-${form}`:''}${action==='magic'?'':`-${action}`}`;
const port=Number(process.env.PAL_TEST_PORT||4176),out=process.env.PAL_BATTLE_TRACE_DIR||'qa';
const comparePoses=process.env.PAL_BATTLE_COMPARE_POSES==='1';
if(comparePoses)assert.notEqual(form,null,'Pose comparison requires an explicit battle sprite');
const transformForm=process.env.PAL_BATTLE_TRANSFORM_FORM===undefined?null:Number(process.env.PAL_BATTLE_TRANSFORM_FORM);
if(transformForm!==null){
 assert.equal(action,'magic');
 assert.ok(form!==null&&transformForm!==form&&Number.isInteger(transformForm)&&transformForm>=0&&transformForm<19,
  'Transformation requires different initial and resulting battle sprites');
}
const evidence=(name)=>path.join(out,`magic-${suffix}-${name}`);
(async()=>{const b=await chromium.launch({headless:true});try{
 await fs.mkdir(out,{recursive:true});
 const p=await b.newPage({viewport:{width:1440,height:1050}}),errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.route('**/engine/dist/bridge/sdlpal.*',r=>r.fulfill({path:path.resolve('engine/dist/qa/'+new URL(r.request().url()).pathname.split('/').pop())}));
 await p.goto(`http://127.0.0.1:${port}/?test=1`);await p.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:60000});
 const save=await fs.readFile('engine/qa-opening-save.rpg');
 // Native save layout: party0 role at44; PLAYERROLES at508, second 6-WORD array is battle sprite.
 // Alter this isolated fixture only; never original resources or actual user saves.
 save.writeUInt16LE(role,44);if(form!==null){
  save.writeUInt16LE(form,520+role*2);
  // Equipped weapons can override the base F sprite. Clear only fixture equipment.
  for(let slot=0;slot<6;slot++)save.writeUInt16LE(0,640+(slot*6+role)*2);
 }
 if(action==='attack'||action==='guard'||transformForm!==null)save.writeUInt16LE(save.readUInt16LE(592+role*2),616+role*2);
 if(action==='defeat'){
  // Start at 1 HP and keep the fixture from defeating the enemy before it can act.
  const currentHpOffset=616,attackStrengthOffset=712;
  save.writeUInt16LE(1,currentHpOffset+role*2);
  save.writeUInt16LE(0,attackStrengthOffset+role*2);
 }
 await p.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...save]);await p.locator('#start').click();
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await p.waitForTimeout(1000);await p.keyboard.press('Enter',{delay:180});
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await p.waitForTimeout(3000);
 const key=async k=>{await p.keyboard.press(k,{delay:130});await p.waitForTimeout(400);};for(const k of ['ArrowDown','Enter','Enter'])await key(k);
 await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.scene===2&&Module.palNativeState.inMainGame;},{},{timeout:30000});
 const prepared=await p.evaluate(async({spell,field,effect,action,form,role,comparePoses,transformForm})=>{
  const {surfacePixels,rgbaPixels}=await import('/app/engine/graphics.mjs');
  window.magicShots=new Map();window.partyShots=new Map();window.partyReplacements=new Map();window.magicInvariance={checked:0,mismatches:0};const present=palFullTest.presenter.present.bind(palFullTest.presenter);
  const presenter=palFullTest.presenter;
  window.poseTrace={frames:new Map(),transitions:[]};
  window.defeatTrace={events:[],shots:new Map()};
  const assets=palFullTest.presenter.assets,draw=assets.draw.bind(assets);
  const drawn=new Set();
  assets.draw=(context,archive,chunk,frame,...args)=>{
   const rendered=draw(context,archive,chunk,frame,...args);
   if(rendered&&archive==='f'){
    const id=`${chunk}-${frame}`;
    drawn.add(id);
    partyReplacements.set(id,assets.frames.get(`${archive}:${chunk}:${frame}`).image);
   }
   return rendered;
  };
  const comparePose=(packet,snapshot)=>{
   if(presenter.latest!==packet||snapshot?.depth!==8)return;
   const matches=e=>e.op==='rle'&&!e.shadow&&e.archive==='f'&&(e.chunk===form||e.chunk===transformForm);
   const e=packet.events.find(event=>event.surface===packet.screen&&matches(event))??packet.events.find(matches);
   if(!e)return;
   const id=`${e.chunk}-${e.frame}`;
   const replacement=drawn.has(id);
   if(assets.has('f',e.chunk,e.frame)&&!replacement)return;
   const rect=[e.x,e.y,e.width,e.height];
   const pose={chunk:e.chunk,frame:e.frame,packet:packet.frame,rect,replacement,colorShift:e.colorShift};
   const previous=poseTrace.transitions.at(-1);
   if(!previous||previous.chunk!==pose.chunk||previous.frame!==pose.frame||previous.colorShift!==pose.colorShift)poseTrace.transitions.push(pose);
   if(poseTrace.frames.has(id))return;
   const bitmap=surfacePixels(snapshot);
   const palette=snapshot.palette??packet.palette??presenter.palette;
   const original=document.createElement('canvas');
   original.width=bitmap.width;original.height=bitmap.height;
   original.getContext('2d').putImageData(new ImageData(rgbaPixels(bitmap,palette),bitmap.width,bitmap.height),0,0);
   poseTrace.frames.set(id,{...pose,original:original.toDataURL(),shown:presenter.output.toDataURL()});
  };
  palFullTest.presenter.present=packet=>{
   const before=Module._PAL_HD_ScreenHash()>>>0;drawn.clear();present(packet);
   if(packet.inBattle){const s=packet.surfaces.findLast(s=>s.id===packet.screen&&!s.initial);if(s){let hash=2166136261;for(let y=0;y<s.height;y++)for(let x=0;x<s.width;x++)hash=Math.imul(hash^s.pixels[y*s.pitch+x],16777619);magicInvariance.checked++;if((hash>>>0)!==before||(Module._PAL_HD_ScreenHash()>>>0)!==before)magicInvariance.mismatches++;if(comparePoses)comparePose(packet,s);}}
   const event=packet.events.find(e=>e.archive==='fire'&&e.chunk===effect);if(event&&!magicShots.has(event.frame)&&magicShots.size<30)magicShots.set(event.frame,palFullTest.presenter.output.toDataURL('image/png'));
   for(const e of packet.events.filter(e=>e.archive==='f')){const id=`${e.chunk}-${e.frame}`;if(!partyShots.has(id))partyShots.set(id,palFullTest.presenter.output.toDataURL('image/png'));}
   if(action!=='defeat'||!packet.inBattle)return;
   Module._PAL_HD_ReadState();
   const target=Module.palNativeState.party.find(player=>player.role===role);
   if(!target)return;
   for(const e of packet.events){
    if(e.op!=='rle'||e.shadow||e.archive!=='f'||e.chunk!==form)continue;
    const replacement=drawn.has(`${e.chunk}-${e.frame}`);
    if(assets.has('f',e.chunk,e.frame)&&!replacement)continue;
    const state=e.frame===2&&target.hp===0?'down':e.colorShift>0?'hit':e.frame===1&&target.hp===1?'critical':null;
    if(!state||defeatTrace.shots.has(state))continue;
    defeatTrace.events.push({state,hp:target.hp,frame:e.frame,replacement,colorShift:e.colorShift,packet:packet.frame,
      rect:[e.x,e.y,e.width,e.height]});
    defeatTrace.shots.set(state,palFullTest.presenter.output.toDataURL('image/png'));
   }
  };
  return Module._PAL_HD_QA_PrepareMagic(spell,field)&&Module._PAL_HD_QA_QueueBattle(1);
 },{spell,field,effect,action,form,role,comparePoses,transformForm});assert.equal(prepared,1);
 await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.inBattle;},{},{timeout:30000});await p.waitForTimeout(1800);await p.screenshot({path:evidence('command.png')});
 if(action==='magic'){
  await key('ArrowLeft');await key('Enter');await p.screenshot({path:evidence('selection.png')});await key('Enter');await key('Enter');
  if(transformForm!==null)await p.waitForFunction(targetForm=>[...partyReplacements.keys()].some(id=>id.startsWith(`${targetForm}-`)),transformForm,{timeout:20000});
  else if(effect>=0)await p.waitForFunction(()=>magicShots.size>0,{},{timeout:20000});
  else await p.waitForFunction(form=>partyShots.has(`${form}-5`)||partyShots.has(`${form}-6`),form,{timeout:20000});
 }else if(action==='defeat'){
  // Confirm normal attacks so the fixture can take an unguarded enemy hit.
  for(let turn=0;turn<8&&!await p.evaluate(()=>defeatTrace.shots.has('down'));turn++){
   await key('Enter');await key('Enter');
  }
 }else if(action==='guard'){
  await key('d');
  await p.waitForFunction(form=>partyShots.has(`${form}-3`),form,{timeout:15000});
 }else{await key('Enter');await key('Enter');}
 await p.waitForTimeout(6000);
 const data=await p.evaluate(()=>{Module._PAL_HD_ReadState();return{shots:[...magicShots],partyShots:[...partyShots],replacements:Object.fromEntries(partyReplacements),native:Module.palNativeState,presentation:palFullTest.state(),invariance:magicInvariance,defeat:{events:defeatTrace.events,shots:[...defeatTrace.shots]},poses:{frames:[...poseTrace.frames],transitions:poseTrace.transitions}};});
 assert.equal(data.native.party[0].role,role);
 if(form!==null)assert.ok(data.partyShots.some(([id])=>id.startsWith(`${form}-`)),`Expected native F${form}, got ${data.partyShots.map(([id])=>id)}`);
 if(action==='attack')assert.ok(data.partyShots.length>=4,`Physical attack did not exercise enough poses: ${data.partyShots.map(([id])=>id)}`);
 for(const [frame,url] of data.shots)await fs.writeFile(evidence(`frame-${frame}.png`),Buffer.from(url.split(',')[1],'base64'));
 for(const [id,url] of data.partyShots)await fs.writeFile(evidence(`party-${id}.png`),Buffer.from(url.split(',')[1],'base64'));
 for(const [state,url] of data.defeat.shots)await fs.writeFile(evidence(`${state}.png`),Buffer.from(url.split(',')[1],'base64'));
 for(const [id,pose] of data.poses.frames){
  for(const layer of ['original','shown']){
   await fs.writeFile(evidence(`pose-${id}-${layer}.png`),Buffer.from(pose[layer].split(',')[1],'base64'));
   delete pose[layer];
  }
 }
 const report={qaOnly:true,spell,effect,field,role,form,action,partyFrames:data.partyShots.map(([id])=>id),replacements:data.replacements,frames:data.shots.map(([f])=>f),native:data.native,presentation:data.presentation,invariance:data.invariance,defeat:data.defeat.events,errors};
 if(transformForm!==null)report.transformForm=transformForm;
 if(comparePoses)report.poses=data.poses;
 await fs.writeFile(evidence('report.json'),JSON.stringify(report,null,2));assert.deepEqual(errors,[]);assert.equal(data.presentation.stats.overflows,0);assert.ok(data.presentation.stats.battleBackgrounds>0);assert.equal(data.presentation.stats.waveFallbacks,0);assert.ok(data.invariance.checked>20);assert.equal(data.invariance.mismatches,0);
 if(comparePoses)assert.ok(data.poses.frames.length,'No same-packet battle poses captured');
 if(transformForm!==null){
  const drawn=Object.keys(data.replacements);
  const before=drawn.findIndex(id=>id.startsWith(`${form}-`));
  const after=drawn.findIndex(id=>id.startsWith(`${transformForm}-`));
  assert.ok(before>=0&&after>before,`No ordered transition from F${form} to F${transformForm}`);
 }
 if(action==='defeat')for(const state of ['critical','hit','down'])assert.ok(data.defeat.events.some(event=>event.state===state),`Missing ${state} pose`);
 console.log(`PASS native ${action}: role ${role}, F${form}, ${data.partyShots.length} party poses, ${data.shots.length} FIRE frames captured.`);
}finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1});
