// Emscripten --pre-js: observation buffers only, never changes native game memory.
(function(){
  const archiveNames=['unknown','abc','ball','data','f','fbp','fire','gop','map','mgo','pat','rgm','rng','sss','mus','sounds'];
  const state={events:[],surfaces:new Map(),snapshots:[],resources:new Map(),newResources:[],frame:0,overflow:false,palette:null,glyphs:[]};
  const copy=(p,n)=>HEAPU8.slice(p,p+n);
  function palette(p,n){if(!p||!n)return state.palette;const a=new Uint8Array(1024);a.set(copy(p,Math.min(n,256)*4));for(let i=0;i<256;i++)a[i*4+3]=255;return a;}
  function emit(e){if(state.events.length<65536)state.events.push(e);else state.overflow=true;}
  function nativeSnapshot(s,p,pitch,depth){return {...s,pitch,depth,pixels:copy(p,pitch*s.height),palette:s.palette};}
  function getResource(ptr,archive,chunk,frame,fbp=false){
    const key=archive?`${archiveNames[archive]}:${chunk}:${frame}`:`native:${ptr}:${fbp?'fbp':'rle'}`;
    const cached=state.resources.get(key);
    let p=ptr,w=320,h=200,pixels,alpha;
    if(fbp){if(archive&&cached)return cached;pixels=copy(p,64000);alpha=new Uint8Array(64000).fill(255);}
    else {
      if(HEAPU8[p]===2&&!HEAPU8[p+1]&&!HEAPU8[p+2]&&!HEAPU8[p+3])p+=4;
      w=HEAPU8[p]|HEAPU8[p+1]<<8;h=HEAPU8[p+2]|HEAPU8[p+3]<<8;p+=4;
      if(archive&&cached&&cached.width===w&&cached.height===h)return cached;
      if(!w||!h||w*h>4194304){state.overflow=true;return null;}
      pixels=new Uint8Array(w*h);alpha=new Uint8Array(w*h);let at=0,guard=0;
      while(at<w*h&&p<HEAPU8.length&&guard++<w*h*2){const run=HEAPU8[p++];if((run&128)&&run<=128+w){at+=run-128;}else{const n=Math.min(run,w*h-at);pixels.set(copy(p,n),at);alpha.fill(255,at,at+n);p+=run;at+=run;}}
      if(at!==w*h){state.overflow=true;return null;}
    }
    const resource={key,archive:archiveNames[archive]||'unknown',chunk,frame,width:w,height:h,pixels,alpha};
    state.resources.set(key,resource);state.newResources.push(resource);return resource;
  }
  Module.palBridge={
    rng(chunk,frame,surface,p,pitch,bpp){
      const s=state.surfaces.get(surface);if(!s||bpp!==1)return;
      emit({op:'rng',archive:'rng',chunk,frame,surface,width:s.width,height:s.height,snapshot:nativeSnapshot(s,p,pitch,8)});
    },
    battleFade(stage,backup,target,step){emit({op:'battle-fade',surface:backup,target,stage,step});},
    battleBackground(source,surface,colorShift,wave,p,sourcePitch,dst,pitch,bpp){
      const from=state.surfaces.get(source),to=state.surfaces.get(surface);if(!from||!to)return;
      emit({op:'battle-background',source,surface,colorShift,wave,sourceSnapshot:nativeSnapshot(from,p,sourcePitch,bpp*8),snapshot:nativeSnapshot(to,dst,pitch,bpp*8)});
    },
    sceneWave(surface,wave,p,pitch,bpp){
      const screen=state.surfaces.get(surface);if(!screen)return;
      emit({op:'scene-wave',surface,wave,snapshot:nativeSnapshot(screen,p,pitch,bpp*8)});
    },
    mapBoundary(end,map,surface,layer,x,y,width,height){emit({op:end?'map-end':'map-start',map,surface,layer,viewport:{x,y},width,height});},
    forgetNative(begin,end){for(const key of state.resources.keys())if(key.startsWith('native:')){const ptr=Number(key.split(':')[1]);if(ptr>=begin&&ptr<end)state.resources.delete(key);}},
    get overflow(){return state.overflow;},set overflow(v){state.overflow=v;},
    surface(id,width,height,pitch,depth,pixelsPtr,palettePtr,colorCount,initial,cx,cy,cw,ch){
      const s={id,width,height,pitch,depth,palette:palette(palettePtr,colorCount),clip:[cx,cy,cw,ch]};
      state.surfaces.set(id,s);state.snapshots.push({...s,initial:!!initial,pixels:copy(pixelsPtr,pitch*height)});
    },
    rle(ptr,archive,chunk,frame,surface,x,y,shadow,colorShift,mono,cx,cy,cw,ch){
      const bitmap=getResource(ptr,archive,chunk,frame);if(!bitmap)return;
      emit({op:'rle',archive:bitmap.archive,chunk,frame,surface,x,y,width:bitmap.width,height:bitmap.height,bitmapKey:bitmap.key,pixels:bitmap.pixels,alpha:bitmap.alpha,palette:state.palette||state.surfaces.get(surface)?.palette,shadow:!!shadow,colorShift,color:mono,mono:mono>=0,clip:[cx,cy,cw,ch],dialoguePortrait:!!Module.palDialogueState?.active&&bitmap.archive==='rgm',dialogueAdornment:!!Module.palDialogueState?.active&&!!Module.palDialogueIcon});
    },
    fbp(ptr,archive,chunk,surface){const bitmap=getResource(ptr,archive,chunk,0,true);if(bitmap)emit({op:'fbp',archive:bitmap.archive,chunk,frame:0,surface,x:0,y:0,width:320,height:200,bitmapKey:bitmap.key,pixels:bitmap.pixels,alpha:bitmap.alpha,palette:state.palette||state.surfaces.get(surface)?.palette});},
    glyphBefore(surface,charCode,x,y,width,height,color,font8,p,pitch,bpp){
      const s=state.surfaces.get(surface),px=Math.max(0,x-8),py=Math.max(0,y-8),pw=Math.max(0,Math.min(s.width-px,width+16)),ph=Math.max(0,Math.min(s.height-py,height+16));
      const before=new Uint8Array(pw*ph*bpp);for(let j=0;j<ph;j++)before.set(copy(p+(py+j)*pitch+px*bpp,pw*bpp),j*pw*bpp);
      state.glyphs.push({op:'glyph',surface,charCode,x,y,width,height,color,font8:!!font8,palette:state.palette||s.palette,clip:s.clip,px,py,pw,ph,bpp,before,dialogue:!!Module.palDialogueState?.active});
    },
    glyphAfter(p,pitch,bpp,probe){const e=state.glyphs.pop();if(!e)return;
      if(probe&&bpp===1){
        const s=state.surfaces.get(e.surface);let left=s.width,top=s.height,right=-1,bottom=-1;
        for(let y=0;y<s.height;y++)for(let x=0;x<s.width;x++)if(HEAPU8[probe+y*pitch+x]===e.color){left=Math.min(left,x);top=Math.min(top,y);right=Math.max(right,x);bottom=Math.max(bottom,y);}
        const width=Math.max(1,right-left+1),height=Math.max(1,bottom-top+1),pixels=new Uint8Array(width*height).fill(e.color),alpha=new Uint8Array(width*height);
        if(right>=left)for(let y=0;y<height;y++)for(let x=0;x<width;x++)if(HEAPU8[probe+(top+y)*pitch+left+x]===e.color)alpha[y*width+x]=255;
        e.patch={x:right>=left?left:e.x,y:bottom>=top?top:e.y,width,height,pixels,alpha,depth:8};e.exactMask=true;
        delete e.before;delete e.px;delete e.py;delete e.pw;delete e.ph;delete e.bpp;emit(e);return;
      }const pixels=new Uint8Array(e.pw*e.ph*bpp),alpha=new Uint8Array(e.pw*e.ph);for(let j=0;j<e.ph;j++)pixels.set(copy(p+(e.py+j)*pitch+e.px*bpp,e.pw*bpp),j*e.pw*bpp);for(let i=0;i<alpha.length;i++)for(let k=0;k<bpp;k++)if(pixels[i*bpp+k]!==e.before[i*bpp+k]){alpha[i]=255;break;}e.patch={x:e.px,y:e.py,width:e.pw,height:e.ph,pixels,alpha,depth:bpp*8};delete e.before;delete e.px;delete e.py;delete e.pw;delete e.ph;delete e.bpp;emit(e);},
    beforeBlit(surface,p,pitch,bpp,width,height){const s=state.surfaces.get(surface);if(s)emit({op:'sync',surface,reason:'before-blit',snapshot:nativeSnapshot(s,p,pitch,bpp*8)});},
    blit(source,surface,sx,sy,width,height,x,y,cx,cy,cw,ch){emit({op:'blit',source,surface,sourceRect:[sx,sy,width,height],x,y,width,height,clip:[cx,cy,cw,ch]});},
    fill(surface,x,y,width,height,color,cx,cy,cw,ch){emit({op:'fill',surface,x,y,width,height,color,clip:[cx,cy,cw,ch],palette:state.palette||state.surfaces.get(surface)?.palette});},
    freeSurface(surface){emit({op:'free',surface});state.surfaces.delete(surface);},
    setPalette(p){state.palette=palette(p,256);for(const s of state.surfaces.values())if(s.depth===8)s.palette=state.palette;emit({op:'palette',palette:state.palette});},
    present(screen,scene,vx,vy,direction,layer,inBattle,tick){
      const packet={version:1,frame:++state.frame,tick,scene,viewport:{x:vx,y:vy},direction,layer,inBattle:!!inBattle,screen,events:state.events,surfaces:state.snapshots,resources:state.newResources,palette:state.palette,overflow:state.overflow};
      // Inspection remains available even when the optional consumer is disabled.
      Module.palHDLatest=packet;
      if(Module.palHDFrame){try{Module.palHDFrame(packet);}catch(error){console.error('PAL HD observer error',error);}}
      state.events=[];state.snapshots=[];state.newResources=[];state.overflow=false;
    }
  };
})();
