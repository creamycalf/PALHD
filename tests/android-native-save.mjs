import {connect} from '../tools/release/android-cdp.mjs';
import fs from 'node:fs/promises';import assert from 'node:assert/strict';
const c=await connect();try{
 await c.wait('window.palFullTest?.state().ready');
 const before=await c.evaluate('palFullTest.state()');console.log('initial',JSON.stringify(before));
 const save=await fs.readFile('engine/qa-opening-save.rpg');await c.evaluate(`Module.FS.writeFile('/data/1.rpg',Uint8Array.from(atob(${JSON.stringify(save.toString('base64'))}),c=>c.charCodeAt(0)));true`);console.log('fixture ready');
 await c.tap('#start');console.log('engine started');await c.wait("palFullTest.presenter.coverage.has('fbp:4:0')");await c.delay(1000);await c.tap('[data-key=Enter]');console.log('title confirmed');
 await c.wait("palFullTest.presenter.coverage.has('fbp:2:0')",90000);await c.delay(2000);
 const key=k=>c.tap(`[data-key=${k}]`);
 await key('ArrowDown');await key('Enter');await key('Enter');
 await c.wait('(()=>{Module._PAL_HD_ReadState();const s=Module.palNativeState;return s.scene===2&&s.inMainGame&&!s.enteringScene&&s.frame>1&&s.party?.[0]?.x>0;})()',90000);
 const loaded=await c.evaluate('(()=>{Module._PAL_HD_ReadState();return {scene:Module.palNativeState.scene,x:Module.palNativeState.x,y:Module.palNativeState.y};})()');console.log('loaded',JSON.stringify(loaded));
 assert.equal(loaded.x,1344);assert.equal(loaded.y,288);
 // Isolated emulator fixture only: an old slot must not make a missed menu
 // action look like a successful new native save.
 await c.evaluate("(()=>{try{Module.FS.unlink('/data/2.rpg');}catch{}return true;})()");
 await key('Escape');await c.screenshot('qa/android-native-menu.png');
 await key('ArrowDown');await key('ArrowDown');await key('ArrowDown');await key('Enter');await c.screenshot('qa/android-native-system.png');
 await key('Enter');await key('ArrowDown');await key('Enter');await c.delay(700);
 await c.wait("(()=>{try{return Module.FS.readFile('/data/2.rpg').length===176528;}catch{return false;}})()");
 const slot2=await c.evaluate("Module.FS.readFile('/data/2.rpg').length");assert.equal(slot2,save.length);
 await c.evaluate('palHostLifecycle(false)');const paused=await c.evaluate('({hd:palFullTest.audio.state,native:Module.SDL2.audioContext.state})');assert.deepEqual(paused,{hd:'suspended',native:'suspended'});await c.evaluate('palHostLifecycle(true)');
 await c.screenshot('qa/android-native-saved.png');await fs.writeFile('qa/android-native-save-report.json',JSON.stringify({loaded,slot2,paused,software:await c.evaluate('!!Module.palSoftwareRenderer'),errors:await c.evaluate('palFullTest.state().errors')},null,2));console.log('PASS Android WebView native load/save via touch buttons and audio suspension.');
}finally{c.close();}
