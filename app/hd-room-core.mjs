// PAL's four logical directions, native 16x8 half-tile steps, 10 logic frames/s.
// An obstacle cancels the entire step. There is no axis sliding or free movement.
export const DIRECTIONS=Object.freeze([[-16,8],[-16,-8],[16,-8],[16,8]]);
export const KEY_DIRECTION=Object.freeze({s:0,ArrowDown:0,a:1,ArrowLeft:1,w:2,ArrowUp:2,d:3,ArrowRight:3});
export function walkable(s,x,y){x=Math.round(x);y=Math.round(y);return x>=0&&y>=0&&x<s.width&&y<s.height&&s.collision.rows[y][x]===1&&s.visible[y*s.width+x]===1;}
export function onGrid(s,x,y){const [ox,oy]=s.occlusion?.worldToCropOffset||[0,0],wx=x-ox,wy=y-oy;return wx%16===0&&wy%8===0&&Math.abs((wx/16-wy/8)%2)===0;}
export function step(s,from,direction){const [dx,dy]=DIRECTIONS[direction],next=[from[0]+dx,from[1]+dy];return onGrid(s,...from)&&walkable(s,...next)?next:null;}
export function route(s,from,to){if(!onGrid(s,...from)||!walkable(s,...from))return [];const cols=Math.ceil(s.width/16),rows=Math.ceil(s.height/8);if(!s.isoGrid){s.isoGrid=new Uint8Array(cols*rows);for(let i=0;i<s.isoGrid.length;i++){const x=i%cols*16,y=Math.floor(i/cols)*8;s.isoGrid[i]=onGrid(s,x,y)&&walkable(s,x,y)?1:0;}}
 let goal=-1,distance=Infinity;for(let i=0;i<s.isoGrid.length;i++)if(s.isoGrid[i]){const d=Math.abs(i%cols*16-to[0])+2*Math.abs(Math.floor(i/cols)*8-to[1]);if(d<distance){distance=d;goal=i;}}
 const start=from[1]/8*cols+from[0]/16;if(goal<0||!s.isoGrid[start])return [];const parent=new Int32Array(s.isoGrid.length).fill(-1),queue=[start];parent[start]=start;let head=0;
 while(head<queue.length){const u=queue[head++];if(u===goal)break;const x=u%cols,y=Math.floor(u/cols);for(const [dx,dy] of [[-1,1],[-1,-1],[1,-1],[1,1]]){const nx=x+dx,ny=y+dy,v=ny*cols+nx;if(nx<0||ny<0||nx>=cols||ny>=rows||!s.isoGrid[v]||parent[v]!==-1)continue;parent[v]=u;queue.push(v);}}
 if(parent[goal]<0)return [];const points=[];for(let u=goal;u!==start;u=parent[u])points.push([u%cols*16,Math.floor(u/cols)*8]);points.push([...from]);return points.reverse();}
