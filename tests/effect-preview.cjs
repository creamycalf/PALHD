const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
(async()=>{const b=await chromium.launch({headless:true});try{const p=await b.newPage({viewport:{width:1400,height:1100}});await p.goto('http://127.0.0.1:4176/app/engine/preview.html');await p.evaluate(async()=>{
 document.body.innerHTML='<canvas id="preview" width="1400" height="1100"></canvas>';document.body.style.margin='0';const c=document.querySelector('#preview');c.style.width='1400px';c.style.height='1100px';const ctx=c.getContext('2d');ctx.fillStyle='#182c28';ctx.fillRect(0,0,1400,1100);
 for(let i=0;i<3;i++){const im=new Image();im.src=`/resources/pal98-hd/effects/fire-${i}-v1.png`;await im.decode();ctx.drawImage(im,0,0,im.width,im.height,10+i*460,30,440,Math.min(1000,440*im.height/im.width));}
 });await p.screenshot({path:'qa/effects-alpha-preview.png'});}finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1});
