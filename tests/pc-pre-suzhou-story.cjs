// Traverse a fresh game through the normal PC keyboard input. Optional
// commands on stdin help explore subsequent steps without saving the game.
const {chromium}=require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs/promises');
const readline=require('node:readline');
const assert=require('node:assert/strict');
const {plan}=require('./pc-pre-suzhou-route-grid.cjs');
const {enableStoryCompare}=require('../qa/character-audit/story-compare-hook.cjs');
const firstBattle=process.argv.includes('--first-battle');
const yuhang=firstBattle||process.argv.includes('--yuhang');
const dir=process.env.PAL_HERO_ROUTE_DIR||(firstBattle?'qa/pc-remaster-stage1/hero-battle-replay':yuhang?'qa/pc-remaster-stage1/hero-native-route-replay':'qa/pc-remaster-stage1/hero-native-route');
const url='http://127.0.0.1:'+(process.env.PAL_TEST_PORT||4192)+'/app/full-game.html?test=1';
const keys={l:'ArrowLeft',r:'ArrowRight',u:'ArrowUp',d:'ArrowDown',e:'Enter',x:'Escape'};

async function main() {
  await fs.mkdir(dir,{recursive:true});
  const browser=await chromium.launch({headless:true});
  const context=await browser.newContext({viewport:{width:1280,height:850}});
  const page=await context.newPage();
  try {
    const errors=[],actions=[];
    if(process.env.PAL_ENGINE_CANDIDATE)await page.route('**/engine/dist/bridge/sdlpal.*',route=>route.fulfill({path:require('node:path').resolve(process.env.PAL_ENGINE_CANDIDATE,route.request().url().split('/').pop())}));
    page.on('pageerror',error=>errors.push(error.message));
    await page.goto(url);
    await page.waitForFunction(()=>window.palFullTest?.state().ready,{}, {timeout:60000});
    assert.equal(await page.evaluate(()=>fetch('/app/full-game.mjs').then(r=>r.text())),await fs.readFile('app/full-game.mjs','utf8'));
    await page.evaluate(()=>{
      const present=Module.palHDFrame;
      const measured=window.routeMeasurement={checks:0,mismatch:0,frames:{},draws:{},replacements:{},partyFrames:[],frameSnapshots:{}};
      const assets=palFullTest.presenter.assets;
      const draw=assets.draw;
      assets.draw=function(context,archive,chunk,frame,...args){
        const succeeded=draw.call(this,context,archive,chunk,frame,...args);
        if(succeeded&&((archive==='mgo'&&chunk===208)||(archive==='f'&&chunk===0))){
          const key=[archive,chunk,frame].join(':');
          const image=this.frames.get(key)?.image;
          const record=measured.replacements[key]??={image,successes:0};
          record.successes++;
        }
        return succeeded;
      };
      let lastParty='';
      Module.palHDFrame=packet=>{
        const before=Module._PAL_HD_ScreenHash();
        present(packet);
        measured.checks++;
        if(before!==Module._PAL_HD_ScreenHash())measured.mismatch++;
        Module._PAL_HD_ReadState();
        const {party,scene,x,y,direction,frame,inBattle}=Module.palNativeState;
        const player=party[0];
        if(!player)return;
        const pkey=[scene,player.role,player.sprite,inBattle].join(':');
        if(pkey!==lastParty){measured.partyFrames.push({scene,x,y,direction,frame,inBattle,role:player.role,sprite:player.sprite,battleSprite:player.battleSprite});lastParty=pkey;}
        const targets=inBattle?packet.events.filter(e=>e.archive==='f'&&e.chunk===player.battleSprite):packet.events.filter(e=>e.archive==='mgo'&&e.chunk===player.sprite);
        for(const e of targets){
          const key=[e.archive,e.chunk,e.frame].join(':');
          measured.draws[key]=(measured.draws[key]||0)+1;
          if(!measured.frames[key]){
            measured.frames[key]={scene,x,y,direction,frame,rect:[e.x,e.y,e.width,e.height]};
            if((e.archive==='f'||![2,193,627].includes(e.chunk))&&!e.shadow)measured.frameSnapshots[key]=document.querySelector('#hd-screen').toDataURL();
          }
        }
      };
    });
    const writeComparison=await enableStoryCompare(page,[193,208,627]);
    const native=()=>page.evaluate(()=>{Module._PAL_HD_ReadState();return Module.palNativeState;});
    const brief=({scene,map,x,y,direction,frame,party,inventory,inBattle,inMainGame})=>({scene,map,x,y,direction,frame,party,inventory,inBattle,inMainGame});
    const record=async (label)=>{
      const state=await native();
      const measured=await page.evaluate(()=>routeMeasurement);
      for(const [key,value] of Object.entries(measured.frameSnapshots)){
        await fs.writeFile(dir+'/'+key.replaceAll(':','-')+'.png',Buffer.from(value.split(',')[1],'base64'));
      }
      delete measured.frameSnapshots;
      await fs.writeFile(dir+'/route.json',JSON.stringify({url,actions,state,measured,errors},null,2));
      await page.screenshot({path:dir+'/'+label+'.png'});
      console.log(JSON.stringify(brief(state)));
    };
    const key=async (name,ms=140,settle=300)=>{
      const before=brief(await native());
      await page.keyboard.press(keys[name]||name,{delay:ms});
      await page.waitForTimeout(settle);
      const after=brief(await native());
      actions.push({key:name,ms,settle,before,after});
    };
    const advance=async (label,predicate,maxPresses=40)=>{
      for(let i=0;i<=maxPresses;i++){
        if(predicate(await native()))return;
        if(i<maxPresses)await key('e',130,260);
      }
      throw Error(label+' did not reach its expected native state');
    };
    const hold=async (name,label,predicate,timeout=25000)=>{
      const before=brief(await native());
      await page.keyboard.down(keys[name]);
      const start=Date.now();
      try {
        while(!predicate(await native())){
          if(Date.now()-start>timeout)throw Error(label+' did not reach its expected native state');
          await page.waitForTimeout(12);
        }
      } finally {
        await page.keyboard.up(keys[name]);
        const after=brief(await native());
        actions.push({key:name,ms:Date.now()-start,label,before,after});
      }
    };
    const walk=async (x,y,avoid=[],stop)=>{
      const before=await native();
      const obstacles=[...avoid];
      for(const event of before.events.filter(e=>e.state>=2)){
        for(let dx=-16;dx<=16;dx+=16)
          for(let dy=-16;dy<=16;dy+=8){
            const ex=Math.round(event.x/16)*16+dx;
            const ey=Math.round(event.y/8)*8+dy;
            if(Math.abs(ex-event.x)+2*Math.abs(ey-event.y)<16)obstacles.push([ex,ey]);
          }
      }
      const path=plan(before.map,[before.x,before.y],[x,y],obstacles);
      if(!path)throw Error('No native path from '+[before.x,before.y]+' to '+[x,y]);
      for(let i=0;i<path.length;){
        const name=path[i][0];
        do { i++; } while(path[i]?.[0]===name);
        const [,,targetY]=path[i-1], targetX=path[i-1][1];
        await hold(name,'Walk to '+[targetX,targetY],s=>at(targetX,targetY)(s)||stop?.(s));
        if(stop?.(await native()))return;
      }
    };
    const at=(x,y)=>s=>s.x===x&&s.y===y;
    const event=(s,id)=>s.events.find(o=>o.id===id);
    const open=async ()=>{
      if(process.env.PAL_STORY_SAVE){
        const save=await fs.readFile(process.env.PAL_STORY_SAVE);
        await page.evaluate(bytes=>Module.FS.writeFile('/data/1.rpg',new Uint8Array(bytes)),[...save]);
        await page.locator('#start').click();
        await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:4:0'),{},{timeout:30000});
        await page.waitForTimeout(900);await key('e',130,700);
        await page.waitForFunction(()=>palFullTest.presenter.coverage.has('fbp:2:0'),{},{timeout:30000});
        await page.waitForTimeout(2400);await key('d',130,400);await key('e',130,400);await key('e',130,400);
        await page.waitForFunction(scene=>{Module._PAL_HD_ReadState();return Module.palNativeState.scene===scene&&Module.palNativeState.inMainGame;},save.readUInt16LE(8),{timeout:30000});
        await page.waitForTimeout(1800);await record('natural-save-resumed');return;
      }
      await page.locator('#start').click();
      await page.waitForTimeout(2500);
      for(let i=0;i<110;i++){
        const s=await native();
        if(s.scene===2&&s.frame>120)break;
        await key('e',130,630);
      }
      assert.equal((await native()).scene,2);
      await key('u',1800);
      await key('d',1450);
      assert.equal((await native()).scene,4);
      await record('inn-arrival');
    };
    await open();
    if(yuhang){
      try {
        await hold('l','Meet the Miao guests',at(1296,1368));
        await advance('Miao conversation',s=>s.cash===500&&s.direction===0);
        for(let i=0;i<5;i++)await key('e',130,300);
        await hold('d','Sidestep the guests',at(1280,1376));
        await hold('l','Walk behind the guests',at(1200,1336));
        await hold('d','Approach the stair landing',at(1152,1360));
        await hold('r','Take the downstairs staircase',at(1264,1464));
        await walk(1024,1584,[[1248,1456]]);
        await page.waitForFunction(()=>{Module._PAL_HD_ReadState();const a=Module.palNativeState.events.find(a=>a.id===57);return a?.trigger===355&&a.mode===6;},{},{timeout:10000});
        await hold('r','Reach the aunt by the counter',at(1088,1616));
        await advance('Auntie sends you to the door',s=>event(s,63)?.trigger===604&&event(s,57)?.state===0);
        await walk(1040,1672,[[1024,1680],[976,1704]]);
        await key('d');
        await advance('Speak to drunk Taoist',s=>event(s,63)?.trigger===631);
        await walk(992,1504,[[1024,1680],[976,1704],[1248,1456]]);
        await walk(1008,1496);
        await hold('l','Enter kitchen',s=>s.scene===2);
        await walk(672,1088);
        await advance('Auntie points to the food',s=>event(s,21)?.trigger===583);
        await walk(640,1136);
        await key('r');
        await advance('Pick up the tray',s=>s.party[0].sprite===208);
        await record('kitchen-tray');
        await walk(512,1200);
        await hold('r','Return to the inn with the tray',s=>s.scene===4);
        await walk(1264,1464,[[1248,1456]]);
        await hold('l','Take the upstairs staircase',at(1152,1360));
        await walk(1440,1408,[[1168,1368]]);
        if((await native()).scene===4)await hold('u','Enter the guests room',s=>s.scene===2);
        await advance('Serve the tray and receive osmanthus wine',s=>s.inventory.some(i=>i.id===272&&i.amount===1));
        await key('e',130,420);
        await record('tray-delivered');
        await hold('d','Return to the inn from guest room',s=>s.scene===4);
        await walk(1152,1360,[[1168,1368]]);
        await hold('r','Take downstairs staircase again',at(1264,1464));
        await walk(1040,1672,[[1024,1680],[976,1704],[1248,1456]]);
        await key('d',120,350);
        await key('KeyE',140,420);
        await advance('Give the Taoist wine and finish the conversation',s=>s.inventory.some(i=>i.id===272&&i.amount===0)&&event(s,63)?.state===0&&event(s,63)?.trigger===733,60);
        await hold('d','Walk through the original inn exit',s=>s.scene===5);
        const final=await native();
        assert.equal(final.map,1);
        assert.equal(final.saveSlot,0);
        await record('yuhang-first-arrival');
        const trayFrames=await page.evaluate(()=>Object.keys(routeMeasurement.replacements).filter(key=>key.startsWith('mgo:208:')));
        assert.equal(trayFrames.length,16,'The normal route renders all sixteen registered tray frames');
        if(firstBattle){
          const sceneIs=id=>s=>s.scene===id;
          const port=async (x,y,scene)=>{
            await walk(x,y,[],sceneIs(scene));
            await page.waitForFunction(destination=>{Module._PAL_HD_ReadState();return Module.palNativeState.scene===destination;},scene,{timeout:10000});
          };
          await port(1760,1344,6);
          await walk(1008,1416);
          await advance('Fisherman talks about the island',s=>event(s,125)?.trigger===1552);
          await hold('l','Meet Zhang Si',at(976,1400));
          await advance('Zhang Si talks about the fairy',s=>event(s,124)?.trigger===1452);
          await port(256,1680,5);
          await advance('Xianglan reports Auntie has collapsed',s=>event(s,84)?.trigger===955);
          await port(1280,880,4);
          await port(1328,1448,3);
          await walk(1408,704);
          await advance('Doctor diagnoses Auntie',s=>event(s,36)?.state===0);
          await walk(1440,720);
          await advance('Wang Xiaohu tells you about the medicine',s=>event(s,37)?.trigger===1016);
          await port(1200,776,4);
          await walk(1024,1648);
          await advance('Receive the Miao leaders hammer',s=>s.inventory.some(i=>i.id===279&&i.amount===1)&&event(s,60)?.trigger===1163,55);
          await port(992,1696,5);
          await port(1760,1344,6);
          await walk(1136,1368);
          await advance('Zhang Si agrees to sail',s=>event(s,117)?.trigger===1509&&event(s,118)?.state===2&&event(s,124)?.state===0);
          await key('e',130,400);
          await port(1184,1392,15);
          for(let i=0;i<6;i++)await key('e',130,240);
          await port(1440,448,16);
          await walk(656,1544,[],s=>s.inBattle);
          const battle=await native();
          assert.equal(battle.inBattle,true);
          assert.equal(battle.saveSlot,0);
          assert.deepEqual(battle.enemies.map(e=>e.id),[499,499]);
          await record('island-first-battle');
          await key('KeyD',140,1700);
          await key('KeyA',140,500);
          await page.waitForFunction(()=>{Module._PAL_HD_ReadState();return !Module.palNativeState.inBattle;},{},{timeout:40000});
          await record('island-first-battle-after-actions');
          const observed=await page.evaluate(()=>Object.keys(routeMeasurement.replacements));
          for(const frame of [0,3,4,7,8,9])assert(observed.includes('f:0:'+frame),'First battle should render F0 frame '+frame);
        }
      } catch(error) {
        await record('route-interrupted');
        if(!process.argv.includes('--explore'))throw error;
        console.error(error.stack);
      }
    }
    if(process.argv.includes('--explore')){
      const commands=readline.createInterface({input:process.stdin});
      let serial=0;
      for await(const line of commands){
        if(line.trim()==='q')break;
        if(line.startsWith('js ')){await fs.appendFile(dir+'/commands.log',line+'\n');try{await eval('(async()=>{'+line.slice(3)+'})()');}catch(error){console.error(error.stack);}await record('command-'+(++serial));continue;}
        if(line.trim()==='state'){await record('position-'+(++serial));continue;}
        if(line.trim().startsWith('events')){
          const state=await native();
          console.log(JSON.stringify(state.events.filter(e=>e.state>0&&e.sprite).map(e=>[e.id,e.x,e.y,e.state,e.sprite,e.trigger,e.auto,e.mode])));
          continue;
        }
        if(line.trim().startsWith('snapshot ')){await record(line.trim().split(' ')[1]);continue;}
        if(line.trim().startsWith('go ')){
          const [x,y]=line.trim().split(' ').slice(1).map(Number);
          try { await walk(x,y); }
          catch (error) { console.error(error.message); }
          await record('position-'+(++serial));
          continue;
        }
        for(const token of line.trim().split(/\s+/)){
          if(!token)continue;
          const [name,ms,repeats,settle]=token.split(':');
          for(let i=0;i<Number(repeats||1);i++)await key(name,Number(ms||140),Number(settle||300));
        }
        await record('position-'+(++serial));
      }
    }
    assert.deepEqual(errors,[]);
    assert.equal(await page.evaluate(()=>routeMeasurement.mismatch),0);
    await writeComparison();
  } finally {
    await context.close();
    await browser.close();
  }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
