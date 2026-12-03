// Read-only route planning through original lily-pad ride scripts.
const fs=require('node:fs');
const scripts=JSON.parse(fs.readFileSync('qa/character-fixes/2026-11-26-character15-pre-suzhou/native-scripts.json','utf8'));
const grid=JSON.parse(fs.readFileSync('resources/pal98-reference/map-6-collision.json','utf8'));
const directions=[['d',-16,8],['l',-16,-8],['u',16,-8],['r',16,8]];
function destination(trigger){
 let dest=null;
 for(let i=trigger;i<trigger+24;i++){
  const [op,x,y,h]=scripts[i];if(op===0||op===1)return dest;
  if(op===0x7a)dest=[x*32+h*16,y*16+h*8];
 }return null;
}
function transition(e){
 let to=null,position=[e.x,e.y],next=e.trigger;
 for(let i=e.trigger;i<e.trigger+32;i++){
  const [op,x,y,h]=scripts[i];
  if(op===0||op===1||op===2){next=op===1?i+1:op===2?x:e.trigger;break;}
  if(op===0x44)position=[x*32+h*16,y*16+h*8];
  if(op===0x7a)to=[x*32+h*16,y*16+h*8];
 }
 return {to,event:{...e,x:position[0],y:position[1],trigger:next}};
}
function route(state,statueId){
 const statue=state.events.find(e=>e.id===statueId),goal=new Set(directions.map(([,dx,dy])=>[statue.x-dx,statue.y-dy].join(',')));
 const pads=state.events.filter(e=>e.id>=244&&e.id<=260).map(e=>[e,transition(e).event]);
 const blocked=new Set(state.events.filter(e=>e.state>=2).map(e=>[e.x,e.y].join(',')));
 const q=[[state.x,state.y,0,-1,null]],seen=new Set([state.x+','+state.y+',0']);
 for(let i=0;i<q.length;i++){
  if(q.length>750000)throw Error('Lotus route search exceeded bounded state space');
  const [x,y,bits]=q[i];if(goal.has(x+','+y)){const path=[];for(let j=i;q[j][3]>=0;j=q[j][3])path.unshift(q[j][4]);return {statue,steps:path,face:directions.find(([,dx,dy])=>x+dx===statue.x&&y+dy===statue.y)?.[0]};}
  for(const [key,dx,dy] of directions){
   let nx=x+dx,ny=y+dy,k=nx+','+ny;
   if(nx<0||nx>=2048||ny<0||ny>=2048||blocked.has(k)||grid[Math.floor(ny/16)*2+(nx%32?1:0)]?.[Math.floor(nx/32)]!==0)continue;
   const padIndex=pads.findIndex((phases,j)=>{const e=phases[bits>>j&1];return e.x===nx&&e.y===ny;}),step={key,x:nx,y:ny};let nextBits=bits;
   if(padIndex>=0){const e=pads[padIndex][bits>>padIndex&1],ride=transition(e);if(ride.to){step.ride={id:e.id,to:ride.to};[nx,ny]=ride.to;nextBits^=1<<padIndex;}}
   k=nx+','+ny+','+nextBits;if(seen.has(k))continue;seen.add(k);q.push([nx,ny,nextBits,i,step]);
  }
 }return null;
}
module.exports={route,destination};
