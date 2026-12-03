// Enter the Water Moon Palace confrontation from an isolated chapter save.
// Only the save's camera/scene and the prior dialogue's event-state change
// are set; the production renderer and the original trigger script run normally.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const {chromium} = require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const {enableStoryCompare} = require('../qa/character-audit/story-compare-hook.cjs');

const out = process.env.PAL_HEROINE_TRACE_DIR || 'qa/pc-remaster-stage1/heroine-water-palace';
const url = `http://127.0.0.1:${process.env.PAL_TEST_PORT || 4187}/app/full-game.html?test=1`;
const scene = 21, eventId = 349, startScript = 4415;
const x = 512, y = 1528;

async function fixture() {
  const save = await fs.readFile('engine/qa-opening-save.rpg');
  const sss = await fs.readFile('resources/pal98-runtime/sss.mkf');
  const objects = sss.subarray(sss.readUInt32LE(0), sss.readUInt32LE(4));
  const scripts = sss.subarray(sss.readUInt32LE(16), sss.readUInt32LE(20));
  const change = [0, 2, 4, 6].map(offset => scripts.readUInt16LE(4409 * 8 + offset));
  assert.deepEqual(change, [0x49, eventId, 2, 0]);
  const source = (eventId - 1) * 32;
  const object = save.length - objects.length + source;
  assert.deepEqual(save.subarray(object, object + 32), objects.subarray(source, source + 32));
  assert.equal(save.readUInt16LE(object + 8), startScript);
  save.writeUInt16LE(x - 160, 2);
  save.writeUInt16LE(y - 112, 4);
  save.writeUInt16LE(scene, 8);
  save.writeUInt16LE(change[2], object + 12);
  return save;
}

async function main() {
  const manifest = JSON.parse(await fs.readFile('resources/pal98-hd/actors/npc/manifest.json', 'utf8'));
  const ids = ['mgo:365:12', 'mgo:365:13'];
  const expected = Object.fromEntries(ids.map(id => [id, manifest.assets[id].image]));
  const save = await fixture();
  const browser = await chromium.launch({headless: true});
  try {
    const page = await browser.newPage({viewport: {width: 1440, height: 1050}});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(url);
    await page.waitForFunction(() => window.palFullTest?.state().ready, {}, {timeout: 60000});
    await page.evaluate(({bytes, scene, expected}) => {
      Module.FS.writeFile('/data/1.rpg', Uint8Array.from(bytes));
      const presenter = palFullTest.presenter, assets = presenter.assets;
      const present = presenter.present.bind(presenter), draw = assets.draw.bind(assets);
      const attempted = new Set();
      const trace = window.heroineTrace = {checks: 0, mismatches: 0, native: {}, frames: {}};
      assets.draw = (ctx, archive, chunk, frame, ...args) => {
        const drawn = draw(ctx, archive, chunk, frame, ...args);
        const id = `${archive}:${chunk}:${frame}`;
        if (drawn && expected[id] === assets.frames.get(id)?.image && expected[id]) attempted.add(id);
        return drawn;
      };
      presenter.present = packet => {
        attempted.clear();
        const hash = packet.scene === scene ? Module._PAL_HD_ScreenHash() : null;
        present(packet);
        if (hash === null) return;
        trace.checks++;
        if (hash !== Module._PAL_HD_ScreenHash()) trace.mismatches++;
        for (const pose of packet.events) {
          const id = `${pose.archive}:${pose.chunk}:${pose.frame}`;
          if (pose.archive === 'mgo' && pose.chunk === 365 && !pose.shadow) {
            trace.native[id] = (trace.native[id] ?? 0) + 1;
            if (attempted.has(id) && !trace.frames[id]) {
              trace.frames[id] = {image: expected[id], rect: [pose.x, pose.y, pose.width, pose.height],
                hd: presenter.output.toDataURL(), original: document.querySelector('#canvas').toDataURL()};
            }
          }
        }
      };
    }, {bytes: [...save], scene, expected});
    const writeComparison = await enableStoryCompare(page,[365],scene);
    const key = async name => {
      await page.keyboard.press(name, {delay: 130});
      await page.waitForTimeout(420);
    };
    await page.locator('#start').click();
    await page.waitForFunction(() => palFullTest.presenter.coverage.has('fbp:4:0'), {}, {timeout: 60000});
    await page.waitForTimeout(1000);
    await key('Enter');
    await page.waitForFunction(() => palFullTest.presenter.coverage.has('fbp:2:0'), {}, {timeout: 60000});
    await page.waitForTimeout(3000);
    for (const name of ['ArrowDown', 'Enter', 'Enter']) await key(name);
    await page.waitForFunction(() => {
      Module._PAL_HD_ReadState();
      return Module.palNativeState.inMainGame;
    }, {}, {timeout: 60000});
    const readState = () => page.evaluate(() => {
      Module._PAL_HD_ReadState();
      const {scene, map, x, y, slot} = Module.palNativeState;
      return {scene, map, x, y, slot};
    });
    const loaded = await readState();
    for (let press = 0; press < 70; press++) {
      if (await page.evaluate(ids => ids.every(id => id in heroineTrace.frames), ids)) break;
      await key('Enter');
    }
    const trace = await page.evaluate(() => heroineTrace);
    await fs.mkdir(out, {recursive: true});
    for (const [id, record] of Object.entries(trace.frames)) {
      for (const layer of ['hd', 'original']) {
        await fs.writeFile(path.join(out, id.replaceAll(':', '-') + '-' + layer + '.png'),
          Buffer.from(record[layer].split(',')[1], 'base64'));
        delete record[layer];
      }
    }
    const report = {url, fixture: {scene, eventId, startScript, x, y}, loaded, final: await readState(), expected, trace, errors};
    await fs.writeFile(path.join(out, 'runtime.json'), JSON.stringify(report, null, 2) + '\n');
    console.log(JSON.stringify(report));
    for (const id of ids) assert(trace.frames[id], `Original event must draw active replacement ${id}`);
    assert.equal(trace.mismatches, 0);
    assert.deepEqual(errors, []);
    await writeComparison();
  } finally {
    await browser.close();
  }
}

main().catch(error => {console.error(error); process.exitCode = 1;});
