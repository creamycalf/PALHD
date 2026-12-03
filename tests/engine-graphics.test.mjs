import {test} from 'node:test';
import assert from 'node:assert/strict';
import {decodeRLE,paintIndexed,shadowIndex,shiftIndex,surfacePixels,rgbaPixels,differingSpans} from '../app/engine/graphics.mjs';
import {hdOccludersAt} from '../app/hd-occluders.mjs';

test('RLE distinguishes transparent pixels from opaque palette zero and runs crossing rows',()=>{
  const bitmap=decodeRLE(Uint8Array.from([2,0,0,0,3,0,2,0,129,4,0,33,34,35,129]));
  assert.deepEqual([...bitmap.pixels],[0,0,33,34,35,0]);
  assert.deepEqual([...bitmap.alpha],[0,255,255,255,255,0]);
  const target={width:3,height:2,pixels:Uint8Array.from([99,99,99,99,99,99])};
  paintIndexed(target,bitmap,0,0);
  assert.deepEqual([...target.pixels],[99,0,33,34,35,99]);
});
test('clipping and shadow modify destination intensity while retaining hue',()=>{
  const bitmap={width:3,height:2,pixels:new Uint8Array(6).fill(15)};
  const target={width:2,height:2,pixels:Uint8Array.from([47,63,79,95])};
  paintIndexed(target,bitmap,-1,-1,{shadow:true});
  assert.deepEqual([...target.pixels],[39,55,79,95]);
  assert.equal(shadowIndex(0xff),0xf7);
  assert.equal(shiftIndex(0x4e,9),0x4f);
  assert.equal(shiftIndex(0x41,-9),0x40);
});
test('pitch and frame reconciliation do not mistake padding for game pixels',()=>{
  const snapshot={width:2,height:2,pitch:4,depth:8,pixels:Uint8Array.from([1,2,99,99,3,4,99,99])};
  const decoded=surfacePixels(snapshot);
  assert.deepEqual([...decoded.pixels],[1,2,3,4]);
  const expected={...decoded,pixels:Uint8Array.from([1,5,6,4])};
  assert.deepEqual(differingSpans(decoded,expected),[{x:1,y:0,width:1,height:1},{x:0,y:1,width:1,height:1}]);
  const palette=new Uint8Array(1024);palette.set([12,34,56,0],4);
  assert.deepEqual([...rgbaPixels({width:1,height:1,pixels:Uint8Array.of(1)},palette)],[12,34,56,255]);
});
test('invalid bitmap input is rejected before allocating or reading past the end',()=>{
  assert.throws(()=>decodeRLE(Uint8Array.of(0,0,0,0)));
  assert.throws(()=>decodeRLE(Uint8Array.of(2,0,1,0,2,4)));
});

test('the bed stays behind the three scripted on-bed poses and covers floor-level poses', () => {
  const atBed = pose => hdOccludersAt('bedroom', 250, 100, pose).map(object => object.id);
  const ordinary = atBed('mgo:2:0');
  assert.ok(ordinary.includes('bed'));
  assert.deepEqual(atBed('mgo:193:2'), ordinary);
  for (const frame of [11, 10, 1]) {
    assert.deepEqual(atBed(`mgo:193:${frame}`), ordinary.filter(id => id !== 'bed'));
  }
});
