import {HDAssets} from './hd-assets.mjs';
import {HDGlyphs} from './engine/font.mjs';
import {HDMaps} from './engine/maps.mjs';
import {HDUI} from './engine/ui.mjs';
import {PALHDPresenter} from './engine/presenter.mjs';
import {createPalAudio} from './audio/pal-audio.mjs';
import {attachTouchInput} from './touch-input.mjs';
import {createMenuShell} from './menu-shell.mjs';
import {createDialogueShell} from './dialogue-shell.mjs';
import {attachLandscapePolicy} from './landscape-policy.mjs';
import {isPreSuzhouTrial,prepareTrial} from './pre-suzhou-trial.mjs';

const $=id=>document.getElementById(id),native=$('canvas'),output=$('hd-screen');
// 2026-12-16 水墨菜单回退开关要在进游戏前就生效（首页「进入江湖」也换了水墨样式）
if(new URLSearchParams(location.search).get('menu')==='old'||localStorage.getItem('pal-menu-style')==='old')document.documentElement.classList.add('menu-old');
const touchControls=document.querySelector('.touch-controls');
let presenter,menuShell,dialogueShell,loaded=false,running=false,mode='hd',saveSync=Promise.resolve(),lifecycleTask=Promise.resolve();
const diagnostics={errors:[],ready:false};
const audioState={music:true,sound:true,last:null,musicVolume:.75,soundVolume:.85};
// ?qa=1：演示/测试用，换 QA 构建（多出布置法术、开战的测试接口），存档只放内存，不碰玩家真存档
// ?atb=1：身法槽战斗候选引擎（2026-12-08 战斗改造第一期，用户试玩用；不加参数时和原来完全一样）
const qaMode=new URLSearchParams(location.search).has('qa'),atbMode=new URLSearchParams(location.search).has('atb');
const engineDir=atbMode?(qaMode?'/engine/dist/atb-candidate-qa/':'/engine/dist/atb-candidate/'):(qaMode?'/engine/dist/qa/':'/engine/dist/bridge/');
const archiveNames=['unknown','abc','ball','data','f','fbp','fire','gop','map','mgo','pat','rgm','rng','sss','mus','sounds'];
const audio=createPalAudio({onMusicOwnership:owned=>window.Module?._PAL_HD_MusicOwned?.(owned?1:0),onError:error=>console.warn('Audio fallback:',error.message)});
const focus=()=>{if(running)native.focus({preventScroll:true});};
function fail(error){diagnostics.errors.push(String(error));console.error(error);$('status').textContent='载入失败：'+(error?.message||String(error));$('runtime-status').textContent='载入失败';$('welcome').hidden=false;$('start').disabled=false;$('start').textContent='重新载入';$('start').onclick=()=>location.reload();}
function syncSaves(){if(!loaded)return Promise.resolve();saveSync=saveSync.catch(()=>{}).then(()=>new Promise((resolve,reject)=>Module.FS.syncfs(false,e=>e?reject(e):resolve())));return saveSync;}
function setMode(value){mode=value;if(window.Module)window.Module.palHideBoxMeter=value==='hd';document.body.classList.toggle('original',mode==='original');$('compare').textContent=mode==='hd'?'原版画面':'高清画面';$('visual-mode').value=mode;menuShell?.refresh();dialogueShell?.refresh();focus();}
function settings(open){
  $('settings').hidden=!open;
  $('settings-toggle').setAttribute('aria-expanded',String(open));
  touchControls.inert=open;
  if(open)touchInput.releaseAll();else focus();
}
$('compare').onclick=()=>setMode(mode==='hd'?'original':'hd');
$('visual-mode').onchange=e=>setMode(e.target.value);
$('settings-toggle').onclick=()=>settings($('settings').hidden);
$('settings-close').onclick=()=>settings(false);
$('display-size').onchange=e=>document.body.classList.toggle('large',e.target.value==='large');
$('fullscreen').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen();focus();}catch(error){console.warn(error);}};
output.onpointerdown=focus;

