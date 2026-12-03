import {HD_OCCLUDERS,hdOccludersAt} from '../hd-occluders.mjs';
import {drawMapAmbient} from './ambient.mjs';
import {unifySceneWater} from './scene-water.mjs';

function polygon(context,points){context.beginPath();for(let i=0;i<points.length;i++)context[i?'lineTo':'moveTo'](...points[i]);context.closePath();}

/** Registered scene art. Geometry/visibility masks never enter game logic. */
export class HDMaps {
  constructor(scale=4){this.scale=scale;this.coverCache=new Map();this.coverCacheBytes=0;this.backgroundTiles=new Map();this.backgroundTileBytes=0;this.segments=[];this.pending=new Map();this.used=new Map();this.mask=document.createElement('canvas');this.alpha=document.createElement('canvas');this.coverTile=document.createElement('canvas');}
  async load(){const response=await fetch('/resources/pal98-hd/scenes/manifest.json');if(!response.ok)throw Error('Map manifest unavailable');const m=await response.json();this.segments=m.segments.filter(s=>s.active);return this;}
  needsMap(map){return this.segments.some(s=>s.map===map&&!s.bitmap&&!s.failed);}
  async prepareMap(map){
    if(this.pending.has(map))return this.pending.get(map);
    this.used.set(map,performance.now());
    const promise=Promise.all(this.segments.filter(s=>s.map===map&&!s.bitmap&&!s.failed).map(async s=>{
      try{
        const response=await fetch('/resources/pal98-hd/'+s.image);if(!response.ok)throw Error(s.image);
        let bitmap=await createImageBitmap(await response.blob());
        bitmap=await unifySceneWater(bitmap,s);
        if(s.feather){
          const c=document.createElement('canvas');c.width=bitmap.width;c.height=bitmap.height;const ctx=c.getContext('2d');ctx.drawImage(bitmap,0,0);bitmap.close();ctx.globalCompositeOperation='destination-in';
          // Edge-specific fades keep solid structures opaque at an overlap.
          // These affect display alpha only, never native map geometry.
          for(const axis of ['x','y']){
            const length=axis==='x'?c.width:c.height, world=axis==='x'?s.width:s.height;
            const [start,end]=axis==='x'?['left','right']:['top','bottom'];
            const a=Math.min(.49,(s.featherEdges?.[start]??s.feather)/world);
            const b=Math.min(.49,(s.featherEdges?.[end]??s.feather)/world);
            const g=ctx.createLinearGradient(0,0,axis==='x'?length:0,axis==='y'?length:0);
            g.addColorStop(0,a?'#0000':'#000');if(a)g.addColorStop(a,'#000');
            if(b)g.addColorStop(1-b,'#000');g.addColorStop(1,b?'#0000':'#000');
            ctx.fillStyle=g;ctx.fillRect(0,0,c.width,c.height);
          }
          bitmap=await createImageBitmap(c);
        }
        s.bitmap=bitmap;
      }catch(error){s.failed=true;console.warn('Map art fallback:',error.message);}
    })).then(()=>{
      // Retain at most three complete maps; original game bytes remain resident
      // according to the engine's own lifetime and are never changed here.
      while(this.used.size>3){const oldest=[...this.used].filter(([id])=>id!==map).sort((a,b)=>a[1]-b[1])[0];if(!oldest)break;this.used.delete(oldest[0]);for(const s of this.segments.filter(s=>s.map===oldest[0])){s.bitmap?.close();delete s.bitmap;}}
    });
    this.pending.set(map,promise);try{await promise;}finally{this.pending.delete(map);}
  }
  active(state){if(!state.mapInfo)return [];const map=state.mapInfo.map;if(this.needsMap(map))void this.prepareMap(map);return this.segments.filter(s=>s.map===map&&s.bitmap);}
  isGroundPatch(event){return event.archive==='mgo'&&event.chunk===55;}
  background(state){
    const v=state.mapInfo.viewport;
    state.context.save();state.context.imageSmoothingEnabled=true;state.context.imageSmoothingQuality='high';
    for(const s of this.active(state)){
      const x=s.x-v.x,y=s.y-v.y,ctx=state.context,size=128;
      const left=Math.max(0,Math.floor(-x/size)),top=Math.max(0,Math.floor(-y/size));
      const right=Math.min(Math.ceil(s.width/size),Math.ceil((ctx.canvas.width/this.scale-x)/size));
      const bottom=Math.min(Math.ceil(s.height/size),Math.ceil((ctx.canvas.height/this.scale-y)/size));
      for(let row=top;row<bottom;row++)for(let col=left;col<right;col++){
        const key=s.id+':'+col+':'+row;let tile=this.backgroundTiles.get(key);
        if(tile&&tile.bitmap!==s.bitmap){this.backgroundTileBytes-=tile.bytes;this.backgroundTiles.delete(key);tile=null;}
        if(!tile){
          const w=Math.min(size,s.width-col*size),h=Math.min(size,s.height-row*size),image=document.createElement('canvas');image.width=w*this.scale;image.height=h*this.scale;
          const target=image.getContext('2d');target.setTransform(this.scale,0,0,this.scale,0,0);target.imageSmoothingEnabled=true;target.imageSmoothingQuality='high';
          target.drawImage(s.bitmap,-col*size,-row*size,s.width,s.height);
          tile={image,bitmap:s.bitmap,w,h,bytes:image.width*image.height*4};this.backgroundTileBytes+=tile.bytes;
        }
        this.backgroundTiles.delete(key);this.backgroundTiles.set(key,tile);
        while(this.backgroundTileBytes>64*1024*1024&&this.backgroundTiles.size>1){const oldest=this.backgroundTiles.keys().next().value;this.backgroundTileBytes-=this.backgroundTiles.get(oldest).bytes;this.backgroundTiles.delete(oldest);}
        ctx.imageSmoothingEnabled=false;ctx.drawImage(tile.image,x+col*size,y+row*size,tile.w,tile.h);
      }
    }
    // Draw below actors and UI, after the registered background has reset.
    drawMapAmbient(state.context,state.mapInfo.map,v,this.active(state),performance.now()/1000,
      {reducedMotion:globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches??false});
    state.context.restore();
  }
  cover(state,event,drawOriginal){
    const active=this.active(state);if(!active.length)return false;
    const v=state.mapInfo.viewport,ctx=state.context;
    const intersect=active.filter(s=>event.x+event.width>s.x-v.x&&event.y+event.height>s.y-v.y&&event.x<s.x+s.width-v.x&&event.y<s.y+s.height-v.y);
    if(!intersect.length)return false;
    const scale=this.scale;
    const key=event.pixels?JSON.stringify([state.mapInfo.map,event.chunk,event.frame,event.x+v.x,event.y+v.y,event.width,event.height]):null;
    const equal=(a,b)=>{if(a?.length!==b?.length)return false;if(a)for(let i=0;i<a.length;i++)if(a[i]!==b[i])return false;return true;};
    let cached=key&&this.coverCache.get(key);
    if(cached&&equal(cached.pixels,event.pixels)&&equal(cached.alpha,event.alpha)&&cached.segments.length===intersect.length&&intersect.every((s,i)=>cached.segments[i]===s.bitmap&&cached.occluders[i]===HD_OCCLUDERS[s.id])){
      this.coverCache.delete(key);this.coverCache.set(key,cached);ctx.save();ctx.imageSmoothingEnabled=false;ctx.drawImage(cached.image,event.x,event.y,event.width,event.height);ctx.restore();return true;
    }
    // Compose the foreground tile offscreen before covering the actor. A
    // feathered segment replaces only its alpha-weighted share of the native
    // tile, so an opaque cliff stays opaque through the blend and overlaps.
    this.coverTile.width=event.width*scale;this.coverTile.height=event.height*scale;
    const cover=this.coverTile.getContext('2d');cover.setTransform(scale,0,0,scale,0,0);
    cover.save();cover.translate(-event.x,-event.y);drawOriginal(cover);cover.restore();
    for(const s of intersect){
      this.alpha.width=event.width;this.alpha.height=event.height;
      const pixels=new Uint8ClampedArray(event.width*event.height*4);
      for(let i=0;i<event.width*event.height;i++)pixels.set([255,255,255,event.alpha?.[i]??255],i*4);
      this.alpha.getContext('2d').putImageData(new ImageData(pixels,event.width,event.height),0,0);
      this.mask.width=event.width*scale;this.mask.height=event.height*scale;
      const m=this.mask.getContext('2d');m.setTransform(scale,0,0,scale,0,0);m.imageSmoothingEnabled=false;m.drawImage(this.alpha,0,0);
      const x=s.x-v.x-event.x,y=s.y-v.y-event.y;
      m.save();m.translate(x,y);m.globalCompositeOperation='destination-out';m.fillStyle='#fff';m.strokeStyle='#fff';m.lineWidth=12;m.lineJoin='round';
      for(const object of HD_OCCLUDERS[s.id]??[])for(const p of object.clearPolygons??object.polygons){polygon(m,p);m.fill();m.stroke();}
      m.restore();m.globalCompositeOperation='source-in';m.imageSmoothingEnabled=true;m.drawImage(s.bitmap,x,y,s.width,s.height);
      // C' = C * (1 - segmentAlpha) + maskedHD. Add the premultiplied HD
      // pixels after removing their share; source-over here would attenuate
      // the retained native pixels a second time and expose the actor.
      cover.save();cover.globalCompositeOperation='destination-out';cover.imageSmoothingEnabled=true;
      cover.drawImage(s.bitmap,x,y,s.width,s.height);
      cover.globalCompositeOperation='lighter';cover.drawImage(this.mask,0,0,event.width,event.height);cover.restore();
    }
    if(key){
      const image=document.createElement('canvas');image.width=this.coverTile.width;image.height=this.coverTile.height;image.getContext('2d').drawImage(this.coverTile,0,0);
      if(cached)this.coverCacheBytes-=cached.bytes;
      cached={image,bytes:image.width*image.height*4,pixels:event.pixels.slice(),alpha:event.alpha?.slice(),segments:intersect.map(s=>s.bitmap),occluders:intersect.map(s=>HD_OCCLUDERS[s.id])};
      this.coverCache.delete(key);this.coverCache.set(key,cached);this.coverCacheBytes+=cached.bytes;
      while(this.coverCacheBytes>16*1024*1024&&this.coverCache.size>1){const oldest=this.coverCache.keys().next().value;this.coverCacheBytes-=this.coverCache.get(oldest).bytes;this.coverCache.delete(oldest);}
    }
    ctx.save();ctx.imageSmoothingEnabled=false;ctx.drawImage(this.coverTile,event.x,event.y,event.width,event.height);ctx.restore();
    return true;
  }
  afterActor(state,event){
    if(!state.mapInfo)return;
    const v=state.mapInfo.viewport,ctx=state.context;
    const pose=`${event.archive}:${event.chunk}:${event.frame}`;
    for(const s of this.active(state)){
      const footX=event.x+Math.floor(event.width/2)+v.x-s.x,footY=event.y+event.height+v.y-s.y;
      if(footX<0||footX>s.width||footY<0||footY>s.height)continue;
      ctx.save();ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';ctx.translate(s.x-v.x,s.y-v.y);
      for(const object of hdOccludersAt(s.id,footX,footY,pose))for(const p of object.polygons){ctx.save();polygon(ctx,p);ctx.clip();ctx.drawImage(s.bitmap,0,0,s.width,s.height);ctx.restore();}
      ctx.restore();
    }
  }
}
