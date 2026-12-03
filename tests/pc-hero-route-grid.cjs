// The data is a read-only extraction of the original MAP.
// This planner only picks keyboard directions for the isolated route test.
const maps=require('../qa/pc-remaster-stage1/hero-route-walkability.json');
const directions=[['d',-16,8],['l',-16,-8],['u',16,-8],['r',16,8]];

function walkable(map,x,y) {
  const h=x%32?1:0;
  return maps[map]?.[Math.floor(y/16)*2+h]?.[Math.floor(x/32)]==='1';
}

function plan(map,from,to,avoid=[]) {
  const key=(x,y)=>x+','+y;
  const seen=new Set(avoid.map(p=>key(...p)));
  const queue=[[...from,[]]];
  seen.add(key(...from));
  for(let i=0;i<queue.length;i++){
    const [x,y,path]=queue[i];
    if(x===to[0]&&y===to[1])return path;
    for(const [dir,dx,dy] of directions) {
      const nx=x+dx,ny=y+dy;
      if(!walkable(map,nx,ny) || seen.has(key(nx,ny)))continue;
      seen.add(key(nx,ny));
      queue.push([nx,ny,[...path,[dir,nx,ny]]]);
    }
  }
  return null;
}
module.exports={plan};
if(require.main===module){
  const [map,x,y,tx,ty,...avoid]=process.argv.slice(2).map(Number);
  const obstacles=[];
  for(let i=0;i<avoid.length;i+=2)obstacles.push(avoid.slice(i,i+2));
  const path=plan(map,[x,y],[tx,ty],obstacles);
  if(!path)throw Error('No path on current map');
  const groups=[];
  for(const [dir,nx,ny] of path) {
    if(groups.at(-1)?.[0]===dir)groups.at(-1)[1]++;
    else groups.push([dir,1,nx,ny]);
    groups.at(-1)[2]=nx;
    groups.at(-1)[3]=ny;
  }
  console.log(groups);
}
