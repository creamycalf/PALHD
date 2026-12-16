// 剧情补丁层 QA：读存档进游戏后，直接执行一段原版脚本（默认 02805：煎药童子说药方），
// 一路按回车推进，定时截图并记录场景号，用来验证新插入的剧情段落。
// 用法：node pal-25d/tools/story_test.cjs <输出目录> [脚本地址十六进制] [存档] [最多步数]
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises');
const ROOT='F:/aiworkspace/codexworkspace/rea/PAL/';
const OUT=process.argv[2]||ROOT+'pal-25d/qa/story-2026-12-10';
const ADDR=parseInt(process.argv[3]||'2805',16);
const SAVE=process.argv[4]||ROOT+'pal-25d/qa/test-saves-2026-12-06/1.rpg';
const STEPS=+(process.argv[5]||60);
const ATB=process.env.ATB==='1';
const KS=process.env.KEYS?process.env.KEYS.split(','):null; // 每一步按的键（默认 Enter），如 KEYS=Enter,End,Enter,Escape
(async()=>{const b=await chromium.launch({headless:true});try{
 await fs.mkdir(OUT,{recursive:true});
 const page=await b.newPage({viewport:{width:1440,height:900}}),errors=[],logs=[];
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{const t=m.text();if(/story/i.test(t))logs.push(t);});
 await page.goto('http://127.0.0.1:4173/app/full-game.html?test=1'+(process.env.PLAIN?'':'&qa=1')+(ATB?'&atb=1':''));
 await page.waitForFunction(()=>window.palFullTest?.state().ready,{},{timeout:90000});
 const native=()=>page.evaluate(()=>{Module._PAL_HD_ReadState();const s=Module.palNativeState;return {scene:s.scene,x:s.x,y:s.y,party:s.party.map(m=>m.name)};});
 const key=async(k,settle=450)=>{await page.keyboard.press(k,{delay:120});await page.waitForTimeout(settle);};
 const save=await fs.readFile(SAVE);await page.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...save]);
 await page.locator('#start').click();
 await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:60000});await page.waitForTimeout(1000);await key('Enter',700);
 await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:60000});await page.waitForTimeout(3000);
 for(const k of ['ArrowDown','Enter','Enter'])await key(k,300);
 await page.waitForTimeout(2500);
 const patch=await page.evaluate(()=>({scripts:Module.palStoryScripts,hooks:Module.palStoryHooks,msgs:Module.palStoryMsgs}));
 console.log('patch',JSON.stringify(patch),'start',JSON.stringify(await native()));
 if(process.env.PRE){const pre=parseInt(process.env.PRE,16);console.log('pre',process.env.PRE,await page.evaluate(a=>Module._PAL_HD_QA_RunScript(a),pre));await page.waitForTimeout(2500);console.log("pre party",JSON.stringify(await native()));}
 if(process.env.HOLD){for(const k of process.env.HOLD.split(',')){await page.keyboard.down(k);await page.waitForTimeout(+(process.env.HOLDMS||900));await page.keyboard.up(k);}console.log('after hold',JSON.stringify(await native()));}
 if(ADDR){const ok=await page.evaluate(a=>Module._PAL_HD_QA_RunScript(a),ADDR);console.log('run',ADDR.toString(16),ok);}
 if(process.env.NATIVE)await page.getByRole('button',{name:'原版画面'}).click();
 let last=-1;
 for(let i=0;i<STEPS;i++){
  await page.waitForTimeout(700);
  const s=await native();
  if(process.env.BOSSLOG)console.log('boss',i,await page.evaluate(()=>Module._PAL_StoryBossHP?Module._PAL_StoryBossHP():'na'));
  if(s.scene!==last){console.log('step',i,'scene',s.scene,'pos',s.x,s.y,'party',s.party.join('/'));last=s.scene;}
  await page.screenshot({path:`${OUT}/${String(i).padStart(2,'0')}-s${s.scene}.png`});
  await key(KS?(KS[i]||'Enter'):'Enter',300);
 }
 // AFTER=<十六进制地址>：主段跑完后再执行一段脚本（如把队伍挪到下一个触发点），再截 AFTERSTEPS 步（默认 10）
 if(process.env.AFTER){console.log('after',process.env.AFTER,await page.evaluate(a=>Module._PAL_HD_QA_RunScript(a),parseInt(process.env.AFTER,16)));
  for(let i=0;i<+(process.env.AFTERSTEPS||10);i++){await page.waitForTimeout(700);const s=await native();
   if(s.scene!==last){console.log('astep',i,'scene',s.scene,'pos',s.x,s.y);last=s.scene;}
   await page.screenshot({path:`${OUT}/a${String(i).padStart(2,'0')}-s${s.scene}.png`});await key('Enter',300);}}
 console.log('final',JSON.stringify(await native()));
 console.log('logs',logs.slice(0,10));console.log('errors',errors);
}finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1);});
