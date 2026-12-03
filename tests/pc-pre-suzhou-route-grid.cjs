const fs=require('node:fs');
const grids=new Map();
function plan(map,from,to,avoid=[]){
 if(!grids.has(map))grids.set(map,JSON.parse(fs.readFileSync(`resources/pal98-reference/map-${map}-collision.json`,'utf8')));
 const grid=grids.get(map),seen=new Set(avoid.map(p=>p.join(','))),q=[[...from,[]]];seen.add(from.join(','));
 for(let i=0;i<q.length;i++){
  const [x,y,path]=q[i];if(x===to[0]&&y===to[1])return path;
  for(const [key,dx,dy] of [['d',-16,8],['l',-16,-8],['u',16,-8],['r',16,8]]){
   const nx=x+dx,ny=y+dy,k=nx+','+ny;
   if(nx<0||nx>=2048||ny<0||ny>=2048||seen.has(k)||grid[Math.floor(ny/16)*2+(nx%32?1:0)]?.[Math.floor(nx/32)]!==0)continue;
   seen.add(k);q.push([nx,ny,[...path,[key,nx,ny]]]);
  }
 }return null;
}
module.exports={plan};
