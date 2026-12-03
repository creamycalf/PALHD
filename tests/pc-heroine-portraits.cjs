// Run original dialogue instructions at selected chapter phases from disposable saves.
// These are rendering fixtures: they do not represent a complete story playthrough.
const { chromium } = require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const { createHash } = require('node:crypto');

const source = 'resources/pal98-runtime/';
const assetsDir = 'resources/pal98-hd/';
const out = process.env.PAL_HEROINE_PORTRAIT_DIR || 'qa/pc-remaster-stage1/heroine-portraits';
const url = 'http://127.0.0.1:' + (process.env.PAL_TEST_PORT || '4187') + '/app/full-game.html?test=1';
const fixtures = [
  { rgm: 1, script: 2514, scene: 2, event: 28, note: 'Li addresses Zhao in the inn' },
  { rgm: 13, script: 2519, scene: 2, event: 28, note: 'Zhao worries about Grandma' },
  { rgm: 19, script: 4534, scene: 21, event: 343, note: 'Zhao gives her embarrassed reply' },
  { rgm: 22, script: 5654, scene: 22, event: 396, note: 'Lin challenges Li at their first encounter' },
  { rgm: 25, script: 5823, scene: 22, event: 404, note: 'Lin denies she was afraid' },
  { rgm: 30, script: 26471, scene: 189, event: 3157, note: 'Anu speaks after the rescue' },
  { rgm: 90, script: 23939, scene: 146, event: 2400, note: 'Zhao addresses Li in serpent form' },
  { rgm: 91, script: 24198, scene: 154, event: 2478, note: 'Zhao wonders how to leave' },
];
const selected = process.argv.slice(2).map(Number);
const requested = selected.length ? fixtures.filter(fixture => selected.includes(fixture.rgm)) : fixtures;
assert(!selected.length || requested.length === new Set(selected).size, 'Unknown portrait fixture');
const chunk = (archive, n) => archive.subarray(archive.readUInt32LE(n * 4), archive.readUInt32LE((n + 1) * 4));
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');

