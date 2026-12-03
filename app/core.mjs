// Original technical sample. These layouts and dialogues are not PAL game data.
export const scenes = {
  inn: {name:'客栈 · 技术样板', start:[6,7], rows:[
    '#############',
    '#...........#',
    '#.TTT...TTT.#',
    '#.TTT...TTT.#',
    '#...........#',
    '#....N......#',
    '#...........#',
    '#...........#',
    '######D######'], npc:[5,5], door:[6,8], next:'garden', arrival:[6,1]},
  garden: {name:'庭院 · 技术样板', start:[6,1], rows:[
    '######D######',
    '#...........#',
    '#.###...###.#',
    '#...#...#...#',
    '###.#.#.#.#.#',
    '#...#.#...#.#',
    '#.###.#####.#',
    '#.....C.....#',
    '#############'], door:[6,0], next:'inn', arrival:[6,7]}
};
export function initialState(){return {version:1,scene:'inn',x:6,y:7,facing:[0,-1],flags:{talked:false,chest:false}};}
export function validState(s){
  return s?.version===1 && Object.hasOwn(scenes,s.scene) && Number.isInteger(s.x) && Number.isInteger(s.y)
    && '.D'.includes(scenes[s.scene].rows[s.y]?.[s.x]??'?')
    && Array.isArray(s.facing) && s.facing.length===2 && s.facing.every(Number.isInteger) && Math.abs(s.facing[0])+Math.abs(s.facing[1])===1
    && typeof s.flags?.talked==='boolean' && typeof s.flags?.chest==='boolean';
}
export function move(s,dx,dy){
  if(Math.abs(dx)+Math.abs(dy)!==1) return false;
  s.facing=[dx,dy]; const map=scenes[s.scene], x=s.x+dx,y=s.y+dy;
  if(!'.D'.includes(map.rows[y]?.[x]??'?'))return false;
  if(map.rows[y][x]==='D'){s.scene=map.next;[s.x,s.y]=map.arrival;}else{ s.x=x;s.y=y; }
  return true;
}
export function interact(s){
  const tile=scenes[s.scene].rows[s.y+s.facing[1]]?.[s.x+s.facing[0]];
  if(tile==='N'){s.flags.talked=true;return ['掌柜','先去庭院走走吧。穿过门口，就能找到路尽头的箱子。\n（技术测试对白，非原作剧情）'];}
  if(tile==='C'){if(s.flags.chest)return ['木箱','箱子已经打开了。'];s.flags.chest=true;return ['木箱','找到了一枚测试信物。换一种画面，这段记录也会保留。'];}
  return null;
}
export const required = ['sss.mkf','data.mkf','map.mkf','gop.mkf','mgo.mkf','rgm.mkf','pat.mkf','fbp.mkf','f.mkf','abc.mkf','ball.mkf','fire.mkf','rng.mkf','m.msg','word.dat'];
export function inspectMKF(buffer){
  const bytes=buffer instanceof ArrayBuffer?buffer:buffer.buffer.slice(buffer.byteOffset,buffer.byteOffset+buffer.byteLength);
  if(bytes.byteLength<8)throw Error('MKF 文件过短');
  const view=new DataView(bytes),first=view.getUint32(0,true);
  if(first<8||first%4||first>bytes.byteLength)throw Error('MKF 偏移表无效');
  const count=first/4-1; let previous=first;
  for(let i=1;i<=count;i++){const offset=view.getUint32(i*4,true);if(offset<previous||offset>bytes.byteLength)throw Error('MKF 数据块越界');previous=offset;}
  if(previous!==bytes.byteLength)throw Error('MKF 结束偏移与文件大小不符');
  return {chunks:count,bytes:bytes.byteLength};
}
