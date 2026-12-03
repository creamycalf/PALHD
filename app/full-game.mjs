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
const touchControls=document.querySelector('.touch-controls');
let presenter,menuShell,dialogueShell,loaded=false,running=false,mode='hd',saveSync=Promise.resolve(),lifecycleTask=Promise.resolve();
const diagnostics={errors:[],ready:false};
const audioState={music:true,sound:true,last:null,musicVolume:.75,soundVolume:.85};
const archiveNames=['unknown','abc','ball','data','f','fbp','fire','gop','map','mgo','pat','rgm','rng','sss','mus','sounds'];
const audio=createPalAudio({onMusicOwnership:owned=>window.Module?._PAL_HD_MusicOwned?.(owned?1:0),onError:error=>console.warn('Audio fallback:',error.message)});
const focus=()=>{if(running)native.focus({preventScroll:true});};
function fail(error){diagnostics.errors.push(String(error));console.error(error);$('status').textContent='载入失败：'+(error?.message||String(error));$('runtime-status').textContent='载入失败';$('welcome').hidden=false;$('start').disabled=false;$('start').textContent='重新载入';$('start').onclick=()=>location.reload();}
function syncSaves(){if(!loaded)return Promise.resolve();saveSync=saveSync.catch(()=>{}).then(()=>new Promise((resolve,reject)=>Module.FS.syncfs(false,e=>e?reject(e):resolve())));return saveSync;}
function setMode(value){mode=value;document.body.classList.toggle('original',mode==='original');$('compare').textContent=mode==='hd'?'原版画面':'高清画面';$('visual-mode').value=mode;menuShell?.refresh();dialogueShell?.refresh();focus();}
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

const keyCodes={ArrowUp:38,ArrowLeft:37,ArrowDown:40,ArrowRight:39,PageUp:33,PageDown:34,Escape:27,Enter:13};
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
  dialogueShell=createDialogueShell({sendKey,assets,getMode:()=>mode});presenter.dialogue=dialogueShell;
  await audio.init();
  window.Module={canvas:native,locateFile:name=>'/engine/dist/bridge/'+name,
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
        else{FS.mkdir('/data');FS.mount(Module.IDBFS,{},'/data');}
        await new Promise((resolve,reject)=>FS.syncfs(true,e=>e?reject(e):resolve()));
        const response=await fetch('/resources/pal98-runtime.zip');if(!response.ok)throw Error('游戏资源读取失败');
        const zip=await JSZip.loadAsync(await response.arrayBuffer());
        for(const entry of Object.values(zip.files)){if(entry.dir)continue;const name=entry.name.toLowerCase();if(name.split('/').some(p=>p==='..'))throw Error('无效资源路径');const target='/data/'+name;FS.mkdirTree(target.slice(0,target.lastIndexOf('/')));FS.writeFile(target,await entry.async('uint8array'));}
        if(isPreSuzhouTrial)await prepareTrial(FS);
        loaded=true;await syncSaves();diagnostics.ready=true;$('status').textContent=isPreSuzhouTrial?'余杭 · 十里坡 · 仙灵岛：苏州前剧情试玩':'江湖已备，静候故人。';$('start').disabled=false;$('compare').disabled=false;$('save-export').disabled=false;$('runtime-status').textContent='已就绪';
      }catch(error){fail(error);}
    }
  };
  const script=document.createElement('script');script.src='/engine/dist/bridge/sdlpal.js';script.onerror=()=>fail(Error('引擎文件读取失败'));document.body.append(script);
  $('start').onclick=async()=>{if(running||!loaded)return;void landscape.request();await audio.unlock();running=true;$('welcome').hidden=true;focus();$('runtime-status').textContent='存档保存在本机';
    Module.cwrap('EMSCRIPTEN_main','number',['number','number'],{async:true})(0,0).catch(fail);
    setInterval(()=>{void syncSaves().catch(error=>console.warn('Save sync:',error));},5000);
  };
}catch(error){fail(error);}

if(new URLSearchParams(location.search).has('test'))window.palFullTest={
  state:()=>({ready:diagnostics.ready,running,mode,errors:[...diagnostics.errors],stats:presenter?{...presenter.stats}:null,scene:presenter?.latest?.scene,viewport:presenter?.latest?.viewport,frame:presenter?.latest?.frame,inBattle:presenter?.latest?.inBattle,nativeHash:window.Module?._PAL_HD_ScreenHash?.()}),
  get presenter(){return presenter;},get audio(){return audio;},setMode
};

