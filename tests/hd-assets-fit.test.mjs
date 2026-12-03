import test from 'node:test';
import assert from 'node:assert/strict';
import {HDAssets} from '../app/hd-assets.mjs';

function render(fit, sourceRect = [10, 20, 100, 400], flipX = false, fitInsets, excludeSourceRect) {
  const assets = new HDAssets();
  assets.frames.set('mgo:3:0', {
    image: 'test.png', sourceRect, logicalSize: [22, 50],
    spriteBounds: [2, 0, 20, 48], fit, flipX, fitInsets, excludeSourceRect
  });
  const image = {};
  assets.images.set('test.png', image);
  assets.scales.set('test.png', [.5, .5]);
  let drawn;
  const transforms = [];
  const clipPath = [];
  const context = {
    save() {}, restore() {}, drawImage(...args) { drawn = args; },
    beginPath() { clipPath.length = 0; },
    rect(...args) { clipPath.push(args); },
    clip(rule) { clipPath.push(rule); },
    translate(...args) { transforms.push(['translate', ...args]); },
    scale(...args) { transforms.push(['scale', ...args]); }
  };
  assert.equal(assets.draw(context, 'mgo', 3, 0, 100, 200, 22, 50), true);
  return Object.assign(drawn, {transforms, clipPath});
}

test('existing registrations retain their destination bounds', () => {
  assert.deepEqual(render(undefined).slice(1), [5, 10, 50, 200, 102, 200, 20, 48]);
});

test('contain preserves tall figure aspect and the original bottom-center position', () => {
  const [, sx, sy, sw, sh, x, y, width, height] = render('contain');
  assert.deepEqual([sx, sy, sw, sh], [5, 10, 50, 200]);
  assert.equal(width / height, 100 / 400);
  assert.equal(x + width / 2, 112);
  assert.equal(y + height, 248);
  assert.equal(height, 48);
});

test('contain keeps a wide action inside its allocated bounds with its feet on the baseline', () => {
  const [, , , , , x, y, width, height] = render('contain', [0, 0, 400, 100]);
  assert.equal(width / height, 4);
  assert.equal(x, 102);
  assert.equal(width, 20);
  assert.equal(y + height, 248);
});

test('a mirrored frame retains its fitted dimensions and bottom-center location', () => {
  const drawn = render('contain', [10, 20, 100, 400], true);
  assert.deepEqual(drawn.transforms, [['translate', 118, 200], ['scale', -1, 1]]);
  assert.deepEqual(drawn.slice(5), [0, 0, 12, 48]);
});

test('airborne poses fit above the native shadow without changing the native frame', () => {
  const [, , , , , x, y, width, height] = render('contain', [0, 0, 100, 400], false, [0, 0, 0, 12]);
  assert.equal(x + width / 2, 112);
  assert.equal(height, 36);
  assert.equal(y + height, 236);
});

test('atlas exclusion follows a flipped, fitted frame without changing placement', () => {
  const sourceRect = [10, 20, 100, 400];
  const baseline = render('contain', sourceRect, true);
  const masked = render('contain', sourceRect, true, undefined, [60, 120, 25, 50]);
  assert.deepEqual(masked.slice(1), baseline.slice(1));
  assert.deepEqual(masked.transforms, baseline.transforms);
  assert.deepEqual(masked.clipPath, [[0, 0, 12, 48], [6, 12, 3, 6], 'evenodd']);
});

test('replacement parts keep their logical placement outside the base image clip', () => {
  const assets = new HDAssets();
  assets.frames.set('mgo:3:0', {
    image: 'pose.png', sourceRect: [0, 0, 100, 100], logicalSize: [32, 32],
    spriteBounds: [0, 0, 25, 25], excludeSourcePolygon: [[50, 40], [100, 40], [100, 100]],
    displayPatch: {image: 'prop.png', sourceRect: [40, 80, 20, 20], destination: [24, 20, 5, 5]}
  });
  assets.images.set('pose.png', 'pose');
  assets.images.set('prop.png', 'prop');
  assets.scales.set('prop.png', [.5, .25]);
  let depth = 0;
  const calls = [];
  const context = {
    save() { depth++; }, restore() { depth--; }, beginPath() {}, rect() {},
    moveTo() {}, lineTo() {}, closePath() {}, clip() {},
    drawImage(...args) { calls.push([depth, ...args]); }
  };
  assert.equal(assets.draw(context, 'mgo', 3, 0, 100, 200, 32, 32), true);
  assert.deepEqual(calls, [
    [2, 'pose', 0, 0, 100, 100, 100, 200, 25, 25],
    [1, 'prop', 20, 20, 10, 5, 124, 220, 5, 5],
  ]);
  assert.equal(depth, 0);
});
