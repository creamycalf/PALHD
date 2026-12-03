import {connect} from '../tools/release/android-cdp.mjs';
import fs from 'node:fs/promises';import assert from 'node:assert/strict';
const c=await connect();try{
 await c.command('Page.reload');await c.delay(1500);await c.wait('window.palFullTest?.state().ready');
 const before=await c.evaluate('palFullTest.state()');console.log('initial',JSON.stringify(before));
 const save=await fs.readFile('engine/qa-opening-save.rpg');save.writeUInt16LE(5,8);save.writeUInt16LE(1120-160,2);save.writeUInt16LE(1216-112,4);await c.evaluate(`Module.FS.writeFile('/data/1.rpg',Uint8Array.from(atob(${JSON.stringify(save.toString('base64'))}),c=>c.charCodeAt(0)));true`);console.log('fixture ready');
 await c.tap('#start');console.log('engine started');await c.wait("palFullTest.presenter.coverage.has('fbp:4:0')");await c.delay(1000);await c.tap('[data-key=Enter]');console.log('title confirmed');
 await c.wait("palFullTest.presenter.coverage.has('fbp:2:0')",90000);await c.delay(2000);
 const key=k=>c.tap(`[data-key=${k}]`);
 await key('ArrowDown');await key('Enter');await key('Enter');
 await c.wait('(()=>{Module._PAL_HD_ReadState();const s=Module.palNativeState;return s.scene===5&&s.inMainGame&&!s.enteringScene&&s.frame>1&&s.party?.[0]?.x>0;})()',90000);
 const loaded=await c.evaluate('(()=>{Module._PAL_HD_ReadState();return {scene:Module.palNativeState.scene,x:Module.palNativeState.x,y:Module.palNativeState.y};})()');console.log('loaded',JSON.stringify(loaded));
 assert.equal(loaded.scene,5);
 await c.evaluate("(()=>{window.villagePerf=[];window.villageHash={checked:0,mismatch:0};const p=palFullTest.presenter,original=p.present;p.present=function(packet){const hash=Module._PAL_HD_ScreenHash(),t=performance.now();original.call(this,packet);villagePerf.push(performance.now()-t);villageHash.checked++;if(hash!==Module._PAL_HD_ScreenHash())villageHash.mismatch++;};return true;})()");
 await c.delay(3000);for(const k of ['ArrowDown','ArrowRight','ArrowUp','ArrowLeft'])await key(k);await c.delay(3000);
 const result=await c.evaluate('({ms:villagePerf,invariance:villageHash,software:!!Module.palSoftwareRenderer,errors:palFullTest.state().errors})');
 result.meanMs=result.ms.reduce((a,b)=>a+b,0)/result.ms.length;result.maxMs=Math.max(...result.ms);assert.equal(result.invariance.mismatch,0);assert.deepEqual(result.errors,[]);
 await c.screenshot('qa/android-r5-village.png');await fs.writeFile('qa/android-r5-village-performance.json',JSON.stringify(result,null,2));console.log({meanMs:result.meanMs,maxMs:result.maxMs,frames:result.ms.length});
}finally{c.close();}
