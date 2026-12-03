/** GPL-3.0: direct adaptation of SDLPAL scene.c PAL_CalcCoverTiles.
 * Supply hero foot world coordinate and native frame dimensions.
 * Output tiles are the original engine's cover candidates AFTER hero in Y-sort.
 * Composite map is drawn first. Then hero. Then these tile RGBA images at coverRect.
 * For multiple actors use one combined sorted draw list, not repeated hero+tiles.
 */
export function createCoverSelector(metadata) {
  const byCell=new Map(metadata.tiles.map(t=>[`${t.x},${t.y},${t.h},${t.layer}`,t]));
  return function coverTiles(worldX,worldY,frameWidth,frameHeight,worldLayer=0) {
    const trunc=Math.trunc;
    // Original PAL_AddSpriteToDraw player entry: left x, y+layer+10, iLayer=layer+6.
    const entryX=worldX-trunc(frameWidth/2), entryY=worldY+worldLayer+10, iLayer=worldLayer+6;
    const sx=entryX-trunc(iLayer/2),sy=entryY-iLayer,sh=sx%32?1:0;
    const found=new Map();
    const left=trunc((sx-trunc(frameWidth/2))/32),right=trunc((sx+trunc(frameWidth/2))/32);
    for(let y=trunc((sy-frameHeight-15)/16);y<=trunc(sy/16);y++) {
      for(let x=left;x<=right;x++) {
        let dx=0,dy=0,dh=0;
        for(let i=x===left?0:3;i<5;i++) {
          if(i===0){dx=x;dy=y;dh=sh;}
          else if(i===1)dx=x-1;
          else if(i===2){dx=sh?x:x-1;dy=sh?y+1:y;dh=1-sh;}
          else if(i===3){dx=x+1;dy=y;dh=sh;}
          else {dx=sh?x+1:x;dy=sh?y+1:y;dh=1-sh;}
          for(let layer=0;layer<2;layer++) {
            const key=`${dx},${dy},${dh},${layer}`,t=byCell.get(key);
            if(t && t.height>0 && (dy+t.height)*16+dh*8>=sy && t.sortYWorld>=entryY)found.set(key,t);
          }
        }
      }
    }
    return [...found.values()].sort((a,b)=>a.sortYWorld-b.sortYWorld);
  };
}
/** Original player's bitmap placement, in crop-space; PAL foot baseline includes +4. */
export function heroDrawRect(meta,worldX,worldY,width,height) {
  return [worldX-Math.trunc(width/2)+meta.worldToCropOffset[0],worldY+4-height+meta.worldToCropOffset[1],width,height];
}