async function main() {
  await fs.mkdir(out, { recursive: true });
  const [sss, runtimeZip, openingSave, manifestText, msg] = await Promise.all([
    fs.readFile(source + 'sss.mkf'), fs.readFile('resources/pal98-runtime.zip'), fs.readFile('engine/qa-opening-save.rpg'),
    fs.readFile(assetsDir + 'manifest.json', 'utf8'), fs.readFile(source + 'm.msg'),
  ]);
  const events = chunk(sss, 0), scenes = chunk(sss, 1), messages = chunk(sss, 3), scripts = chunk(sss, 4);
  const decoder = new TextDecoder('gb18030');
  const manifest = JSON.parse(manifestText);
  for (const pack of manifest.packs ?? []) {
    const entries = JSON.parse(await fs.readFile(assetsDir + pack, 'utf8')).assets;
    Object.assign(manifest.assets, entries);
  }
  const browser = await chromium.launch();
  try {
    const reports = [];
    for (const fixture of requested) {
      const { rgm, script, scene, event } = fixture;
      const key = 'rgm:' + rgm + ':0', entry = manifest.assets[key];
      assert(entry, `Missing registered portrait ${key}`);
      const picture = await fs.readFile(assetsDir + entry.image);
      const opcode = scripts.readUInt16LE(script * 8);
      assert([60, 61].includes(opcode), 'target script must call a native portrait dialogue');
      assert.equal(scripts.readUInt16LE(script * 8 + 2), rgm);
      const lines = [];
      for (let next = script + 1; scripts.readUInt16LE(next * 8) === 65535; next++) {
        const id = scripts.readUInt16LE(next * 8 + 2);
        lines.push(decoder.decode(msg.subarray(messages.readUInt32LE(id * 4), messages.readUInt32LE((id + 1) * 4))));
      }
      const offset = (event - 1) * 32;
      const first = scenes.readUInt16LE((scene - 1) * 8 + 6);
      const end = scenes.readUInt16LE(scene * 8 + 6);
      assert(event > first && event <= end, 'original event must belong to the chapter scene');
      const save = Buffer.from(openingSave);
      const saveEvent = save.length - events.length + offset;
      // Opening save can carry frame counters on slot objects. Require exact original identity/position/script fields.
      assert.deepEqual(save.subarray(saveEvent, saveEvent + 18), events.subarray(offset, offset + 18));
      save.writeUInt16LE(scene, 8);
      save.writeUInt16LE(events.readUInt16LE(offset + 2) - 160, 2);
      save.writeUInt16LE(events.readUInt16LE(offset + 4) - 112, 4);
      // Isolate the original dialogue phase; only the copy of the test save is altered.
      save.writeUInt16LE(0, saveEvent);
      save.writeUInt16LE(script, saveEvent + 8);
      save.writeUInt16LE(0, saveEvent + 10);
      save.writeUInt16LE(1, saveEvent + 12);
      // Use a search trigger after the scene has presented. A touch trigger
      // at load can overlay dialogue on the previous title framebuffer.
      save.writeUInt16LE(1, saveEvent + 14);
      const context = await browser.newContext({ viewport: { width: 1280, height: 850 } });
      try {
        const page = await context.newPage();
        const errors = [];
        page.on('pageerror', error => errors.push(error.message));
        await page.goto(url);
        await page.waitForFunction(() => window.palFullTest?.state().ready, null, { timeout: 60000 });
        await page.evaluate(bytes => Module.FS.writeFile('/data/1.rpg', Uint8Array.from(bytes)), [...save]);
        await page.evaluate(({ rgm, key, scene }) => {
          const { presenter } = palFullTest;
          const report = window.portraitTrace = { checks: 0, mismatches: 0, mapPresented: false, matchingNativeEvents: 0, replacement: null };
          const draw = presenter.assets.draw.bind(presenter.assets);
          presenter.assets.draw = (ctx, archive, chunk, frame, ...rect) => {
            const found = draw(ctx, archive, chunk, frame, ...rect);
            if (found && archive === 'rgm' && chunk === rgm && frame === 0)
              report.replacement = { image: presenter.assets.frames.get(key).image, rect };
            return found;
          };
          const present = presenter.present.bind(presenter);
          presenter.present = packet => {
            if (packet.scene !== scene) return present(packet);
            const before = Module._PAL_HD_ScreenHash();
            present(packet);
            if (presenter.latest === packet && packet.events.some(event => event.op === 'map-end')) report.mapPresented = true;
            report.checks++;
            if (before !== Module._PAL_HD_ScreenHash()) report.mismatches++;
            for (const event of packet.events)
              if (event.archive === 'rgm' && event.chunk === rgm && event.frame === 0) report.matchingNativeEvents++;
          };
        }, { rgm, key, scene });
        const press = name => page.keyboard.press(name, { delay: 130 });
        await page.locator('#start').click();
        await page.waitForFunction(() => palFullTest.presenter.coverage.has('fbp:4:0'), null, { timeout: 60000 });
        await page.waitForTimeout(800);
        await press('Enter');
        await page.waitForFunction(() => palFullTest.presenter.coverage.has('fbp:2:0'), null, { timeout: 60000 });
        await page.waitForTimeout(3000);
        for (const name of ['ArrowDown', 'Enter', 'Enter']) {
          await press(name);
          await page.waitForTimeout(430);
        }
        await page.waitForFunction(() => portraitTrace.mapPresented, null, { timeout: 30000 });
        assert.equal(await page.evaluate(() => portraitTrace.matchingNativeEvents), 0, 'Dialogue began before the deliberate input');
        await press('Enter');
        await page.waitForFunction(() => portraitTrace.matchingNativeEvents > 0, null, { timeout: 30000 });
        await page.waitForTimeout(1500);
        const trace = await page.evaluate(() => portraitTrace);
        const state = await page.evaluate(() => palFullTest.state());
        assert.equal(trace.replacement?.image, entry.image);
        assert.deepEqual(trace.replacement.rect.slice(2), entry.logicalSize);
        assert.equal(trace.mismatches, 0);
        assert.equal(state.stats.overflows, 0);
        assert.deepEqual(errors, []);
        const snapshot = async (id, name) => {
          const png = await page.locator('#' + id).evaluate(canvas => canvas.toDataURL('image/png'));
          await fs.writeFile(out + '/' + name, Buffer.from(png.split(',')[1], 'base64'));
        };
        await snapshot('canvas', 'rgm-' + rgm + '-original.png');
        await snapshot('hd-screen', 'rgm-' + rgm + '-hd.png');
        reports.push({ ...fixture, lines, entry, assetSHA256: sha256(picture), trace, errors });
      } finally {
        await context.close();
      }
    }
    await fs.writeFile(out + '/runtime.json', JSON.stringify({
      url, isolatedDialoguePhases: true, nativeScriptSHA256: sha256(sss), runtimeZipSHA256: sha256(runtimeZip), reports,
    }, null, 2) + '\n');
    console.log('PASS original dialogue RGM ' + reports.map(({ rgm }) => rgm).join(', ') + '; exact image bindings, original geometry and unchanged native screen hashes.');
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
