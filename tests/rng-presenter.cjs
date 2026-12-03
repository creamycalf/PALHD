const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert=require('node:assert/strict');
(async()=>{const b=await chromium.launch();try{
 const p=await b.newPage();await p.goto(`http://127.0.0.1:${process.env.PAL_TEST_PORT||4173}/app/engine/preview.html`);
 const r=await p.evaluate(async()=>{
  const {PALHDPresenter}=await import('/app/engine/presenter.mjs');
  const palette=new Uint8Array(1024);for(let i=0;i<256;i++){palette[i*4]=i;palette[i*4+3]=255;}
  const assets={paletteBasis:()=>0,draw(ctx,a,c,f){if(f!==0)return false;ctx.fillStyle='rgb(0 200 0)';ctx.fillRect(0,0,2,1);return true;}};
  const renderer=new PALHDPresenter(document.createElement('canvas'),{palette,assets,scale:1});
  const snapshot=(pixels,initial=false)=>({id:1,width:2,height:1,pitch:2,depth:8,pixels:Uint8Array.from(pixels),initial});
  const play=(frame,values)=>renderer.present({screen:1,surfaces:[snapshot(values,!renderer.surfaces.size)],events:[{op:'rng',surface:1,archive:'rng',chunk:0,frame,snapshot:snapshot(values)}]});
  const pixel=()=>[...renderer.context.getImageData(0,0,2,1).data];
  play(0,[20,30]);const hd=pixel();play(1,[20,30]);const missing=pixel();
  renderer.enabled=false;play(0,[40,50]);const disabled=pixel();
  renderer.enabled=true;play(0,[20,30]);renderer.present({screen:1,events:[],surfaces:[snapshot([21,30])]});const laterWrite=pixel();
  return{hd,missing,disabled,laterWrite};
 });
 assert.deepEqual(r.hd,[0,200,0,255,0,200,0,255]);assert.deepEqual(r.missing,[20,0,0,255,30,0,0,255]);assert.deepEqual(r.disabled,[40,0,0,255,50,0,0,255]);assert.deepEqual(r.laterWrite,[21,0,0,255,0,200,0,255]);console.log('PASS RNG missing-image fallback, disabled HD, unchanged pixels, subsequent native writes.');
}finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1});
