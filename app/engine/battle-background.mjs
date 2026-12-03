/** Recover the native row rotation from copied pixels. No engine state writes.
 * PAL_ApplyWave's private phase is matched against all 32 native candidates. */
export function battleWaveOffsets(source,actual,colorShift,wave,preferredPhase=0){
  const width=source.width,height=source.height,offsets=new Uint16Array(height);
  if(!wave||width!==320||height!==200)return{offsets,phase:preferredPhase,matched:true};
  const shifted=source.pixels.map(v=>(v&240)|Math.max(0,Math.min(15,(v&15)+colorShift)));
  const values=new Uint16Array(32);let a=0,b=68;
  for(let i=0;i<16;i++){b-=8;a+=b;values[i]=Math.floor(a*wave/256);values[i+16]=320-values[i];}
  for(let attempt=0;attempt<32;attempt++){
    const phase=(preferredPhase+attempt)%32;let match=true;
    for(let y=0;y<height&&match;y++){const offset=values[(phase+y)%32]%width,at=y*width;
      for(let x=0;x<width;x++)if(actual.pixels[at+x]!==shifted[at+(x+offset)%width]){match=false;break;}
    }
    if(match){for(let y=0;y<height;y++)offsets[y]=values[(phase+y)%32]%width;return{offsets,phase,matched:true};}
  }
  return{offsets,phase:preferredPhase,matched:false};
}
