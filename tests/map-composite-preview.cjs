const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const [map=2,x=80,y=880,extent=1200]=process.argv.slice(2).map(Number);
if(![map,x,y,extent].every(Number.isFinite)||extent<=0)throw Error('Usage: MAP X Y EXTENT');
(async()=>{const b=await chromium.launch({headless:true});try{
 const p=await b.newPage({viewport:{width:1300,height:1300}}),errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.goto('http://127.0.0.1:4176/app/engine/preview.html');
 const segments=await p.evaluate(async({map,x,y,extent})=>{
  const {HDMaps}=await import('/app/engine/maps.mjs');const maps=await new HDMaps().load();await maps.prepareMap(map);
  document.body.innerHTML='<canvas id="preview" width="1280" height="1280"></canvas>';document.body.style.margin='0';
  const c=document.querySelector('#preview');c.style.width='1280px';c.style.height='1280px';const ctx=c.getContext('2d');ctx.fillStyle='black';ctx.fillRect(0,0,1280,1280);ctx.scale(1280/extent,1280/extent);
  maps.background({context:ctx,mapInfo:{map,viewport:{x,y}}});
  return maps.segments.filter(s=>s.map===map).map(s=>({id:s.id,loaded:!!s.bitmap,failed:!!s.failed}));
 },{map,x,y,extent});
 if(errors.length||segments.some(s=>!s.loaded))throw Error(JSON.stringify({errors,segments}));
 const path=`qa/map-${map}-composite-${x}-${y}-${extent}.png`;await p.screenshot({path});console.log(JSON.stringify({path,segments:segments.length,errors}));
}finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1});
