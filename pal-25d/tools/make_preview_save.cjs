// 做剧情预览存档：读底存档 → 执行 QA 夹具把队伍放到目标位置 → 用游戏菜单存到第 N 栏 → 导出 N.rpg。
// 用法：node pal-25d/tools/make_preview_save.cjs <底存档> <夹具地址十六进制> <输出文件> [栏位1-5] [截图目录]
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises');
const [,,BASE,FIX,OUTFILE,SLOT='5',SHOTS]=process.argv;
(async()=>{const b=await chromium.launch({headless:true});try{
 const page=await b.newPage({viewport:{width:1440,height:900}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:4173/app/full-game.html?test=1&qa=1');
 await page.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:90000});
 const native=()=>page.evaluate(()=>{Module._PAL_HD_ReadState();const s=Module.palNativeState;return {scene:s.scene,x:s.x,y:s.y,party:s.party.map(m=>m.name)};});
 let n=0;const shot=async t=>{if(SHOTS){await fs.mkdir(SHOTS,{recursive:true});await page.screenshot({path:`${SHOTS}/${String(n++).padStart(2,'0')}-${t}.png`});}};
 const key=async(k,settle=500)=>{await page.keyboard.press(k,{delay:120});await page.waitForTimeout(settle);};
 const save=await fs.readFile(BASE);await page.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...save]);
 await page.locator('#start').click();
 await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await page.waitForTimeout(1000);await key('Enter',700);
 await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await page.waitForTimeout(3000);
 for(const k of ['ArrowDown','Enter','Enter'])await key(k,300);
 await page.waitForTimeout(2500);
 await page.evaluate(a=>Module._PAL_HD_QA_RunScript(a),parseInt(FIX,16));await page.waitForTimeout(3000);
 console.log('placed',JSON.stringify(await native()));await shot('placed');
 const seq=JSON.parse(process.env.KEYS||'["Escape","ArrowUp","Enter","Enter","ArrowDown","ArrowDown","ArrowDown","ArrowDown","Enter"]');
 for(const k of seq){await key(k,700);await shot(k);}
 await page.waitForTimeout(1500);
 const bytes=await page.evaluate(s=>Array.from(Module.FS.readFile('/data/'+s+'.rpg')),SLOT);
 await fs.writeFile(OUTFILE,Buffer.from(bytes));console.log('wrote',OUTFILE,bytes.length);
 console.log('errors',errors);
}finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1);});
