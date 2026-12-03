import fs from 'node:fs';
import assert from 'node:assert/strict';
import {inspectMKF} from '../app/core.mjs';
const raw=fs.readFileSync('resources/pal98/sss.mkf'),adapted=fs.readFileSync('resources/pal98-runtime/sss.mkf');
function chunk(b,i){return b.subarray(b.readUInt32LE(i*4),b.readUInt32LE(i*4+4));}
for(const i of [0,1,2,4])assert.deepEqual(chunk(raw,i),chunk(adapted,i),`SSS chunk ${i} must remain unchanged`);
for(const name of fs.readdirSync('resources/pal98-runtime').filter(n=>n.endsWith('.mkf'))){inspectMKF(fs.readFileSync('resources/pal98-runtime/'+name));if(name!=='sss.mkf')assert.deepEqual(fs.readFileSync('resources/pal98/'+name),fs.readFileSync('resources/pal98-runtime/'+name));}
const offsets=chunk(adapted,3),text=fs.readFileSync('resources/pal98-runtime/m.msg');assert.equal(offsets.readUInt32LE(offsets.length-4),text.length);assert.equal(offsets.length,chunk(raw,3).length);
console.log('PASS: all MKF containers; SSS event, scene, object and script chunks unchanged; message offsets rebuilt consistently.');
