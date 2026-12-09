// 做四人试玩存档：读“苗人首领战前”存档，补成四人，走进客栈（场景 4），停在开战前，存到第 5 栏。
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises'),assert=require('node:assert/strict');
const ROOT='F:/aiworkspace/codexworkspace/rea/PAL/';process.chdir(ROOT);
const {plan}=require(ROOT+'tests/pc-pre-suzhou-route-grid.cjs');
const SRC=ROOT+'qa/character-fixes/2026-11-26-character15-pre-suzhou/natural-story-sword-retry/natural-before-chief-prepared.rpg';
const OUT=process.argv[2];const STEP=process.argv[3]||'all';
const keys={l:'ArrowLeft',r:'ArrowRight',u:'ArrowUp',d:'ArrowDown',e:'Enter',x:'Escape'};
(async()=>{const b=await chromium.launch({headless:true});try{
 await fs.mkdir(OUT,{recursive:true});
 const page=await b.newPage({viewport:{width:1440,height:900}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:4173/app/full-game.html?test=1&qa=1&atb=1&four=1');await page.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:90000});
 const native=()=>page.evaluate(()=>{Module._PAL_HD_ReadState();return Module.palNativeState;});
 const shot=n=>page.screenshot({path:OUT+'/'+n+'.png'});
 const key=async(n,ms=140,settle=350)=>{await page.keyboard.press(keys[n]||n,{delay:ms});await page.waitForTimeout(settle);};
 const hold=async(n,pred,timeout=25000)=>{await page.keyboard.down(keys[n]);const t=Date.now();try{while(!pred(await native())){if(Date.now()-t>timeout)throw Error('hold timeout');await page.waitForTimeout(12);}}finally{await page.keyboard.up(keys[n]);}};
 const walk=async(x,y,avoid=[],stop)=>{const s=await native(),obs=[...avoid];for(const e of s.events.filter(e=>e.state>=2))for(let dx=-16;dx<=16;dx+=16)for(let dy=-16;dy<=16;dy+=8){const ex=Math.round(e.x/16)*16+dx,ey=Math.round(e.y/8)*8+dy;if(Math.abs(ex-e.x)+2*Math.abs(ey-e.y)<16)obs.push([ex,ey]);}
  const path=plan(s.map,[s.x,s.y],[x,y],obs);if(!path)throw Error('no path '+[s.x,s.y]+'->'+[x,y]);
  for(let i=0;i<path.length;){const n=path[i][0];do{i++;}while(path[i]?.[0]===n);const tx=path[i-1][1],ty=path[i-1][2];await hold(n,a=>(a.x===tx&&a.y===ty)||stop?.(a));if(stop?.(await native()))return;}};
 const event=(s,id)=>s.events.find(o=>o.id===id);
 const portal=async(id,dest)=>{const s=await native(),e=event(s,id),avoid=[];assert(e,'no portal '+id);for(const n of s.events.filter(n=>n.state>=2))for(let dx=-16;dx<=16;dx+=16)for(let dy=-16;dy<=16;dy+=8)if(Math.abs(dx)+2*Math.abs(dy)<16)avoid.push([n.x+dx,n.y+dy]);
  const reach=(e.mode-4)*32+16,paths=[];for(let x=Math.floor((e.x-reach)/16)*16;x<=e.x+reach;x+=16)for(let y=Math.floor((e.y-reach/2)/8)*8;y<=e.y+reach/2;y+=8)if(Math.abs(x-e.x)+2*Math.abs(y-e.y)<reach){const p=plan(s.map,[s.x,s.y],[x,y],avoid);if(p)paths.push({x,y,n:p.length});}
  paths.sort((a,b)=>a.n-b.n);assert(paths.length,'no reach');await walk(paths[0].x,paths[0].y,[],a=>a.scene!==s.scene);await page.waitForTimeout(1500);assert.equal((await native()).scene,dest);};
 const save=await fs.readFile(SRC);await page.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...save]);await page.locator('#start').click();
 await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await page.waitForTimeout(1000);await key('e',180,700);
 await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await page.waitForTimeout(3000);
 for(const k of ['d','e','e'])await key(k,130,300);
 await page.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.party.length===4;},{},{timeout:30000});await page.waitForTimeout(1500);
 let s=await native();console.log('loaded',s.scene,s.x,s.y,s.party.map(m=>m.name+' Lv'+m.level+' '+m.hp));await shot('01-loaded-four');
 await portal(95,4);s=await native();console.log('inn',s.scene,s.x,s.y);await shot('02-inn');
 if(STEP==='probe'){ // 只探路：一直走到开战，记录开战前一刻的位置
  let last=null;await walk(1104,1640,[],a=>{if(!a.inBattle)last=[a.x,a.y];return a.inBattle;});console.log('battle at, last pos',JSON.stringify(last),(await native()).inBattle);await page.waitForTimeout(1500);await shot('03-battle');return;}
 if(process.env.STOP_AT){const [x,y]=process.env.STOP_AT.split(',').map(Number);await walk(x,y);s=await native();console.log('stop',s.x,s.y,s.inBattle);await shot('03-stop');}
 // 存档：Esc → 系统 → 存档 → 第 5 栏
 await key('x',130,900);await shot('04-menu');for(let i=0;i<3;i++)await key('d');await key('e',130,900);await shot('05-system');
 await key('e',130,900);await shot('06-slots');for(let i=0;i<4;i++)await key('d');await shot('07-slot5');await key('e',130,1500);await shot('08-saved');
 for(let i=0;i<3;i++)await key('x',130,500);
 const names=await page.evaluate(()=>Module.FS.readdir('/data').filter(n=>/\.rpg$/.test(n)));console.log('files',names);
 if(names.includes('5.rpg')){const bytes=Buffer.from(await page.evaluate(()=>Array.from(Module.FS.readFile('/data/5.rpg'))));await fs.writeFile(OUT+'/5.rpg',bytes);console.log('saved 5.rpg scene',bytes.readUInt16LE(8),bytes.length);}
 console.log('errors',errors);
}finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1);});
