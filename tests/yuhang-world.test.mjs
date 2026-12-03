import test from 'node:test';
import assert from 'node:assert/strict';
import {scenes,passable,findPath,clearSegment} from '../app/yuhang-world.mjs';
test('all scene exits and destination spawns are reachable',()=>{
 for(const s of Object.values(scenes))for(const d of s.doors){assert(scenes[d.to],`${s.id} -> ${d.to}`);assert(passable(scenes[d.to],...d.spawn),`${s.id}/${d.id} blocked arrival`);const route=findPath(s,s.spawn,[d.x,d.y]);assert(route.length,`${s.id}/${d.id} no path`);assert(Math.hypot(route.at(-1)[0]-d.x,route.at(-1)[1]-d.y)<90,`${s.id}/${d.id} unreachable trigger`);for(let i=1;i<route.length;i++)assert(clearSegment(s,route[i-1],route[i]),`${s.id}/${d.id} crosses a wall`);}
});
test('downstairs path cannot jump the narrow gap beside the stair wall',()=>{
 assert(!clearSegment(scenes.inn,[490,340],[480,340]));
 const route=findPath(scenes.inn,[570,177],[244,337]);assert(route.length);for(let i=1;i<route.length;i++)assert(clearSegment(scenes.inn,route[i-1],route[i]));
});
test('buildings, sea and tables are not walkable',()=>{
 assert(!passable(scenes.town,1100,350));assert(!passable(scenes.harbor,1600,800));assert(!passable(scenes.inn,550,540));assert(passable(scenes.town,1040,570));
});
