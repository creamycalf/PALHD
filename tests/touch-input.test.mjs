import test from 'node:test';
import assert from 'node:assert/strict';
import {attachTouchInput} from '../app/touch-input.mjs';
function fixture(){let time=0,id=0;const timers=new Map(),events=[];const buttons=['Enter','ArrowUp','ArrowDown','Escape'].map(key=>({dataset:{key},setPointerCapture(){}}));const input=attachTouchInput(buttons,(key,down)=>events.push({key,down,time}),{now:()=>time,schedule:(f,ms)=>{timers.set(++id,{f,at:time+ms});return id;},cancel:id=>timers.delete(id)});return {buttons,input,events,event:(pointerId,button=0)=>({pointerId,button,preventDefault(){}}),advance(ms){time+=ms;for(const [id,t] of [...timers])if(t.at<=time){timers.delete(id);t.f();}}};}
test('short touch survives pointerup followed by automatic lost capture',()=>{const f=fixture(),b=f.buttons[0];b.onpointerdown(f.event(1));f.advance(5);b.onpointerup(f.event(1));b.onlostpointercapture(f.event(1));f.advance(114);assert.equal(f.events.length,1);f.advance(1);assert.deepEqual(f.events,[{key:'Enter',down:true,time:0},{key:'Enter',down:false,time:120}]);});
test('background/cancel immediately releases all directions and cancels pending release',()=>{const f=fixture();f.buttons[1].onpointerdown(f.event(1));f.buttons[2].onpointerdown(f.event(2));f.buttons[1].onpointerup(f.event(1));f.advance(10);f.input.releaseAll();assert.equal(f.events.filter(e=>!e.down).length,2);f.advance(500);assert.equal(f.events.length,4);});
test('two fingers on same key cannot release each other',()=>{const f=fixture(),b=f.buttons[0];b.onpointerdown(f.event(1));b.onpointerdown(f.event(2));f.advance(150);b.onpointerup(f.event(1));f.advance(10);assert.equal(f.events.length,1);b.onpointercancel(f.event(2));assert.equal(f.events.length,2);});
test('a long hold releases without an additional minimum delay',()=>{const f=fixture(),b=f.buttons[1];b.onpointerdown(f.event(1));f.advance(800);b.onpointerup(f.event(1));f.advance(0);assert.equal(f.events[1].time,800);});

test('system Back does not release a screen Back button that is still held', () => {
  const f = fixture(), back = f.buttons[3];
  back.onpointerdown(f.event(1));
  f.advance(60);
  f.input.pulse('Escape');
  f.advance(200);
  assert.deepEqual(f.events, [{key: 'Escape', down: true, time: 0}]);
  back.onpointerup(f.event(1));
  assert.deepEqual(f.events[1], {key: 'Escape', down: false, time: 260});
});

test('a second system Back extends the pulse and backgrounding cancels it', () => {
  const f = fixture();
  f.input.pulse('Escape');
  f.advance(100);
  f.input.pulse('Escape');
  f.advance(50);
  assert.equal(f.events.length, 1);
  f.input.releaseAll();
  f.advance(1000);
  assert.deepEqual(f.events, [
    {key: 'Escape', down: true, time: 0},
    {key: 'Escape', down: false, time: 150}
  ]);
});

test('a secondary mouse button does not drive the game', () => {
  const f = fixture(), direction = f.buttons[1];
  direction.onpointerdown(f.event(1, 2));
  direction.onpointerup(f.event(1, 2));
  f.advance(200);
  assert.deepEqual(f.events, []);
});
