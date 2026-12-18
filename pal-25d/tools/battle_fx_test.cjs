// 李逍遥战斗演出实测（需先运行 node tools/server.mjs，端口 4173）。用法：node pal-25d/tools/battle_fx_test.cjs <法术对象号 345|346|363> [敌队 6] [战场 6] [标签] [off=关闭演出] [attack=普通攻击]
// 2026-12-06：第 7 个参数 item:<道具号> 只加道具（酒神要酒 86）； throw:<道具号> 投掷（QA 加 3 个），coop:<角色,角色> 加队友后放合击；每次都给 99999 钱（铜钱镖、乾坤一掷要钱）
// ：QA 构建 + 开场存档，放指定法术打蜜蜂，演出期间每 100ms 截一张输出画面
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises'),path=require('node:path');
const ROOT='F:/aiworkspace/codexworkspace/rea/PAL/';
const spell=Number(process.argv[2]||345),team=Number(process.argv[3]||6),field=Number(process.argv[4]||6),tag=process.argv[5]||String(spell),fxOff=process.argv[6]==='off';
const OUT=ROOT+'pal-25d/qa/battle-fx-2026-12-04/'+tag+'/';
(async()=>{const b=await chromium.launch({headless:true});try{
 await fs.rm(OUT,{recursive:true,force:true});await fs.mkdir(OUT,{recursive:true});
 const p=await b.newPage({viewport:{width:1440,height:1000}}),errors=[];p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
 await p.route('**/engine/dist/bridge/sdlpal.*',r=>r.fulfill({path:path.resolve(ROOT+'engine/dist/qa/'+new URL(r.request().url()).pathname.split('/').pop())}));
 await p.goto(`http://127.0.0.1:4173/app/full-game.html?test=1${fxOff?'&fx=0':''}`);await p.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:90000});
 const save=await fs.readFile(ROOT+'engine/qa-opening-save.rpg');
 await p.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...save]);await p.locator('#start').click();
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await p.waitForTimeout(1000);await p.keyboard.press('Enter',{delay:180});
 await p.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await p.waitForTimeout(3000);
 const key=async k=>{await p.keyboard.press(k,{delay:130});await p.waitForTimeout(400);};for(const k of ['ArrowDown','Enter','Enter'])await key(k);
 await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.scene===2&&Module.palNativeState.inMainGame;},{},{timeout:30000});
 const mode=process.argv[7]||'';
 const ok=await p.evaluate(({spell,field,team,mode})=>{
  window.fxShots=[];window.fxTimer=null;const fx=palFullTest.presenter.fx,out=palFullTest.presenter.output;
  window.fxTimer=setInterval(()=>{if((window.fxOffCap&&fxShots.length<40)||((fx.cast||fx.kicks.length)||fxShots.length&&fxShots.length<40&&performance.now()-fxShots.at(-1).at<300)&&fxShots.length<40){const c=fx.cast;fxShots.push({at:performance.now(),t:c?Math.round(fx.clock()):null,i:c?.i,k:c?.key,comp:fx.stats.composed+fx.stats.rafComposed,cap:fx.captured,url:out.toDataURL('image/jpeg',0.85)});}},100);
  Module._PAL_HD_QA_SetCash?.(99999);
  if(mode.startsWith('throw:'))Module._PAL_HD_QA_AddItem(Number(mode.slice(6)),3);
  if(mode.startsWith('coop:'))for(const r of mode.slice(5).split(','))Module._PAL_HD_QA_AddMember(Number(r));
  if(mode.startsWith('item:'))Module._PAL_HD_QA_AddItem(Number(mode.slice(5)),3);   // 例：酒神每次消耗道具 86（酒）
  return Module._PAL_HD_QA_PrepareMagic(spell,field)&&Module._PAL_HD_QA_QueueBattle(team);
 },{spell,field,team,mode});
 if(!ok)throw Error('QA prepare failed');
 await p.waitForFunction(()=>{Module._PAL_HD_ReadState();return Module.palNativeState.inBattle;},{},{timeout:30000});await p.waitForTimeout(1800);
 await p.screenshot({path:OUT+'command.png'});
 if(mode==='attack'){await key('Enter');await key('Enter');}
 else if(mode.startsWith('throw:')){await key('w');await key('Enter');await key('Enter');await key('Enter');}
 else if(mode.startsWith('coop:')){await key('ArrowRight');await key('Enter');await key('Enter');await key('Enter');}
 else{await key('ArrowLeft');await key('Enter');await key('Enter');await key('Enter');}
 if(fxOff)await p.waitForTimeout(600),await p.evaluate(()=>{window.fxOffCap=true;});   // 原版对比：没有演出时按时截 40 张
 await p.waitForTimeout(9000);
 const res=await p.evaluate(()=>({cov:[...palFullTest.presenter.coverage.keys()].filter(k=>k.startsWith('fire')||k.startsWith('f:')||k.startsWith('data')).join(' '),stats:{...palFullTest.presenter.fx.stats},shots:fxShots.map(s=>({t:s.t,i:s.i,k:s.k,comp:s.comp,cap:s.cap,url:s.url}))}));
 let n=0;for(const s of res.shots){await fs.writeFile(OUT+`f${String(n++).padStart(2,'0')}_t${s.t}_i${s.i}.jpg`,Buffer.from(s.url.split(',')[1],'base64'));}
 if(process.env.FX_TRACE)console.log(res.shots.map(s=>`${s.k}:${s.t}:${s.comp}:${s.cap?1:0}`).join(' '));
 console.log(JSON.stringify({tag,cov:res.cov,stats:res.stats,shots:res.shots.length,errors:errors.slice(0,5)}));
}finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1);});
