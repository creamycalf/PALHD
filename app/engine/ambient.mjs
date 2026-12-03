// Presentation-only, world-anchored ambient motion. Regions are opt-in after
// visual review; neither this module nor its masks participate in PAL logic.
export const AMBIENT_REGIONS = [
  {id:'island-lotus-west-water',map:6,segment:'character14-island-maze-west',
   origin:[208,304],polygons:[[[24,340],[112,340],[112,462],[24,462]]],
   points:[[54,372],[86,430]]},
  {id:'island-lotus-entry-water',map:6,segment:'character14-island-maze-entry',
   origin:[208,880],polygons:[[[24,500],[708,500],[708,696],[24,696]],
     [[280,172],[440,172],[440,196],[280,260]]],
   points:[[130,544],[280,600],[458,532],[610,648],[358,670],[350,210],[405,192]]}
];

export function drawMapAmbient(context,map,viewport,segments,time,{reducedMotion=false}={}) {
  if(reducedMotion)return 0;
  let count=0;
  for(const region of AMBIENT_REGIONS){
    if(region.map!==map||!segments.some(s=>s.id===region.segment&&s.bitmap))continue;
    context.save();context.translate(region.origin[0]-viewport.x,region.origin[1]-viewport.y);
    context.beginPath();
    for(const polygon of region.polygons){polygon.forEach(([x,y],i)=>context[i?'lineTo':'moveTo'](x,y));context.closePath();}
    context.clip();context.lineWidth=.7;
    for(let i=0;i<region.points.length;i++){
      const [x,y]=region.points[i],phase=(time*.23+i*.21)%1;
      context.strokeStyle=`rgba(171,212,196,${.12*Math.sin(phase*Math.PI)})`;
      context.beginPath();context.ellipse(x+Math.sin(time*.35+i)*2,y,5+phase*14,1.5+phase*3,0,0,Math.PI*2);context.stroke();
    }
    context.restore();count++;
  }
  return count;
}
