// 原版加强（辉光）对比截图（2026-12-16）：同一招放两次（fxplus=0 / 打开），从出招起每 200ms 截一张。
// 用法：node pal-25d/tools/fx_plus_compare.cjs <输出目录> [法术号,法术号,...]   需要 pal-game 预览服务器（4173）
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs/promises');
// 法术写法：号码，或 号码@方式——throw:物品（投掷）、coop:角色,角色（合击，先加队员）、item:物品（先给道具）；多个方式用 + 连
const _A=process.argv[3]||'328,322,313,334,354,349',OUT=process.argv[2],SPELLS=(_A.includes(';')?_A.split(';'):_A.split(',')).filter(Boolean);   // 有合击（coop:1,2）时用分号分隔
const SPELLS_=null;
(async()=>{const b=await chromium.launch({headless:true});const log={};try{
 await fs.mkdir(OUT,{recursive:true});
 for(const tok of SPELLS){const [sid,mode='']=tok.split('@'),spell=+sid,tag=tok.replace(/[@:,+]/g,'_');for(const plus of (process.env.ONLY==='plus'?[1]:[0,1])){
  const ctx=await b.newContext({viewport:{width:1280,height:800},recordVideo:process.env.VIDEO?{dir:OUT+'/_video',size:{width:1280,height:800}}:undefined}),p=await ctx.newPage(),errors=[],pt0=Date.now();p.on('pageerror',e=>errors.push(e.message));
  await p.goto('http://127.0.0.1:4173/app/full-game.html?test=1&qa=1'+(plus?'':'&fxplus=0')+(process.env.QUERY?'&'+process.env.QUERY:''));
  await p.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:90000});
  const save=await (await fetch('http://127.0.0.1:4173/engine/dist/qa/qa-opening-save.rpg')).arrayBuffer();
  await p.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...new Uint8Array(save)]);
  await p.locator('#start').click();
  const key=async(k,w=400)=>{await p.keyboard.press(k,{delay:130});await p.waitForTimeout(w);};
  await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await p.waitForTimeout(1000);await key('Enter',700);
  await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await p.waitForTimeout(3000);
  for(const k of ['ArrowDown','Enter','Enter'])await key(k,300);
  await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.inMainGame&&Module.palNativeState.scene>0;},{},{timeout:30000});
  // ITEMS="86:5,148:9"：开战前先给道具（酒神要酒，蛊类法术要蛊）；同时回满真气
  if(process.env.ITEMS)await p.evaluate(list=>{for(const it of list.split(',')){const [o,n]=it.split(':').map(Number);Module._PAL_HD_QA_AddItem(o,n||5);}},process.env.ITEMS);
  await p.evaluate(()=>{Module._PAL_HD_QA_SetCash?.(99999);Module._PAL_HD_Cheat?.(2,0);});
  for(const m of mode.split('+').filter(Boolean)){const [k,v]=m.split(':');
    if(k==='throw'||k==='item')await p.evaluate(o=>Module._PAL_HD_QA_AddItem(o,3),+v);
    if(k==='coop')for(const r of v.split(','))await p.evaluate(r=>Module._PAL_HD_QA_AddMember(r),+r);}
  const ok=await p.evaluate(sp=>Module._PAL_HD_QA_PrepareMagic(sp,6)&&Module._PAL_HD_QA_QueueBattle(6),spell);
  await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.inBattle;},{},{timeout:30000});await p.waitForTimeout(1800);
  let castAt;
  if(mode.includes('throw:')){await key('w');await key('Enter');await key('Enter');castAt=(Date.now()-pt0)/1000;await p.keyboard.press('Enter',{delay:130});}
  else if(mode.includes('coop:')){await key('ArrowRight');await key('ArrowRight');await key('Enter');await key('Enter');castAt=(Date.now()-pt0)/1000;await p.keyboard.press('Enter',{delay:130});}
  else{await key('ArrowLeft');await key('Enter');await key('Enter');castAt=(Date.now()-pt0)/1000;await p.keyboard.press('Enter',{delay:130});}
  const dir=`${OUT}/${tag}-${plus?'plus':'orig'}`;await fs.mkdir(dir,{recursive:true});
  await p.evaluate(()=>{window.__fr=0;window.__mx=0;let l=performance.now();const f=t=>{window.__fr++;window.__mx=Math.max(window.__mx,t-l);l=t;if(window.__fr<600)requestAnimationFrame(f);};requestAnimationFrame(f);});
  const t0=Date.now();for(let i=0;i<+(process.env.CAP||14);i++){await p.screenshot({path:`${dir}/${String(i).padStart(2,'0')}.png`});const w=t0+(i+1)*120-Date.now();if(w>0)await p.waitForTimeout(w);}
  const st=await p.evaluate(()=>palFullTest.presenter.fx?.stats);const fr=await p.evaluate(()=>({fps:Math.round(window.__fr/((performance.now()-0)/1e9)),frames:window.__fr,worst:Math.round(window.__mx),parts:palFullTest.presenter.fx?.particles?.length}));
  log[`${tag}-${plus}`]={ok,hits:st?.hits,casts:st?.casts,marks:st?.marks??0,castAt,frames:fr.frames,worstFrameMs:fr.worst,errors};console.log(tag,plus,JSON.stringify(log[`${tag}-${plus}`]));
  await p.close();if(process.env.VIDEO){const v=await p.video().path();await ctx.close();await fs.rename(v,`${OUT}/${tag}-${plus}.webm`);}else await ctx.close();
 }}
}finally{await fs.writeFile(`${OUT}/log.json`,JSON.stringify(log,null,1));await b.close();}})().catch(e=>{console.error(e);process.exit(1);});
