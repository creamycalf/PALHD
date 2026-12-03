// Side-by-side source / actual HDAssets renderer, for human visual review.
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises');
(async()=>{const archive=process.argv[2]||'fire',chunk=Number(process.argv[3]||5),catalog=JSON.parse(await fs.readFile(`resources/pal98-catalog/${archive}/manifest.json`,'utf8')),group=catalog.assets.find(g=>g.chunk===chunk);
 const selected=process.argv[4]?.split(',').map(Number);if(selected)group.frames=group.frames.filter(f=>selected.includes(f.frame));
 if(!group.frames.length)throw Error('No matching source frames');
 const source='data:image/png;base64,'+(await fs.readFile('resources/pal98-catalog/'+group.atlas)).toString('base64');
 const cellWidth=Math.max(...group.frames.map(f=>f.sourceSize[0]))*4+20,cellHeight=Math.max(...group.frames.map(f=>f.sourceSize[1]))*4+48,columns=Math.max(1,Math.min(4,Math.floor(1600/(cellWidth*2)))),rows=Math.ceil(group.frames.length/columns),width=cellWidth*2*columns,height=cellHeight*rows;
 const browser=await chromium.launch({headless:true});try{const page=await browser.newPage({viewport:{width:Math.max(800,width),height:Math.min(1200,height)}});await page.goto('http://127.0.0.1:4176/app/engine/preview.html');await page.evaluate(async({archive,chunk,group,source,cellWidth,cellHeight,columns,width,height})=>{
 const {HDAssets}=await import('/app/hd-assets.mjs'),assets=await new HDAssets().load();await assets.preloadChunk(archive,chunk);const im=new Image();im.src=source;await im.decode();document.body.innerHTML='<canvas></canvas>';document.body.style.margin='0';const canvas=document.querySelector('canvas');canvas.width=width;canvas.height=height;const ctx=canvas.getContext('2d');ctx.fillStyle='#1d302c';ctx.fillRect(0,0,width,height);
 for(let i=0;i<group.frames.length;i++){const f=group.frames[i],x=i%columns*cellWidth*2,y=Math.floor(i/columns)*cellHeight;ctx.fillStyle='#e5e7d4';ctx.font='16px sans-serif';ctx.fillText(`${f.id} Original / HD`,x+8,y+20);ctx.imageSmoothingEnabled=false;ctx.drawImage(im,...f.rect,x+10,y+34,f.sourceSize[0]*4,f.sourceSize[1]*4);ctx.save();ctx.translate(x+cellWidth+10,y+34);ctx.scale(4,4);assets.draw(ctx,archive,chunk,f.frame,0,0,...f.sourceSize);ctx.restore();}
 },{archive,chunk,group,source,cellWidth,cellHeight,columns,width,height});await page.locator('canvas').screenshot({path:`qa/atlas-${archive}-${chunk}.png`});console.log(`qa/atlas-${archive}-${chunk}.png`);}finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
