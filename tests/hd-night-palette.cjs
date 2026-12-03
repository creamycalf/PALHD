const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert=require('node:assert/strict');
(async()=>{const b=await chromium.launch({headless:true});try{const p=await b.newPage();await p.goto('http://127.0.0.1:4173/');const r=await p.evaluate(async()=>{
  const {PALHDPresenter}=await import('/app/engine/presenter.mjs');
  const {nightPaletteGains}=await import('/app/engine/night-palette.mjs');
  const palettes=await fetch('/resources/pal98-hd/palettes.json').then(r=>r.json());const night=await fetch('/resources/pal98-hd/night-palette.json').then(r=>r.json());const day=palettes[0];
  const canvas=document.createElement('canvas');canvas.width=3;canvas.height=1;const ctx=canvas.getContext('2d');
  const renderer=new PALHDPresenter(canvas,{palette:day,palettes,nightPalette:night,scale:1});
  const state={basis:new Uint8Array(3),native:{width:3,height:1,pixels:new Uint8Array([16,100,16])}};
  const sample=palette=>{ctx.putImageData(new ImageData(new Uint8ClampedArray([111,122,133,255,111,122,133,255,...day.slice(64,68)]),3,1),0,0);renderer.palette=palette;renderer.applyPalette(state);return [...ctx.getImageData(0,0,3,1).data];};
  const half=night.map((v,i)=>i%4===3?v:Math.floor(v/2));return {full:sample(night),half:sample(half),black:sample(night.map((v,i)=>i%4===3?v:0)),expectedNative:night.slice(64,68),dayRejected:nightPaletteGains(day,night,day)===null};
});assert.deepEqual(r.full.slice(0,4),r.full.slice(4,8),'Same HD color must not inherit old native silhouettes');assert.deepEqual(r.full.slice(8),r.expectedNative,'Unreplaced native pixels must retain exact palette colors');assert(r.dayRejected);assert.deepEqual(r.black,[0,0,0,255,0,0,0,255,0,0,0,255]);for(let i=0;i<3;i++)assert(Math.abs(r.half[i]-r.full[i]/2)<=1);console.log('PASS night HD color independence, native palette fidelity, fade and black.');}finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
