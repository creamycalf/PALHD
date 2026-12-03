// Regression: feathered HD coverage must not make an opaque original cliff
// translucent and expose the actor behind it. Uses synthetic colors, no art edits.
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
(async()=>{const browser=await chromium.launch();try{
 const page=await browser.newPage();await page.goto('http://127.0.0.1:4176/app/engine/preview.html');
 const result=await page.evaluate(async()=>{
  const {HDMaps}=await import('/app/engine/maps.mjs');
  const {HD_OCCLUDERS}=await import('/app/hd-occluders.mjs');
  const make=(width=40,height=20)=>Object.assign(document.createElement('canvas'),{width,height});
  const bitmap=make(),b=bitmap.getContext('2d');
  b.fillStyle='rgba(0,0,255,.5)';b.fillRect(8,0,16,20);b.fillStyle='blue';b.fillRect(24,0,16,20);
  const canvas=make(),ctx=canvas.getContext('2d',{willReadFrequently:true});
  const maps=new HDMaps(1);maps.segments=[{id:'qa-feather',map:999,x:0,y:0,width:40,height:20,bitmap}];
  const alpha=new Uint8Array(800).fill(255);for(let y=0;y<20;y++)alpha[y*40+19]=0;
  const event={archive:'gop',x:0,y:0,width:40,height:20,alpha};
  const state={context:ctx,mapInfo:{map:999,viewport:{x:0,y:0}}};
  const drawOriginal=(target=ctx)=>{target.save();target.fillStyle='red';target.fillRect(0,0,19,20);target.fillRect(20,0,20,20);target.restore();};
  const reset=()=>{ctx.fillStyle='#00ff00';ctx.fillRect(0,0,40,20);};
  const pixel=x=>[...ctx.getImageData(x,10,1,1).data];
  reset();maps.cover(state,event,drawOriginal);
  const first={uncovered:pixel(3),half:pixel(12),opaque:pixel(30),sourceHole:pixel(19)};
  const second=make(),s=second.getContext('2d');s.fillStyle='rgba(255,255,0,.5)';s.fillRect(0,0,40,20);
  maps.segments.push({id:'qa-overlap',map:999,x:0,y:0,width:40,height:20,bitmap:second});
  reset();maps.cover(state,event,drawOriginal);const overlap= pixel(12);
  maps.segments.pop();HD_OCCLUDERS['qa-feather']=[{polygons:[[[26,0],[40,0],[40,20],[26,20]]]}];
  reset();maps.cover(state,event,drawOriginal);const correctedSilhouette=pixel(34);
  delete HD_OCCLUDERS['qa-feather'];return{...first,overlap,correctedSilhouette};
 });
 assert.deepEqual(result.uncovered,[255,0,0,255]);
 assert.deepEqual(result.half,[127,0,128,255]);
 assert.deepEqual(result.opaque,[0,0,255,255]);
 assert.deepEqual(result.sourceHole,[0,255,0,255]);
 result.overlap.forEach((n,i)=>assert(Math.abs(n-[191,128,64,255][i])<=1,`overlap ${result.overlap}`));
 assert.deepEqual(result.correctedSilhouette,[0,255,0,255]);
 await fs.writeFile('qa/map-cover-composition.json',JSON.stringify(result,null,2));console.log('PASS opaque cliff, feather, overlap, source alpha and corrected silhouette');
}finally{await browser.close();}})().catch(error=>{console.error(error);process.exitCode=1});
