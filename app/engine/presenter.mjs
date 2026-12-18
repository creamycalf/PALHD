import {paintIndexed,surfacePixels,rgbaPixels,differingSpans} from './graphics.mjs';
import {battleWaveOffsets} from './battle-background.mjs';
import {nightPaletteGains} from './night-palette.mjs';
import {BattleFX} from './battle-fx.mjs';

const canvas=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c;};
const clipObject=r=>r?{x:r[0],y:r[1],width:r[2],height:r[3]}:null;
const color=(palette,index)=>`rgb(${palette[index*4]} ${palette[index*4+1]} ${palette[index*4+2]})`;

/** Ordered, resource-aware display replay. Original engine owns every input,
 * script, collision, rule, animation frame, draw order and audio cue. */
export class PALHDPresenter {
  constructor(output,{assets,glyphs,maps,ui,palette,palettes,nightPalette,scale=4}={}) {
    this.output=output;this.context=output.getContext('2d');this.assets=assets;this.glyphs=glyphs;
    this.ui=ui;this.maps=maps;this.scale=scale;this.palette=Uint8Array.from(palette);this.reference=this.palette.slice();
    this.references=(palettes??[palette]).map(p=>Uint8Array.from(p));
    this.nightPalette=nightPalette;
    this.surfaces=new Map();this.scratch=canvas(1,1);this.enabled=true;
    this.stats={frames:0,replacements:0,glyphs:0,unobservedPixels:0,overflows:0,presentMs:0,maxPresentMs:0,battleBackgrounds:0,battleWaves:0,waveFallbacks:0,sceneWaves:0,sceneWaveFallbacks:0};
    this.tileCache=new Map();this.tileCacheBytes=0;this.coverage=new Map();this.lastCorrections=[];
    // 战斗演出（只改画面层）；地址栏加 ?fx=0 关闭
    this.fx=new BattleFX(this,{enabled:!/[?&]fx=0(&|$)/.test(globalThis.location?.search??'')});
  }
  make(snapshot) {
    if(snapshot.depth!==8)return null;
    const native=surfacePixels(snapshot),high=canvas(native.width*this.scale,native.height*this.scale);
    const context=high.getContext('2d',{willReadFrequently:true});
    context.setTransform(this.scale,0,0,this.scale,0,0);context.imageSmoothingEnabled=false;
    const state={id:snapshot.id,native,high,context,basis:new Uint8Array(native.width*native.height)};this.surfaces.set(snapshot.id,state);
    this.bitmap(context,native,0,0);return state;
  }
  bitmap(context,bitmap,x,y,cacheKey=null) {
    if(cacheKey!==null){
      let cached=this.tileCache.get(cacheKey);
      const equal=(a,b)=>{if(a?.length!==b?.length)return false;if(a)for(let i=0;i<a.length;i++)if(a[i]!==b[i])return false;return true;};
      if(!cached||cached.width!==bitmap.width||cached.height!==bitmap.height||!equal(cached.pixels,bitmap.pixels)||!equal(cached.alpha,bitmap.alpha)){
        const image=canvas(bitmap.width,bitmap.height);
        image.getContext('2d').putImageData(new ImageData(rgbaPixels(bitmap,this.reference),bitmap.width,bitmap.height),0,0);
        if(cached)this.tileCacheBytes-=cached.bytes;
        cached={image,width:bitmap.width,height:bitmap.height,pixels:bitmap.pixels.slice(),alpha:bitmap.alpha?.slice(),bytes:bitmap.width*bitmap.height*6};
        this.tileCache.set(cacheKey,cached);this.tileCacheBytes+=cached.bytes;
        while(this.tileCacheBytes>16*1024*1024&&this.tileCache.size>1){const key=this.tileCache.keys().next().value;this.tileCacheBytes-=this.tileCache.get(key).bytes;this.tileCache.delete(key);}
      }
      context.save();context.imageSmoothingEnabled=false;context.drawImage(cached.image,x,y);context.restore();return;
    }
    const c=this.scratch;c.width=bitmap.width;c.height=bitmap.height;
    c.getContext('2d').putImageData(new ImageData(rgbaPixels(bitmap,this.reference),bitmap.width,bitmap.height),0,0);
    context.save();context.imageSmoothingEnabled=false;context.drawImage(c,x,y);context.restore();
  }
  reconcile(state,snapshot) {
    if(!state||snapshot.depth!==8)return;
    const actual=surfacePixels(snapshot),spans=differingSpans(actual,state.native);
    if(this.enabled&&this.battleFade?.backup===state.id){state.native=actual;return;}
    if(!spans.length)return;
    this.lastCorrections.push({surface:state.id,spans,pixels:spans.reduce((n,r)=>n+r.width,0)});
    // Unknown direct framebuffer writes (RNG, fades, memcpy) are restored only
    // where they occurred; observed HD content elsewhere remains intact.
    this.scratch.width=actual.width;this.scratch.height=actual.height;
    this.scratch.getContext('2d').putImageData(new ImageData(rgbaPixels(actual,this.reference),actual.width,actual.height),0,0);
    state.context.save();state.context.imageSmoothingEnabled=false;
    for(const r of spans){state.context.drawImage(this.scratch,r.x,r.y,r.width,1,r.x,r.y,r.width,1);state.basis.fill(0,r.y*actual.width+r.x,r.y*actual.width+r.x+r.width);this.stats.unobservedPixels+=r.width;}
    state.context.restore();state.native=actual;
  }
  fill(state,e) {
    const clip=clipObject(e.clip),n=state.native;
    const x=Math.max(0,e.x,clip?.x??0),y=Math.max(0,e.y,clip?.y??0);
    const right=Math.min(n.width,e.x+e.width,clip?clip.x+clip.width:n.width);
    const bottom=Math.min(n.height,e.y+e.height,clip?clip.y+clip.height:n.height);
    if(right<=x||bottom<=y)return;
    for(let row=y;row<bottom;row++){n.pixels.fill(e.color,row*n.width+x,row*n.width+right);state.basis.fill(0,row*n.width+x,row*n.width+right);}
    state.context.fillStyle=color(this.reference,e.color);state.context.fillRect(x,y,right-x,bottom-y);
  }
  blit(state,e) {
    const source=this.surfaces.get(e.source);if(!source)return;
    const [sx,sy,w,h]=e.sourceRect,clip=clipObject(e.clip),n=state.native;
    const left=Math.max(0,e.x,clip?.x??0,e.x-sx),top=Math.max(0,e.y,clip?.y??0,e.y-sy);
    const right=Math.min(n.width,e.x+w,clip?clip.x+clip.width:n.width,e.x+source.native.width-sx);
    const bottom=Math.min(n.height,e.y+h,clip?clip.y+clip.height:n.height,e.y+source.native.height-sy);
    if(right<=left||bottom<=top)return;
    const originX=sx+left-e.x,originY=sy+top-e.y,width=right-left,height=bottom-top;
    // Snapshot the source bytes for overlapping self-blits, as SDL does.
    const data=source===state?source.native.pixels.slice():source.native.pixels;
    const basis=source===state?source.basis.slice():source.basis;
    for(let row=0;row<height;row++) {
      const at=(originY+row)*source.native.width+originX;
      n.pixels.set(data.subarray(at,at+width),(top+row)*n.width+left);
      state.basis.set(basis.subarray(at,at+width),(top+row)*n.width+left);
    }
    if(this.enabled&&this.fx.sceneBlit(state,source,{left,top,width,height,originX,originY}))return;
    state.context.drawImage(source.high,originX*this.scale,originY*this.scale,width*this.scale,height*this.scale,left,top,width,height);
  }
  battleFadeEvent(state,e){
    if(e.stage==='end'){this.battleFade=null;return;}
    if(!this.enabled)return;
    const target=this.surfaces.get(e.target);
    if(!target||target.high.width!==state.high.width||target.high.height!==state.high.height)return;
    if(e.stage==='start'){
      const before=canvas(state.high.width,state.high.height);
      before.getContext('2d').drawImage(state.high,0,0);
      this.battleFade={backup:state.id,before};
      return;
    }
    const fade=this.battleFade;
    if(!fade||fade.backup!==state.id)return;
    const ctx=state.context;
    ctx.save();ctx.setTransform(1,0,0,1,0,0);
    ctx.globalCompositeOperation='copy';ctx.drawImage(fade.before,0,0);
    // 原版 72 次刷新里颜色逐格逼近，前半段就基本换完；线性 72 步会让死去的敌人多留约 1 秒（2026-12-08 用户反馈“人物消失的慢”）
    const p=Math.min(1,(e.step+1)/40);
    ctx.globalCompositeOperation='source-over';ctx.globalAlpha=1-(1-p)*(1-p);
    ctx.drawImage(target.high,0,0);ctx.restore();
    state.basis.set(target.basis);
  }
  paintBasis(state,bitmap,x,y,basis=0){
    const width=state.native.width,height=state.native.height;
    for(let sy=Math.max(0,-y);sy<Math.min(bitmap.height,height-y);sy++)for(let sx=Math.max(0,-x);sx<Math.min(bitmap.width,width-x);sx++)if(!bitmap.alpha||bitmap.alpha[sy*bitmap.width+sx])state.basis[(y+sy)*width+x+sx]=basis;
  }
  drawWaveRows(state,image,basis,offsets){
    const ctx=state.context,sc=this.scale,{width,height}=state.native;
    for(let y=0;y<height;y++){
      const shift=offsets[y],row=y*width;
      ctx.drawImage(image,shift*sc,y*sc,(width-shift)*sc,sc,0,y,width-shift,1);
      if(shift)ctx.drawImage(image,0,y*sc,shift*sc,sc,width-shift,y,shift,1);
      state.basis.set(basis.subarray(row+shift,row+width),row);
      if(shift)state.basis.set(basis.subarray(row,row+shift),row+width-shift);
    }
  }
  sceneWave(state,e){
    this.stats.sceneWaves++;
    const actual=surfacePixels(e.snapshot);
    const wave=battleWaveOffsets(state.native,actual,0,e.wave,this.nextWavePhase??0);
    this.nextWavePhase=(wave.phase+1)%32;
    if(!wave.matched){this.stats.sceneWaveFallbacks++;this.reconcile(state,e.snapshot);return;}
    const buffer=this.waveBuffer??=canvas(state.high.width,state.high.height);
    if(buffer.width!==state.high.width||buffer.height!==state.high.height){buffer.width=state.high.width;buffer.height=state.high.height;}
    const copy=buffer.getContext('2d');
    copy.globalCompositeOperation='copy';copy.drawImage(state.high,0,0);
    this.drawWaveRows(state,buffer,state.basis.slice(),wave.offsets);
    state.native=actual;
  }
  battleBackground(state,e){
    const source=this.surfaces.get(e.source);if(!source)return;
    this.stats.battleBackgrounds++;if(e.wave)this.stats.battleWaves++;this.fx.sceneStart(state.id);
    this.reconcile(source,e.sourceSnapshot);
    const actual=surfacePixels(e.snapshot),wave=battleWaveOffsets(source.native,actual,e.colorShift,e.wave,this.nextWavePhase??0);
    if(e.wave)this.nextWavePhase=(wave.phase+1)%32;
    // A complete background replacement also clears HD pixels extending past
    // the old native sprite alpha. Diff-only repair would leave sword trails.
    const ctx=state.context,w=actual.width,h=actual.height;ctx.save();
    if(e.colorShift)ctx.filter=`brightness(${Math.max(0,1+e.colorShift/15)})`;
    if(!e.wave){ctx.drawImage(source.high,0,0,w,h);state.basis.set(source.basis);}
    else if(wave.matched)this.drawWaveRows(state,source.high,source.basis,wave.offsets);
    else{ctx.filter='none';this.bitmap(ctx,actual,0,0);state.basis.fill(0);this.stats.waveFallbacks++;}
    ctx.restore();state.native=actual;
    this.fx.groundLayer?.(state);   // 地面破坏（裂缝、坑、焦痕、霜）：画在背景上、人物下面
  }
  draw(state,e) {
    const bitmap={width:e.width,height:e.height,pixels:e.pixels,alpha:e.alpha};
    if(!bitmap.pixels)return;
    if(e.x>=state.native.width||e.y>=state.native.height||e.x+e.width<=0||e.y+e.height<=0)return;
    const tileKey=e.archive==='gop'&&!e.shadow&&!e.colorShift&&!e.mono?`${e.chunk}:${e.frame}`:null;
    // PAL RLE routines clip to surface bounds, independently of SDL clip_rect.
    paintIndexed(state.native,bitmap,e.x,e.y,{shadow:e.shadow,colorShift:e.colorShift,mono:e.mono?e.color:null});
    if(!e.shadow)this.paintBasis(state,bitmap,e.x,e.y);
    if(this.enabled&&this.dialogue?.enabled()&&(e.dialoguePortrait||e.dialogueAdornment))return;
    // 原版四个圆形指令图标（攻击/仙术/合击/其他）：高清版用状态框上方的“战斗指令”面板代替（2026-12-09）。
    // 面板挪到状态框上方后只盖住图标一半，露出的半截很乱；四人时图标还压在第一个状态框上。原版画面不变。
    if(this.enabled&&e.archive==='data'&&e.chunk===9&&e.frame>=40&&e.frame<=43)return;
    if(this.enabled&&this.ui?.draw(state.context,e)){this.stats.replacements++;return;}
    if(this.enabled&&e.archive==='gop'&&!state.mapDrawing&&this.maps?.cover(state,e,(context=state.context)=>this.bitmap(context,bitmap,e.x,e.y,tileKey)))return;
    if(e.shadow) {
      // Preserve the original shadow silhouette and destination hue. This
      // samples the already-composited HD layer, not an opaque black sprite.
      const ctx=state.context;ctx.save();
      this.scratch.width=e.width;this.scratch.height=e.height;
      const data=new Uint8ClampedArray(e.width*e.height*4);
      for(let i=0;i<e.width*e.height;i++)data[i*4+3]=(e.alpha?.[i]??255)*.45;
      this.scratch.getContext('2d').putImageData(new ImageData(data,e.width,e.height),0,0);
      ctx.drawImage(this.scratch,e.x,e.y);ctx.restore();return;
    }
    if(this.enabled&&!e.mono&&this.fx.observe(state,e))return;
    if(this.enabled&&!e.mono&&this.assets?.has(e.archive,e.chunk,e.frame)) {
      state.context.save();
      // 2026-12-17 选目标闪烁：原版调色板 +7 让暗部亮很多，高清图按 1.47 倍只亮两成看不出闪；+7 及以上改成 2 倍
      if(e.colorShift)state.context.filter=`brightness(${e.colorShift>=7?2:Math.max(0,1+e.colorShift/15)})`;
      const drawn=this.assets.draw(state.context,e.archive,e.chunk,e.frame,e.x,e.y,e.width,e.height);
      state.context.restore();if(drawn){this.paintBasis(state,bitmap,e.x,e.y,this.assets.paletteBasis(e.archive,e.chunk,e.frame));this.stats.replacements++;
        this.fx.afterSprite(state,e,g=>this.assets.draw(g,e.archive,e.chunk,e.frame,0,0,e.width,e.height));return;}
    }
    if(e.colorShift||e.mono) {
      const shifted={...bitmap,pixels:new Uint8Array(bitmap.pixels.length)};
      paintIndexed(shifted,bitmap,0,0,{colorShift:e.colorShift,mono:e.mono?e.color:null});
      this.bitmap(state.context,shifted,e.x,e.y);
    }else this.bitmap(state.context,bitmap,e.x,e.y,tileKey);
    if(this.enabled&&!e.mono)this.fx.afterRaw?.(state,e);   // 2026-12-16 没有高清图的原版特效也要加元素粒子（如地裂天崩 fire:20）
  }
  glyph(state,e) {
    if(e.patch?.depth===8){paintIndexed(state.native,e.patch,e.patch.x,e.patch.y);this.paintBasis(state,e.patch,e.patch.x,e.patch.y);}
    if(this.enabled&&this.dialogue?.enabled()&&e.dialogue)return;
    if(this.enabled&&this.glyphs?.draw(state.context,e,this.reference)){this.stats.glyphs++;return;}
    if(e.patch?.depth===8)this.bitmap(state.context,e.patch,e.patch.x,e.patch.y);
  }
  rng(state,e) {
    const actual=surfacePixels(e.snapshot);
    // Replace the complete decoded frame, including unchanged pixels. Missing
    // artwork must clear the previous HD frame rather than leave stale areas.
    this.bitmap(state.context,actual,0,0);state.basis.fill(0);
    if(this.enabled&&this.assets?.draw(state.context,'rng',e.chunk,e.frame,0,0,actual.width,actual.height)){
      state.basis.fill(this.assets.paletteBasis('rng',e.chunk,e.frame));this.stats.replacements++;
    }
    state.native=actual;
  }
  present(packet) {
    const started=performance.now();
    this.stats.frames++;if(packet.overflow)this.stats.overflows++;
    this.lastCorrections=[];this.fx.begin(packet);
    for(const snapshot of packet.surfaces)if(snapshot.initial&&!this.surfaces.has(snapshot.id))this.make(snapshot);
    for(const e of packet.events) {
      if(e.archive&&e.archive!=='gop')this.coverage.set(`${e.archive}:${e.chunk}:${e.frame}`,{archive:e.archive,chunk:e.chunk,frame:e.frame,width:e.width,height:e.height});
      if(e.op==='palette'){if(e.palette)this.palette=e.palette;continue;}
      if(e.op==='free'){this.surfaces.delete(e.surface);continue;}
      const state=this.surfaces.get(e.surface);if(!state)continue;
      if(e.op==='sync')this.reconcile(state,e.snapshot);
      else if(e.op==='rng')this.rng(state,e);
      else if(e.op==='battle-fade')this.battleFadeEvent(state,e);
      else if(e.op==='fill')this.fill(state,e);
      else if(e.op==='blit')this.blit(state,e);
      else if(e.op==='battle-background')this.battleBackground(state,e);
      else if(e.op==='scene-wave')this.sceneWave(state,e);
      else if(e.op==='glyph')this.glyph(state,e);
      else if(e.op==='map-start'){state.mapInfo=e;state.mapDrawing=true;}
      else if(e.op==='map-end'){state.mapInfo=e;state.mapDrawing=false;if(e.layer===1&&this.enabled)this.maps?.background(state);}
      else if(e.op==='rle'||e.op==='fbp'){this.draw(state,e);if(this.enabled&&e.archive==='mgo'&&!this.maps?.isGroundPatch(e))this.maps?.afterActor(state,e);}
    }
    for(const snapshot of packet.surfaces)if(!snapshot.initial)this.reconcile(this.surfaces.get(snapshot.id),snapshot);
    if(packet.palette)this.palette=packet.palette;
    const state=this.surfaces.get(packet.screen);if(!state)return;
    if(this.enabled)this.ui?.composeStatus(state.context,packet, e=>{
      if(e.op==='glyph')return this.glyphs?.draw(state.context,e,this.reference);
      if(this.ui.draw(state.context,e))return;
      if(this.assets?.draw(state.context,e.archive,e.chunk,e.frame,e.x,e.y,e.width,e.height))return;
      if(e.pixels)this.bitmap(state.context,e,e.x,e.y);
    });
    this.fx.endPacket();
    if(this.output.width!==state.high.width||this.output.height!==state.high.height){this.output.width=state.high.width;this.output.height=state.high.height;}
    this.context.drawImage(state.high,0,0);
    const tinted=this.applyPalette(state);
    this.fx.present(this.context,tinted);
    this.atb?.draw(this.context);   // 身法条（只在 ?atb=1 时挂载，见 atb-bar.mjs）
    this.enemyHp?.draw(this.context);   // 2026-12-16 敌人血量（enemy-hp.mjs）
    this.latest=packet;
    const elapsed=performance.now()-started;this.stats.presentMs+=elapsed;this.stats.maxPresentMs=Math.max(this.stats.maxPresentMs,elapsed);
  }
  applyPalette(state) {
    const p=this.palette;if(!p)return false;
    const nightGains=this.enabled?nightPaletteGains(this.reference,this.nightPalette,p):null;
    const bases=new Set(state.basis),tables=new Map();let changes=false;
    for(const basis of bases){const r=this.references[basis]??this.reference;
      if(p.every((v,i)=>v===r[i])){tables.set(basis,null);continue;}
      changes=true;const table=new Float32Array(1024);let peak=0,refPeak=0;
      for(let i=0;i<256;i++)for(let c=0;c<3;c++){peak=Math.max(peak,p[i*4+c]);refPeak=Math.max(refPeak,r[i*4+c]);}
      const globalGain=refPeak?peak/refPeak:1;
      for(let i=0;i<256;i++){const at=i*4,oldPeak=Math.max(r[at],r[at+1],r[at+2]),gain=oldPeak?Math.max(p[at],p[at+1],p[at+2])/oldPeak:globalGain;table[at]=gain;for(let c=0;c<3;c++)table[at+1+c]=p[at+c]-r[at+c]*gain;}
      tables.set(basis,table);
    }
    if(!changes)return false;
    const image=this.context.getImageData(0,0,this.output.width,this.output.height),rgba=image.data;
    const sc=this.scale,sw=state.native.width,dw=this.output.width;
    for(let y=0;y<state.native.height;y++)for(let x=0;x<sw;x++) {
      const pixel=y*sw+x,table=tables.get(state.basis[pixel]);if(!table)continue;
      const index=state.native.pixels[pixel]*4,gain=table[index];
      for(let dy=0;dy<sc;dy++)for(let dx=0;dx<sc;dx++){
        const at=((y*sc+dy)*dw+x*sc+dx)*4;
        const hdNight=nightGains&&state.basis[pixel]===0&&
          (rgba[at]!==this.reference[index]||rgba[at+1]!==this.reference[index+1]||rgba[at+2]!==this.reference[index+2]);
        for(let c=0;c<3;c++)rgba[at+c]=hdNight?rgba[at+c]*nightGains[c]:rgba[at+c]*gain+table[index+c+1];
      }
    }
    this.context.putImageData(image,0,0);return true;
  }
}
