const imageKey = asset => asset.image + (asset.tint ? '#' + asset.tint : '') +
  (asset.nativeShade ? '#shade-' + asset.nativeShade.id : '');

async function shadedBitmap(image, asset, scaleX, scaleY) {
  const shade = asset.nativeShade;
  if (!Number.isInteger(shade.width) || shade.width < 1 ||
      !Number.isInteger(shade.height) || shade.height < 1 ||
      shade.values?.length !== shade.width * shade.height * 2 ||
      shade.values.some(value => !Number.isInteger(value) || value < 0 || value > 255)) {
    throw new Error('Invalid native sprite shading');
  }
  const canvas = document.createElement('canvas');
  canvas.width = image.width;
  canvas.height = image.height;
  const context = canvas.getContext('2d', {willReadFrequently: true});
  context.drawImage(image, 0, 0);
  const [sx, sy, sw, sh] = asset.sourceRect.map((value, index) =>
    Math.round(value * (index % 2 ? scaleY : scaleX)));
  const pixels = context.getImageData(sx, sy, sw, sh);
  for (let y = 0; y < sh; y++) {
    const mapY = Math.min(shade.height - 1, Math.floor(y * shade.height / sh));
    for (let x = 0; x < sw; x++) {
      const mapX = Math.min(shade.width - 1, Math.floor(x * shade.width / sw));
      const sample = (mapY * shade.width + mapX) * 2;
      const pixel = (y * sw + x) * 4;
      const brightness = shade.values[sample] / 255;
      pixels.data[pixel] *= brightness;
      pixels.data[pixel + 1] *= brightness;
      pixels.data[pixel + 2] *= brightness;
      pixels.data[pixel + 3] *= shade.values[sample + 1] / 255;
    }
  }
  context.putImageData(pixels, sx, sy);
  return createImageBitmap(canvas);
}

async function tintedBitmap(image, stops) {
  if (!stops?.length || stops[0][0] !== 0 || stops.at(-1)[0] !== 255) {
    throw new Error('Invalid sprite tint');
  }
  const table = new Uint8ClampedArray(256 * 3);
  let stop = 0;
  for (let level = 0; level < 256; level++) {
    while (level > stops[stop + 1][0]) stop++;
    const low = stops[stop];
    const high = stops[stop + 1];
    const amount = (level - low[0]) / (high[0] - low[0]);
    for (let channel = 0; channel < 3; channel++) {
      table[level * 3 + channel] = low[channel + 1] + (high[channel + 1] - low[channel + 1]) * amount;
    }
  }
  const canvas = document.createElement('canvas');
  canvas.width = image.width;
  canvas.height = image.height;
  const context = canvas.getContext('2d', {willReadFrequently: true});
  context.drawImage(image, 0, 0);
  const pixels = context.getImageData(0, 0, image.width, image.height);
  const rgba = pixels.data;
  for (let i = 0; i < rgba.length; i += 4) {
    if (!rgba[i + 3]) continue;
    const level = Math.round(.2126 * rgba[i] + .7152 * rgba[i + 1] + .0722 * rgba[i + 2]) * 3;
    rgba[i] = table[level];
    rgba[i + 1] = table[level + 1];
    rgba[i + 2] = table[level + 2];
  }
  return createImageBitmap(pixels);
}

/** Presentation-only replacements. All coordinates and animation frames come
 * from the original engine; this registry never contains movement or rules. */
