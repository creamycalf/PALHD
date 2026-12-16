// 菜单实测截图（2026-12-16 水墨菜单）：读测试存档进游戏，按 Esc 打开菜单，逐页进入并截图。
// 用法：[W=1920 H=1080 MOBILE=1 MENU=old] node pal-25d/tools/menu_test.cjs <输出目录> [存档]
// 需要预览服务器 pal-game（127.0.0.1:4173）在跑。
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs/promises'),path=require('path');
const ROOT=path.resolve(__dirname,'../..')+'/';
const OUT=process.argv[2],SAVE=process.argv[3]||ROOT+'pal-25d/qa/test-saves-2026-12-06/4.rpg';
const W=+(process.env.W||1920),H=+(process.env.H||1080),MOBILE=!!process.env.MOBILE;
(async()=>{const b=await chromium.launch({headless:true});try{
 await fs.mkdir(OUT,{recursive:true});
 const page=await b.newPage({viewport:{width:W,height:H},deviceScaleFactor:MOBILE?3:1,isMobile:MOBILE,hasTouch:MOBILE}),errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:4173/app/full-game.html?test=1'+(process.env.PLAIN?'':'&qa=1')+(process.env.MENU?'&menu='+process.env.MENU:''));
 await page.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:90000});
 const key=async(k,settle=450)=>{await page.keyboard.press(k,{delay:120});await page.waitForTimeout(settle);};
 const save=await fs.readFile(SAVE);await page.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...save]);
 await page.locator('#start').click();
 await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await page.waitForTimeout(1000);await key('Enter',700);
 await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await page.waitForTimeout(3000);
 for(const k of ['ArrowDown','Enter','Enter'])await key(k,300);
 await page.waitForTimeout(3500);
 const menu=()=>page.evaluate(()=>{const m=Module.palMenuState;return m?{kind:m.kind,sel:m.selected,items:(m.items||[]).map(i=>i.text)}:null;});
 let n=0;const shot=async tag=>{const m=await menu();await page.screenshot({path:`${OUT}/${String(n++).padStart(2,'0')}-${tag}.png`});console.log(tag,JSON.stringify(m));};
 const pick=async text=>{for(let i=0;i<12;i++){const m=await menu();if(!m)return false;const at=m.items.indexOf(text);if(at<0)return false;if(at===m.sel)break;await key(at>m.sel?'ArrowDown':'ArrowUp',300);}await key('Enter',900);return true;};
 if(process.env.PRE){console.log('pre',await page.evaluate(a=>Module._PAL_HD_QA_RunScript(a),parseInt(process.env.PRE,16)));await page.waitForTimeout(2500);}
 await key('Escape',1200);await shot('main');
 for(const k of ['ArrowDown','ArrowDown'])await key(k,300);await shot('main-sel');
 const back=async()=>{for(let i=0;i<5;i++){const m=await menu();if(m?.kind==='main')return;await key('Escape',800);}};
 if(await pick('物品')){await shot('item-menu');await key('ArrowDown',300);await key('Enter',900);await shot('inventory');await back();}
 if(await pick('仙术')){await shot('magic-who');await key('Enter',900);await shot('magic');await back();}
 if(await pick('系统')){await shot('system');await key('Enter',900);await shot('save-slots');await back();}
 if(await pick('系统')){await key('ArrowDown',300);await key('Enter',900);await shot('load-slots');await back();}
 const closeAll=async()=>{for(let i=0;i<5;i++){if(!(await menu()))return;await key('Escape',800);}};
 for(const [tag,env] of [['shop-buy','BUY'],['shop-sell','SELL']])if(process.env[env]){await closeAll();await page.waitForTimeout(800);
  page.evaluate(a=>Module._PAL_HD_QA_RunScript(a),parseInt(process.env[env],16));await page.waitForTimeout(2500);await shot(tag);await key('ArrowDown',300);await key('ArrowDown',300);await shot(tag+'-2');await closeAll();}
 console.log('errors',JSON.stringify(errors));
}finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1);});
