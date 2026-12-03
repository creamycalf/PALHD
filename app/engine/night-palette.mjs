// Fit the original PAT night palette (including its fade) without stamping
// the native pixel geometry onto independently drawn HD characters and maps.
export function nightPaletteGains(reference, night, current) {
  if (!night || night.length !== current.length) return null;
  let dot=0, norm=0;
  for(let i=0;i<current.length;i++)if(i%4!==3){dot+=night[i]*current[i];norm+=night[i]*night[i];}
  const fade=norm?dot/norm:0;
  if(fade>1.03)return null;
  let error=0;
  for(let i=0;i<current.length;i++)if(i%4!==3)error=Math.max(error,Math.abs(current[i]-night[i]*fade));
  if(error>4.1)return null;
  return [0,1,2].map(c=>{let xy=0,xx=0;for(let i=c;i<reference.length;i+=4){xy+=reference[i]*night[i];xx+=reference[i]*reference[i];}return (xx?xy/xx:1)*fade;});
}
