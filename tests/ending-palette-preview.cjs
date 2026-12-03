// Exercise real HDAssets + presenter with original indexed ending pixels and palettes.
// This is a presentation fixture, not a claim of naturally reaching the ending.
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises'),assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch({headless:true});try{
 const page=await browser.newPage({viewport:{width:1280,height:800}}),errors=[];
 page.on('pageerror',e=>errors.push(e.message));await page.goto('http://127.0.0.1:4176/app/engine/preview.html');
 const fixture=JSON.parse(await fs.readFile('qa/ending-palette-fixture.json','utf8'));
 const results=await page.evaluate(async fixture=>{
  const {HDAssets}=await import('/app/hd-assets.mjs'),{PALHDPresenter}=await import('/app/engine/presenter.mjs');
  const assets=await new HDAssets().load(),results=[];
  const hash=a=>{let h=2166136261;for(const b of a)h=Math.imul(h^b,16777619);return h>>>0;};
  for(const [key,source]of Object.entries(fixture.pictures)){
   const chunk=Number(key);await assets.preloadChunk('fbp',chunk);
   const canvas=document.createElement('canvas');canvas.width=1280;canvas.height=800;
   const renderer=new PALHDPresenter(canvas,{assets,scale:4,palette:fixture.palettes[0],palettes:fixture.palettes});
   const pixels=new Uint8Array(source),before=hash(pixels);
   const base={id:1,width:320,height:200,pitch:320,depth:8,palette:fixture.palettes[0]};
   const packet={screen:1,events:[{op:'fbp',surface:1,archive:'fbp',chunk,frame:0,x:0,y:0,width:320,height:200,pixels,alpha:new Uint8Array(64000).fill(255)}],surfaces:[{...base,initial:true,pixels:new Uint8Array(64000)},{...base,initial:false,pixels}],palette:fixture.palettes[5]};
   renderer.present(packet);results.push({chunk,before,after:hash(pixels),stats:renderer.stats,image:canvas.toDataURL('image/png')});
  }return results;
 },fixture);
 for(const result of results){await fs.writeFile(`qa/ending-palette5-${result.chunk}.png`,Buffer.from(result.image.split(',')[1],'base64'));delete result.image;assert.equal(result.before,result.after);assert.equal(result.stats.overflows,0);assert.ok(result.stats.replacements>0);}
 assert.deepEqual(errors,[]);await fs.writeFile('qa/ending-palette-preview.json',JSON.stringify({syntheticPresentation:true,palette:5,results,errors},null,2));console.log('PASS three ending portraits, actual palette5 presentation, unchanged source indices.');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1});
