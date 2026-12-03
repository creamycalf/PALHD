// Presentation-only PAL bitmap primitives. Index arithmetic follows SDLPAL's
// palcommon.c (GPL-3.0); no game-state values are calculated in this module.
export function decodeRLE(bytes) {
  let p=0;
  if(bytes[0]===2&&bytes[1]===0&&bytes[2]===0&&bytes[3]===0)p=4;
  const width=bytes[p]|bytes[p+1]<<8,height=bytes[p+2]|bytes[p+3]<<8;
  p+=4;
  if(!width||!height||width*height>4_194_304)throw Error('Invalid PAL bitmap');
  const pixels=new Uint8Array(width*height),alpha=new Uint8Array(width*height);
  let i=0;
  while(i<pixels.length) {
    if(p>=bytes.length)throw Error('Truncated PAL RLE');
    const run=bytes[p++];
    if((run&128)&&run<=128+width)i+=run-128;
    else {
      if(p+run>bytes.length||i+run>pixels.length)throw Error('Invalid PAL RLE run');
      pixels.set(bytes.subarray(p,p+run),i);alpha.fill(255,i,i+run);p+=run;i+=run;
    }
  }
  if(i!==pixels.length)throw Error('Invalid PAL RLE skip');
  return {width,height,pixels,alpha};
}

export function shadowIndex(index) { return (index&240)|((index&15)>>1); }
export function shiftIndex(index,shift=0,mono=null) {
  return (mono===null?index&240:mono&240)|Math.max(0,Math.min(15,(index&15)+shift));
}

export function paintIndexed(target,bitmap,x,y,{shadow=false,colorShift=0,mono=null,clip=null}={}) {
  const left=Math.max(0,x,clip?.x??0),top=Math.max(0,y,clip?.y??0);
  const right=Math.min(target.width,x+bitmap.width,clip?clip.x+clip.width:target.width);
  const bottom=Math.min(target.height,y+bitmap.height,clip?clip.y+clip.height:target.height);
  for(let dy=top;dy<bottom;dy++)for(let dx=left;dx<right;dx++) {
    const si=(dy-y)*bitmap.width+dx-x,di=dy*target.width+dx;
    if(bitmap.alpha&&!bitmap.alpha[si])continue;
    target.pixels[di]=shadow?shadowIndex(target.pixels[di]):shiftIndex(bitmap.pixels[si],colorShift,mono);
  }
}

export function surfacePixels(snapshot) {
  if(snapshot.depth!==undefined&&snapshot.depth!==8)throw Error('Expected indexed PAL surface');
  const pixels=new Uint8Array(snapshot.width*snapshot.height);
  const pitch=snapshot.pitch??snapshot.width;
  for(let y=0;y<snapshot.height;y++)pixels.set(snapshot.pixels.subarray(y*pitch,y*pitch+snapshot.width),y*snapshot.width);
  return {width:snapshot.width,height:snapshot.height,pixels};
}

export function rgbaPixels(bitmap,palette) {
  const stride=palette.length>=1024?4:3,data=new Uint8ClampedArray(bitmap.width*bitmap.height*4);
  for(let i=0;i<bitmap.pixels.length;i++) {
    const pi=bitmap.pixels[i]*stride,di=i*4;
    data[di]=palette[pi];data[di+1]=palette[pi+1];data[di+2]=palette[pi+2];data[di+3]=bitmap.alpha?.[i]??255;
  }
  return data;
}

/** Contiguous changed spans preserve HD areas unaffected by unhooked writes. */
export function differingSpans(actual,expected) {
  if(actual.width!==expected.width||actual.height!==expected.height)throw Error('Surface geometry changed');
  const spans=[];
  for(let y=0;y<actual.height;y++) {
    let x=0;
    while(x<actual.width) {
      while(x<actual.width&&actual.pixels[y*actual.width+x]===expected.pixels[y*actual.width+x])x++;
      const start=x;
      while(x<actual.width&&actual.pixels[y*actual.width+x]!==expected.pixels[y*actual.width+x])x++;
      if(x>start)spans.push({x:start,y,width:x-start,height:1});
    }
  }
  return spans;
}