$('save-export').onclick=async()=>{
  try{await syncSaves();const zip=new JSZip();let count=0;for(const name of Module.FS.readdir('/data'))if(/^[1-5]\.rpg$/i.test(name)){zip.file(name,Module.FS.readFile('/data/'+name));count++;}
    if(!count){$('save-status').textContent='还没有存档，请先在游戏菜单中保存。';return;}
    if(window.PALAndroid){window.PALAndroid.save(await zip.generateAsync({type:'base64'}));$('save-status').textContent='请选择存档备份位置。';return;} const blob=await zip.generateAsync({type:'blob'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='pal98-saves-'+new Date().toISOString().slice(0,10)+'.zip';a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);$('save-status').textContent='已备份 '+count+' 个存档。';
  }catch(error){$('save-status').textContent='备份失败：'+error.message;}
};
$('save-import').onchange=async e=>{
  try{if(!loaded)throw Error('游戏尚未载入');const files=[...e.target.files],saves=new Map();
    const add=(name,bytes)=>{if(!/^[1-5]\.rpg$/i.test(name)||bytes.length<512||bytes.length>2097152)throw Error('请选择原版 1.rpg 至 5.rpg 或本游戏导出的 ZIP 备份');const slot=name.toLowerCase();if(saves.has(slot))throw Error('同一存档栏重复，请只选择一份备份');saves.set(slot,bytes);};
    for(const f of files){
      if(/\.zip$/i.test(f.name)){
        if(f.size>16777216)throw Error('备份文件过大');const zip=await JSZip.loadAsync(await f.arrayBuffer());const entries=Object.values(zip.files).filter(v=>!v.dir);
        if(!entries.length||entries.length>5||entries.some(v=>!/^[1-5]\.rpg$/i.test(v.name)||v._data?.uncompressedSize>2097152))throw Error('备份应包含 1.rpg 至 5.rpg 存档');
        for(const entry of entries)add(entry.name,await entry.async('uint8array'));
      }else{if(f.size>2097152)throw Error('存档文件过大');add(f.name,new Uint8Array(await f.arrayBuffer()));}
    }
    for(const [name,bytes] of saves)Module.FS.writeFile('/data/'+name,bytes);
    await syncSaves();$('save-status').textContent='已导入，请在游戏菜单读取存档。';
  }catch(error){$('save-status').textContent='导入失败：'+error.message;}finally{e.target.value='';}
};

const keyCodes={ArrowUp:38,ArrowLeft:37,ArrowDown:40,ArrowRight:39,PageUp:33,PageDown:34,Escape:27,Enter:13,w:87,e:69};   // w 投掷、e 使用（2026-12-06 演示页用）
function sendKey(key,down){if(down)focus();const code=keyCodes[key];native.dispatchEvent(new KeyboardEvent(down?'keydown':'keyup',{key,code:key,keyCode:code,which:code,bubbles:true,cancelable:true}));}
const touchInput=attachTouchInput(touchControls.querySelectorAll('[data-key]'),sendKey);
const landscape=attachLandscapePolicy({releaseInput:()=>touchInput.releaseAll()});
window.palHostBack=()=>{
  if(!$('settings').hidden)settings(false);
  else if(running)touchInput.pulse('Escape');
};
window.palHostLifecycle=active=>{
  if(!active)touchInput.releaseAll();
  lifecycleTask=lifecycleTask.catch(()=>{}).then(async()=>{
    const nativeAudio=window.Module?.SDL2?.audioContext;
    if(!active)await Promise.all([syncSaves(),audio.pause(),nativeAudio?.state==='running'?nativeAudio.suspend():null]);
    else if(running)await Promise.all([audio.resume(),nativeAudio?.state==='suspended'?nativeAudio.resume():null]);
  });
  return lifecycleTask;
};
addEventListener('blur',touchInput.releaseAll);
addEventListener('pagehide',touchInput.releaseAll);
matchMedia('(orientation: landscape)').addEventListener?.('change',touchInput.releaseAll);
document.addEventListener('visibilitychange',()=>{void window.palHostLifecycle(!document.hidden).catch(error=>console.warn('Lifecycle:',error));});

try {
  const [assets,glyphs,maps,palettes,nightPalette]=await Promise.all([new HDAssets().load(),new HDGlyphs().load(),new HDMaps().load(),fetch('/resources/pal98-hd/palettes.json').then(r=>r.json()),fetch('/resources/pal98-hd/night-palette.json').then(r=>r.json())]);
  const ui=await new HDUI(assets).load();
  menuShell=createMenuShell({sendKey,assets,getMode:()=>mode});
  presenter=new PALHDPresenter(output,{assets,glyphs,maps,ui,palette:palettes[0],palettes,nightPalette,scale:4});
  if(atbMode)presenter.atb=new (await import('./engine/atb-bar.mjs')).ATBBar(presenter);
  if(window.Module)window.Module.palHideBoxMeter=mode==='hd';   // 2026-12-16 身法槽版：高清画面不画状态框里的小身法槽（引擎载入后在 PAL_HD_HideBoxMeter 里读）
  {const {EnemyHP}=await import('./engine/enemy-hp.mjs');presenter.enemyHp=new EnemyHP(presenter);const t=$('enemy-hp-toggle');if(t){t.checked=presenter.enemyHp.on;t.onchange=e=>presenter.enemyHp.setEnabled(e.target.checked);}}   // 有的入口页（如根目录 index）没有这个勾选框   // 2026-12-16 敌人血量显示
  dialogueShell=createDialogueShell({sendKey,assets,getMode:()=>mode});presenter.dialogue=dialogueShell;
  await audio.init();
  window.Module={palHideBoxMeter:mode==='hd',canvas:native,locateFile:name=>engineDir+name,
    print:message=>console.debug(message),printErr:message=>console.warn(message),
    palHDFrame:packet=>{presenter.present(packet);menuShell?.captureScene(packet);},
    palHDNeedsChunk:(archive,chunk)=>assets.needsChunk(archiveNames[archive],chunk)||(archiveNames[archive]==='map'&&maps.needsMap(chunk)),
    palHDPrepareChunk:(archive,chunk)=>Promise.all([assets.preloadChunk(archiveNames[archive],chunk),archiveNames[archive]==='map'?maps.prepareMap(chunk):null]),
    palHDAudio:{
      music(id,loop,fade){audioState.last={id,loop,fade};if(audioState.music)void audio.playMusic(id,loop,fade);},
      sound:id=>audioState.sound&&audio.playSound(id),
      musicEnabled(on){audioState.music=on;if(!on)audio.stopMusic();else if(audioState.last){const {id,loop,fade}=audioState.last;void audio.playMusic(id,loop,fade);}},
      soundEnabled(on){audioState.sound=on;},volume(music,sound){audioState.musicVolume=music;audioState.soundVolume=sound;audio.setVolume(music,sound);}
    },
    onRuntimeInitialized:async()=>{
      try{const FS=Module.FS;
        if(isPreSuzhouTrial){FS.mkdir('/trial-pre-suzhou');FS.mount(Module.IDBFS,{},'/trial-pre-suzhou');FS.symlink('/trial-pre-suzhou','/data');}
        else if(qaMode)FS.mkdir('/data');
        else{FS.mkdir('/data');FS.mount(Module.IDBFS,{},'/data');}
        await new Promise((resolve,reject)=>FS.syncfs(true,e=>e?reject(e):resolve()));
        const response=await fetch('/resources/pal98-runtime.zip');if(!response.ok)throw Error('游戏资源读取失败');
        const zip=await JSZip.loadAsync(await response.arrayBuffer());
        for(const entry of Object.values(zip.files)){if(entry.dir)continue;const name=entry.name.toLowerCase();if(name.split('/').some(p=>p==='..'))throw Error('无效资源路径');const target='/data/'+name;FS.mkdirTree(target.slice(0,target.lastIndexOf('/')));FS.writeFile(target,await entry.async('uint8array'));}
        if(isPreSuzhouTrial)await prepareTrial(FS);
        // ?qa=1&preview=<名字>：剧情预览。QA 模式存档只在内存，把 engine/dist/qa/preview-<名字>.rpg 放进全部五个栏位，不碰玩家真存档。
        const previewName=new URLSearchParams(location.search).get('preview');
        if(qaMode&&previewName&&/^[a-z0-9-]+$/.test(previewName)){const r=await fetch(engineDir+'preview-'+previewName+'.rpg',{cache:'no-store'});if(r.ok){const bytes=new Uint8Array(await r.arrayBuffer());for(let i=1;i<=5;i++)FS.writeFile('/data/'+i+'.rpg',bytes);}}
        loaded=true;await syncSaves();diagnostics.ready=true;$('status').textContent=isPreSuzhouTrial?'余杭 · 十里坡 · 仙灵岛：苏州前剧情试玩':'江湖已备，静候故人。';$('start').disabled=false;$('compare').disabled=false;$('save-export').disabled=false;$('runtime-status').textContent='已就绪';
      }catch(error){fail(error);}
    }
  };
  const script=document.createElement('script');script.src=engineDir+'sdlpal.js';script.onerror=()=>fail(Error('引擎文件读取失败'));document.body.append(script);
  $('start').onclick=async()=>{if(running||!loaded)return;void landscape.request();await audio.unlock();running=true;$('welcome').hidden=true;focus();$('runtime-status').textContent='存档保存在本机';
    Module.cwrap('EMSCRIPTEN_main','number',['number','number'],{async:true})(0,0).catch(fail);
    setInterval(()=>{void syncSaves().catch(error=>console.warn('Save sync:',error));},5000);
    if(atbMode&&new URLSearchParams(location.search).has('four'))startFourPartyTrial();
  };
}catch(error){fail(error);}

/** 四人战斗试玩（2026-12-08，用户要求“做好四人战斗，我直接试玩”）：?atb=1&four=1。
 * 读档进入野外、不在战斗时调用一次引擎导出，把队伍补到李逍遥、赵灵儿、林月如 + 第四人（默认巫后，four=4 为阿奴）；之后每次读档再补一次。 */
function startFourPartyTrial(){
  let joined=false;
  // four=1 或不写数值：第四人用巫后（阿奴战斗图待重画，2026-12-08 用户要求先换人）；four=4 用阿奴
  const fourth=Number(new URLSearchParams(location.search).get('four'))===4?4:3;
  const tip=document.createElement('div');
  tip.style.cssText='position:fixed;left:50%;transform:translateX(-50%);top:22px;z-index:50;padding:6px 12px;border-radius:8px;background:rgba(10,12,18,.78);color:#f2d27a;font:bold 15px "Microsoft YaHei",sans-serif;pointer-events:none;transition:opacity .6s';
  document.body.append(tip);
  setInterval(()=>{
    const M=window.Module;if(!M?._PAL_HD_ATB_JoinFour)return;
    try{M._PAL_HD_ReadState();}catch{return;}
    const s=M.palNativeState;if(!s?.inMainGame||s.inBattle){if(!s?.inMainGame)joined=false;return;}
    if(joined||s.enteringScene)return;   //每次读档只补一次；剧情里换人、离队之后不再强行补回
    const n=M._PAL_HD_ATB_JoinFour(fourth);joined=true;
    tip.textContent=`试玩：四人队伍（${n} 人）· 请存到单独的存档位`;tip.style.opacity='1';
    setTimeout(()=>{tip.style.opacity='0.35';},6000);
  },700);
}

if(new URLSearchParams(location.search).has('test'))window.palFullTest={
  state:()=>({ready:diagnostics.ready,running,mode,errors:[...diagnostics.errors],stats:presenter?{...presenter.stats}:null,scene:presenter?.latest?.scene,viewport:presenter?.latest?.viewport,frame:presenter?.latest?.frame,inBattle:presenter?.latest?.inBattle,nativeHash:window.Module?._PAL_HD_ScreenHash?.()}),
  get presenter(){return presenter;},get audio(){return audio;},setMode,sendKey
};