export class HDAssets {
  constructor(base='/resources/pal98-hd/') { this.base=base;this.frames=new Map();this.images=new Map();this.pending=new Map();this.failed=new Set();this.chunks=new Map();this.factors=new Map();this.scales=new Map();this.used=new Map();this.bytes=0;this.limit=256*1024*1024; }
  async load() {
    const response=await fetch(this.base+'manifest.json');
    if(!response.ok) throw Error('HD manifest: '+response.status);
    const manifest=await response.json();
    for(const path of manifest.packs??[]){const r=await fetch(this.base+path);if(!r.ok)throw Error(path+': '+r.status);Object.assign(manifest.assets,(await r.json()).assets);}
    this.frames=new Map(Object.entries(manifest.assets).filter(([,asset])=>!asset.disabled));
    this.tintSources=new Map();
    this.tintStops=manifest.tints??{};
    for(const [key,asset] of this.frames){
      const group=key.split(':').slice(0,2).join(':');
      const source=imageKey(asset);
      if(asset.tint || asset.nativeShade)this.tintSources.set(source,asset);
      if(!this.chunks.has(group))this.chunks.set(group,new Set());this.chunks.get(group).add(source);
      const [,,w,h]=asset.spriteBounds??[0,0,...asset.logicalSize];
      const factor=Math.min(1,Math.max(w*4/asset.sourceRect[2],h*4/asset.sourceRect[3]));
      this.factors.set(source,Math.max(this.factors.get(source)||0,factor));
      if(asset.displayPatch){
        const {image,sourceRect,destination}=asset.displayPatch;
        this.chunks.get(group).add(image);
        const patchFactor=Math.min(1,Math.max(destination[2]*4/sourceRect[2],destination[3]*4/sourceRect[3]));
        this.factors.set(image,Math.max(this.factors.get(image)||0,patchFactor));
      }
    }
    // Only the first story scene is warm at startup. All other textures are
    // decoded at the original resource-loading boundary and held in an LRU.
    await Promise.all([['mgo',2],['mgo',193],['mgo',627],['mgo',628],['rgm',1],['rgm',55]].map(([a,c])=>this.preloadChunk(a,c)));
    return this;
  }
  needsChunk(archive,chunk){return [...(this.chunks.get(`${archive}:${chunk}`)??[])].some(path=>!this.images.has(path)&&!this.failed.has(path));}
  async preloadChunk(archive,chunk){await Promise.all([...(this.chunks.get(`${archive}:${chunk}`)??[])].map(path=>this.preload(path)));}
  async preload(path){
    if(this.images.has(path)){this.used.set(path,performance.now());return;}
    if(this.pending.has(path))return this.pending.get(path);
    if(this.failed.has(path))return;
    const promise=(async()=>{
      try{const tint=this.tintSources.get(path);const response=await fetch(this.base+(tint?.image??path));if(!response.ok)throw Error(path+': '+response.status);
        let image=await createImageBitmap(await response.blob());const factor=this.factors.get(path)||1,originalWidth=image.width,originalHeight=image.height;
        if(factor<.95){const smaller=await createImageBitmap(image,{resizeWidth:Math.max(1,Math.round(image.width*factor)),resizeHeight:Math.max(1,Math.round(image.height*factor)),resizeQuality:'high'});image.close();image=smaller;}
        if(tint?.tint){try{const variant=await tintedBitmap(image,this.tintStops[tint.tint]);image.close();image=variant;}catch(error){image.close();throw error;}}
        if(tint?.nativeShade){try{const variant=await shadedBitmap(image,tint,image.width/originalWidth,image.height/originalHeight);image.close();image=variant;}catch(error){image.close();throw error;}}
        this.images.set(path,image);this.scales.set(path,[image.width/originalWidth,image.height/originalHeight]);this.used.set(path,performance.now());this.bytes+=image.width*image.height*4;
        const oldest=[...this.used].sort((a,b)=>a[1]-b[1]);
        while(this.bytes>this.limit&&oldest.length>1){const [key]=oldest.shift();if(key===path)continue;const old=this.images.get(key);this.bytes-=old.width*old.height*4;old.close();this.images.delete(key);this.used.delete(key);}
      }catch(error){this.failed.add(path);console.warn('HD asset fallback:',error.message);}
      finally{this.pending.delete(path);}
    })();this.pending.set(path,promise);return promise;
  }
  has(archive,chunk,frame=0) { return this.frames.has(`${archive.toLowerCase()}:${chunk}:${frame}`); }
  paletteBasis(archive,chunk,frame=0){return this.frames.get(`${archive.toLowerCase()}:${chunk}:${frame}`)?.paletteBasis??0;}
  draw(context,archive,chunk,frame,x,y,width,height) {
    const asset=this.frames.get(`${archive.toLowerCase()}:${chunk}:${frame}`);
    if(!asset) return false;
    const key=imageKey(asset),image=this.images.get(key);
    if(!image){void this.preload(key);return false;}
    const patch=asset.displayPatch,patchImage=patch&&this.images.get(patch.image);
    if(patch&&!patchImage){void this.preload(patch.image);return false;}
    this.used.set(key,performance.now());
    const [imageScaleX,imageScaleY]=this.scales.get(key)||[1,1];
    const [w,h]=asset.logicalSize;
    const [bx,by,bw,bh]=asset.spriteBounds??[0,0,w,h];
    let drawX=x+bx,drawY=y+by,drawWidth=bw,drawHeight=bh;
    if(asset.fit==='contain'){
      const [left,top,right,bottom]=asset.fitInsets??[0,0,0,0];
      const fitWidth=bw-left-right,fitHeight=bh-top-bottom;
      const scale=Math.min(fitWidth/asset.sourceRect[2],fitHeight/asset.sourceRect[3]);
      drawWidth=asset.sourceRect[2]*scale;
      drawHeight=asset.sourceRect[3]*scale;
      drawX+=left+(fitWidth-drawWidth)/2;
      drawY+=top+fitHeight-drawHeight;
    }
    context.save();
    // The original title reveal shortens an RLE header in place. A shorter
    // native bitmap reveals its top rows; it does not squash the whole image.
    if((width??w)!==w||(height??h)!==h){context.beginPath();context.rect(x,y,width??w,height??h);context.clip();}
    context.imageSmoothingEnabled=true;
    if(patch)context.save();
    if(asset.flipX){
      context.translate(drawX+drawWidth,drawY);
      context.scale(-1,1);
      drawX=0;
      drawY=0;
    }
    if(asset.excludeSourceRect||asset.excludeSourcePolygon){
      // Independently drawn poses can overlap in an atlas. Exclude the
      // neighboring pixels without changing the fitted pose or its anchor.
      const [sx,sy,sw,sh]=asset.sourceRect;
      const scaleX=drawWidth/sw,scaleY=drawHeight/sh;
      context.beginPath();
      context.rect(drawX,drawY,drawWidth,drawHeight);
      if(asset.excludeSourceRect){
        const [ex,ey,ew,eh]=asset.excludeSourceRect;
        context.rect(drawX+(ex-sx)*scaleX,drawY+(ey-sy)*scaleY,ew*scaleX,eh*scaleY);
      }else{
        for(const [index,[ex,ey]] of asset.excludeSourcePolygon.entries()){
          context[index?'lineTo':'moveTo'](drawX+(ex-sx)*scaleX,drawY+(ey-sy)*scaleY);
        }
        context.closePath();
      }
      context.clip('evenodd');
    }
    context.drawImage(image,...asset.sourceRect.map((v,i)=>v*(i%2?imageScaleY:imageScaleX)),drawX,drawY,drawWidth,drawHeight);
    if(patch){
      context.restore();
      this.used.set(patch.image,performance.now());
      const scales=this.scales.get(patch.image)??[1,1];
      const [dx,dy,dw,dh]=patch.destination;
      context.drawImage(patchImage,...patch.sourceRect.map((value,index)=>value*scales[index%2]),x+dx,y+dy,dw,dh);
    }
    context.restore();
    return true;
  }
}
