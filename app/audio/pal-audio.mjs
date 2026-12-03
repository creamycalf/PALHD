/** Optional same-ID audio replacement. No original engine state is changed here.
 * The host must suppress native audio ONLY when this player reports ownership.
 * Music: await playMusic(id,loop,fadeSeconds) -> boolean.
 * SFX: playSound(id) -> boolean synchronously; cache misses prefetch and return
 * false, keeping the original sound on this occurrence (never delayed doubling).
 */
export function createPalAudio({baseUrl='/resources/pal98-hd/audio/',volume=.75,sfxVolume=.85,onMusicOwnership=()=>{},onError=()=>{},cacheLimits={}}={}){
 let context=null,music=null,request=0,disposed=false,ready=false,musicVolume=volume,effectVolume=sfxVolume;
 const musicIndex=new Map(),soundIndex=new Map(),cache=new Map(),cacheKinds=new Map(),pending=new Map(),voices=new Set(),loopCache=new Map();
 const limits={musicBytes:96*1024*1024,musicEntries:3,soundBytes:16*1024*1024,soundEntries:96,loopBytes:64*1024*1024,loopEntries:2,...cacheLimits};
 const bytes=b=>b.length*b.numberOfChannels*4;
 function touch(map,key){const b=map.get(key);if(b){map.delete(key);map.set(key,b);}return b;}
 function trim(kind){let count=0,total=0;for(const [key,b] of cache)if(cacheKinds.get(key)===kind){count++;total+=bytes(b);}for(const [key,b] of cache){if(count<=limits[kind+'Entries']&&total<=limits[kind+'Bytes'])break;if(cacheKinds.get(key)!==kind)continue;cache.delete(key);cacheKinds.delete(key);count--;total-=bytes(b);}}
 function trimLoops(){let total=[...loopCache.values()].reduce((s,b)=>s+bytes(b),0);for(const [key,b] of loopCache){if(loopCache.size<=limits.loopEntries&&total<=limits.loopBytes)break;loopCache.delete(key);total-=bytes(b);}}
 function cacheState(){const out={musicEntries:0,musicBytes:0,soundEntries:0,soundBytes:0,loopEntries:loopCache.size,loopBytes:[...loopCache.values()].reduce((s,b)=>s+bytes(b),0)};for(const [key,b] of cache){const kind=cacheKinds.get(key);out[kind+'Entries']++;out[kind+'Bytes']+=bytes(b);}return out;}
 const url=p=>new URL(p,new URL(baseUrl,location.href)).href;
 function report(error){onError(error);}
 async function init(){
  try{const [m,s]=await Promise.all(['music-manifest.json','sfx-manifest.json'].map(async p=>{const r=await fetch(url(p));if(!r.ok)throw Error(`${p}: ${r.status}`);return r.json();}));for(const t of m.tracks)musicIndex.set(t.id,t);for(const t of s.sounds)soundIndex.set(t.id,t);ready=true;return true;}catch(e){report(e);return false;}
 }
 function getContext(){if(disposed)throw Error('Audio player disposed');return context??=new AudioContext({sampleRate:48000});}
 async function unlock(){try{const c=getContext();await c.resume();return c.state==='running';}catch(e){report(e);return false;}}
 async function buffer(file,kind='sound'){
  if(cache.has(file))return touch(cache,file);if(pending.has(file))return pending.get(file);
  const promise=(async()=>{const r=await fetch(url(file));if(!r.ok)throw Error(`${file}: ${r.status}`);const b=await getContext().decodeAudioData(await r.arrayBuffer());if(disposed)throw Error('Disposed during decode');cache.set(file,b);cacheKinds.set(file,kind);trim(kind);return b;})();pending.set(file,promise);
  try{return await promise;}finally{pending.delete(file);}
 }
 function loopBuffer(entry,original){
  if(loopCache.has(entry.file))return touch(loopCache,entry.file);
  const frames=Math.min(original.length,Math.round(entry.loopEnd*original.sampleRate)),out=context.createBuffer(original.numberOfChannels,frames,original.sampleRate),ramp=Math.min(Math.round(original.sampleRate*.004),Math.floor(frames/4));
  for(let c=0;c<out.numberOfChannels;c++){const a=out.getChannelData(c);a.set(original.getChannelData(c).subarray(0,frames));for(let i=0;i<ramp;i++){const g=i/Math.max(1,ramp-1);a[i]*=g;a[frames-1-i]*=g;}}
  // Same loop period and note timing; only 4ms endpoints are ramped to zero.
  loopCache.set(entry.file,out);trimLoops();return out;
 }
 function stopSource(m,fade=0){if(!m)return;const t=context.currentTime;m.gain.gain.cancelScheduledValues(t);m.gain.gain.setValueAtTime(m.gain.gain.value,t);if(fade>0)m.gain.gain.linearRampToValueAtTime(0,t+fade);else m.gain.gain.setValueAtTime(0,t);try{m.source.stop(t+Math.max(0,fade));}catch{}}
 function fallback(id){onMusicOwnership(false,{id});}
 async function playMusic(id,loop=true,fade=0){
  id=Number(id);const ticket=++request;
  if(music&&music.id===id&&music.source.loop===!!loop&&context?.state==='running'&&(music.source.loop||context.currentTime<music.scoreEnd)){onMusicOwnership(true,{id,loop:!!loop});return true;}
  const old=music;music=null;if(old)stopSource(old,0);fallback(id);
  if(id<=0||!ready||disposed||context?.state!=='running')return false;
  const entry=musicIndex.get(id);if(!entry)return false;
  try{
   const original=await buffer(entry.file,'music');if(ticket!==request||disposed||context.state!=='running')return false;const decoded=loop?loopBuffer(entry,original):original;
   const source=context.createBufferSource(),gain=context.createGain();source.buffer=decoded;source.loop=!!loop;source.loopStart=entry.loopStart||0;source.loopEnd=Math.min(entry.loopEnd||decoded.duration,decoded.duration);source.connect(gain).connect(context.destination);
   const t=context.currentTime;gain.gain.value=fade>0?0:musicVolume;gain.gain.setValueAtTime(fade>0?0:musicVolume,t);if(fade>0)gain.gain.linearRampToValueAtTime(musicVolume,t+fade);
   const current={id,source,gain,scoreEnd:t+(entry.durationSeconds||decoded.duration)};source.onended=()=>{source.disconnect();gain.disconnect();if(music===current)music=null;};source.start();music=current;onMusicOwnership(true,{id,loop:!!loop});return true;
  }catch(e){if(ticket===request)fallback(id);report(e);return false;}
 }
 async function prepareMusic(id){const entry=musicIndex.get(Number(id));if(!entry)return false;try{await buffer(entry.file,'music');return true;}catch(e){report(e);return false;}}
 async function prepareSound(id){const entry=soundIndex.get(Math.abs(Number(id)));if(!entry)return false;try{await buffer(entry.file);return true;}catch(e){report(e);return false;}}
 function playSound(id){
  id=Math.abs(Number(id));if(!ready||disposed||context?.state!=='running')return false;const entry=soundIndex.get(id);if(!entry)return false;
  if(!cache.has(entry.file)){void prepareSound(id);return false;}
  if(voices.size>=32)return false;
  try{const source=context.createBufferSource(),gain=context.createGain();source.buffer=touch(cache,entry.file);gain.gain.value=effectVolume;source.connect(gain).connect(context.destination);const voice={source,gain};voices.add(voice);source.onended=()=>{voices.delete(voice);source.disconnect();gain.disconnect();};source.start();return true;}catch(e){report(e);return false;}
 }
 function stopMusic(fade=0){++request;if(music){stopSource(music,fade);music=null;}fallback(0);}
 function setVolume(value,effects=effectVolume){musicVolume=Math.max(0,Math.min(1,value));effectVolume=Math.max(0,Math.min(1,effects));if(music&&context)music.gain.gain.setTargetAtTime(musicVolume,context.currentTime,.03);}
 async function pause(){if(context&&context.state==='running')await context.suspend();}
 async function resume(){return unlock();}
 async function dispose(){disposed=true;stopMusic();for(const v of voices){try{v.source.stop();}catch{}}voices.clear();cache.clear();cacheKinds.clear();loopCache.clear();if(context)await context.close();}
 return {init,unlock,playMusic,playSound,prepareSound,prepareMusic,stopMusic,setVolume,pause,resume,dispose,get ready(){return ready;},get currentTrack(){return music?.id??null;},get state(){return context?.state??'uninitialized';},get cacheState(){return cacheState();},get musicState(){return music?{id:music.id,loop:music.source.loop,loopStart:music.source.loopStart,loopEnd:music.source.loopEnd,duration:music.source.buffer.duration,volume:music.gain.gain.value}:null;},hasMusic:id=>musicIndex.has(Number(id)),hasSound:id=>soundIndex.has(Math.abs(Number(id)))};
}
