// 水墨菜单第二批实测（2026-12-16）：开始画面、读档栏、状态页、金手指、炼蛊（挑料预览、笔记）、战斗菜单。
// 用法：[W=1920 H=1080 MOBILE=1] node pal-25d/tools/menu_test2.cjs <输出目录> [存档]   需要 pal-game 预览服务器（4173）
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs/promises'),path=require('path');
const ROOT=path.resolve(__dirname,'../..')+'/';
const OUT=process.argv[2],SAVE=process.argv[3]||ROOT+'pal-25d/qa/test-saves-2026-12-06/4.rpg';
const W=+(process.env.W||1920),H=+(process.env.H||1080),MOBILE=!!process.env.MOBILE;
(async()=>{const b=await chromium.launch({headless:true});try{
 await fs.mkdir(OUT,{recursive:true});
 const page=await b.newPage({viewport:{width:W,height:H},deviceScaleFactor:MOBILE?3:1,isMobile:MOBILE,hasTouch:MOBILE}),errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:4173/app/full-game.html?test=1&qa=1');
 await page.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:90000});
 await page.evaluate(()=>localStorage.removeItem('pal-cheats'));
 const key=async(k,settle=450)=>{await page.keyboard.press(k,{delay:120});await page.waitForTimeout(settle);};
 const save=await fs.readFile(SAVE);await page.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...save]);
 await page.locator('#start').click();
 await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await page.waitForTimeout(1000);await key('Enter',700);
 await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await page.waitForTimeout(3000);
 const menu=()=>page.evaluate(()=>{const m=Module.palMenuState;return m?{kind:m.kind,sel:m.selected,title:m.title,items:(m.items||[]).map(i=>i.text),desc:(m.items||[]).find((it,i)=>(it.index??i)===m.selected)?.description}:null;});
 let n=0;const shot=async tag=>{const m=await menu();await page.screenshot({path:`${OUT}/${String(n++).padStart(2,'0')}-${tag}.png`});console.log(tag,JSON.stringify(m)?.slice(0,260),'| h2:',await page.locator('#menu-shell h2').textContent().catch(()=>''),'| desc:',(await page.locator('#menu-shell .menu-description').textContent().catch(()=>'')).slice(0,80));};
 const moveTo=async text=>{for(let i=0;i<12;i++){const m=await menu();if(!m)return false;const at=m.items.indexOf(text);if(at<0)return false;if(at===m.sel)return true;await key(at>m.sel?'ArrowDown':'ArrowUp',300);}return true;};
 const back=async()=>{for(let i=0;i<6;i++){const m=await menu();if(m?.kind==='main')return;await key('Escape',800);}};
 const closeAll=async()=>{for(let i=0;i<6;i++){if(!(await menu()))return;await key('Escape',800);}};
 const native=()=>page.evaluate(()=>{Module._PAL_HD_ReadState();const s=Module.palNativeState;return {cash:s.cash,party:s.party.map(m=>m.name+':'+m.hp+'/'+m.maxHp),battle:s.inBattle};});
 await shot('start');
 await key('ArrowDown',300);await key('Enter',1000);await shot('load-slots');
 await key('Enter',3500);
 await page.evaluate(()=>{Module._PAL_HD_QA_RunScript(0x0AF72);});await page.waitForTimeout(2500);
 console.log('qa items',await page.evaluate(()=>[Module._PAL_HD_QA_AddItem(0x10E,1),Module._PAL_HD_Cheat(5,0)]));
 await key('Escape',1200);await shot('main');
 // 状态页
 if(await moveTo('状态')){await key('Enter',1200);await shot('status');await key('ArrowRight',900);await shot('status-2');await back();}
 // 金手指
 await moveTo('系统');await key('ArrowDown',500);await shot('cheat-focus');await key('Enter',700);await shot('cheat-panel');
 const before=await native();await key('Enter',600);const after=await native();console.log('cash',before.cash,'->',after.cash);await shot('cheat-cash');
 for(let i=0;i<5;i++)await key('ArrowDown',200);await key('Enter',500);await shot('cheat-toggle');
 console.log('flags',await page.evaluate(()=>localStorage.getItem('pal-cheats')));
 await key('Escape',700);await shot('main-after-cheat');await key('ArrowUp',500);
 // 炼蛊
 if(await moveTo('物品')){await key('Enter',1000);await shot('gu-menu');
  await moveTo('炼蛊');await key('Enter',1200);await shot('gu-pick-main');
  const m=await menu();const at=m?.items.indexOf('毒蛇卵');console.log('毒蛇卵 at',at);
  if(at>=0){await page.locator('#menu-shell .menu-option').nth(at).click();await page.waitForTimeout(1500);await shot('gu-sel-egg');
   await page.locator('#menu-shell .menu-confirm').click();await page.waitForTimeout(1800);await shot('gu-brewed');
   const m2=await menu();const at2=m2?.items.indexOf('毒蛇卵');if(at2>=0){await page.locator('#menu-shell .menu-option').nth(at2).click();await page.waitForTimeout(1500);}await shot('gu-preview');}
  await back();
  if(await moveTo('物品')){await key('Enter',1000);await moveTo('炼蛊笔记');await key('Enter',1200);await shot('gu-note');await back();}}
 // 战斗
 await closeAll();await page.waitForTimeout(800);
 console.log('battle',await page.evaluate(()=>Module._PAL_HD_QA_QueueBattle(6)));
 for(let i=0;i<40;i++){await page.waitForTimeout(500);const m=await menu();if(m?.kind==='battle-actions')break;}
 await shot('battle');await key('ArrowRight',600);await key('Enter',1200);await shot('battle-magic');await key('Escape',800);
 console.log('native',JSON.stringify(await native()));
 console.log('errors',JSON.stringify(errors));
}finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1);});
