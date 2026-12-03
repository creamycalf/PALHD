// Play original chapter events in an isolated browser using temporary saves.
const { chromium } = require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const fs = require('node:fs/promises');
const path = require('node:path');
const { enableStoryCompare } = require('../qa/character-audit/story-compare-hook.cjs');

const port = Number(process.env.PAL_TEST_PORT || 4187);
const scenarios = {
  '193': { start: 4, scene: 2, x: 1280, y: 1472, chunks: [193], naturalCount: 3,
    requireVisible: true, requiredFrames: [1, 10, 11], out: 'bedside-return-scene',
    event: { id: 49, nativeScript: 1810, state: 1, triggerMode: 1, autoResume: 1778, entryScript: 1782,
      beforeTransition: [0x65, 0, 193, 0xffff] } },
  '194': { start: 22, scene: 22, x: 912, y: 1104, chunks: [194], naturalCount: 3, sceneActor: true,
    requireVisible: true, requiredFrames: [0, 1, 2], out: 'yueru-whip-scene' },
  '538': { start: 177, scene: 175, x: 1472, y: 688, chunks: [538], naturalCount: 9,
    requiredFrames: [0, 1, 2, 3, 4, 5, 6, 7, 9], out: 'injury-scene', candidate: 'stage1-538-candidate/candidate-registration.json' },
  '228': { start: 22, scene: 22, x: 912, y: 1032, chunks: [228], naturalCount: 20, out: 'sword-injury-scene', candidate: 'stage1-228-candidate/candidate-registration.json',
    event: { id: 397, nativeScript: 5981, state: 1 } },
  '229': { start: 22, scene: 22, x: 944, y: 1016, chunks: [229], naturalCount: 1, sceneActor: true,
    requireVisible: true, requiredFrames: [5], out: 'sword-injury-contact',
    event: { id: 405, nativeScript: 5844, resume: 5894, state: 1, position: [944, 1016],
      precedingStates: [{ id: 396, nativeScript: 5628, sprite: 194, state: 0 },
        { id: 401, nativeScript: 0, sprite: 195, state: 0 },
        { id: 402, nativeScript: 0, sprite: 110, state: 2 },
        { id: 403, nativeScript: 0, sprite: 148, state: 2 },
        { id: 404, nativeScript: 5816, sprite: 229, state: 2 }] } },
  '229-revisit': { start: 196, scene: 197, x: 1120, y: 688, chunks: [229], naturalCount: 4, sceneActor: true,
    requireVisible: true, requiredFrames: [0, 1, 2, 6], out: 'yueru-sword-memory',
    event: { id: 3340, nativeScript: 0, autoResume: 28735 } },
  '240': { start: 33, scene: 33, x: 1088, y: 736, chunks: [240], naturalCount: 12, sceneActor: true,
    requireVisible: true, requiredFrames: Array.from({ length: 12 }, (_, frame) => frame), out: 'yueru-sword-practice' },
  '245': { start: 38, scene: 38, x: 1168, y: 712, chunks: [245], naturalCount: 1, sceneActor: true,
    waitForMap: true, requireVisible: true, requiredFrames: [9], out: 'formal-gown-scene',
    event: { id: 617, nativeScript: 0 } },
  '259': { start: 50, scene: 50, x: 256, y: 1408, chunks: [259], naturalCount: 27,
    requiredFrames: Array.from({ length: 27 }, (_, frame) => frame), out: 'fishing-scene',
    event: { id: 831, nativeScript: 9948, resume: 9951, triggerMode: 4 } },
  '438': { start: 195, scene: 195, x: 1488, y: 488, chunks: [438], naturalCount: 1, sceneActor: true,
    waitForMap: true, requireVisible: true, requiredFrames: [0], out: 'formal-gown-revisit-scene',
    event: { id: 3334, nativeScript: 0 } },
  '459': { start: 94, scene: 94, x: 736, y: 552, chunks: [459], naturalCount: 1, sceneActor: true,
    requireVisible: true, requiredFrames: [0], out: 'yueru-sword-ready',
    event: { id: 1759, nativeScript: 0, state: 1 } },
  '511': { start: 171, scene: 146, x: 1152, y: 1472, chunks: [511], naturalCount: 5,
    requiredFrames: [0, 1, 2, 3, 4], out: 'snake-carry-scene', event: { id: 2853, nativeScript: 0,
      autoResume: 24730, entryScript: 23975 } },
  '512': { start: 154, scene: 154, x: 1712, y: 440, chunks: [512], naturalCount: 1, sceneActor: true,
    requireVisible: true, waitForMap: true, out: 'snake-story-scene' },
  '516': { start: 152, scene: 174, x: 1632, y: 1664, chunks: [516], naturalCount: 38, sceneActor: true,
    requiredFrames: Array.from({ length: 38 }, (_, frame) => frame), out: 'dissolve-scene',
    event: { id: 2468, nativeScript: 0, state: 1, autoResume: 24974 } },
  '533': { start: 153, scene: 145, x: 960, y: 1056, chunks: [533], naturalCount: 1, sceneActor: true,
    waitForMap: true, requireVisible: true, requiredFrames: [9], requireSceneWave: true, out: 'red-walk-entry-scene',
    event: { id: 2475, nativeScript: 24766, autoResume: 24766 } },
  '533-exit': { start: 153, scene: 145, x: 960, y: 1056, chunks: [533], naturalCount: 1, sceneActor: true,
    waitForMap: true, requireVisible: true, requiredFrames: [9], requireSceneWave: true, out: 'red-walk-exit-scene',
    event: { id: 2475, nativeScript: 24766, autoResume: 24766 },
    exit: { scene: 150, id: 2397, nativeScript: 24802, resume: 24812, transitionAt: 24838,
      x: 1184, y: 272, redSprites: [532, 533, 534] } },
  '534': { start: 153, scene: 145, x: 960, y: 1056, chunks: [534], naturalCount: 1, sceneActor: true,
    requireVisible: true, waitForMap: true, requiredFrames: [12], requireSceneWave: true, out: 'red-snake-entry-scene',
    event: { id: 2475, nativeScript: 24766, autoResume: 24766 } },
  '563': { start: 247, scene: 247, x: 1072, y: 1768, chunks: [563], naturalCount: 1, out: 'disguise-scene',
    waitForMap: true, requireVisible: true, event: { id: 4351, nativeScript: 32603, resume: 32743, triggerMode: 1 } },
  '629': { start: 279, scene: 279, x: 1424, y: 1096, chunks: [629], naturalCount: 1, sceneActor: true,
    waitForMap: true, requireVisible: true, requiredFrames: [0], out: 'anu-treatment-scene',
    event: { id: 4743, nativeScript: 35214, resume: 35392, triggerMode: 1 } },
  '521': { start: 185, scene: 189, x: 272, y: 648, chunks: [521], naturalCount: 24,
    requiredFrames: Array.from({ length: 24 }, (_, frame) => frame), out: 'anu-rescue-scene', candidate: 'stage1-521-candidate/candidate-registration.json' },
  palace: { start: 279, scene: 279, x: 1424, y: 1096, chunks: [630, 631, 632], naturalCount: 18, out: 'palace-scene',
    candidate: 'stage1-palace-candidate/anchored-registration.json',
    event: { id: 4743, nativeScript: 35214, resume: 35317 } },
};
const scenario = scenarios[process.argv[2] || '538'];
assert(scenario);
const registered = process.argv[3] === '--registered';
assert(registered || scenario.candidate, 'This scenario requires --registered');
const folder = registered ? (process.argv[4] || 'qa/pc-remaster-stage1/registered/' + scenario.out)
  : 'qa/pc-remaster-stage1/' + scenario.out;
const candidatePath = 'resources/pal98-hd/actors/' + scenario.candidate;
const hdRoot = 'resources/pal98-hd/';
const readJson = async file => JSON.parse(await fs.readFile(file, 'utf8'));

async function readRegistrations(root) {
  const paths = ['manifest.json', ...(root.packs ?? [])];
  const packs = [root, ...await Promise.all(paths.slice(1).map(file => readJson(hdRoot + file)))];
  const entries = {};
  for (const [index, pack] of packs.entries()) {
    for (const [key, entry] of Object.entries(pack.assets)) {
      if (scenario.chunks.some(chunk => key.startsWith(`mgo:${chunk}:`))) {
        entries[key] = { manifest: paths[index], entry };
      }
    }
  }
  const images = [...new Set(Object.values(entries).flatMap(({ entry }) =>
    entry.displayPatch ? [entry.image, entry.displayPatch.image] : [entry.image]))];
  const hashes = await Promise.all(images.map(async image => [image,
    createHash('sha256').update(await fs.readFile(hdRoot + image)).digest('hex')]));
  return { entries, images: Object.fromEntries(hashes) };
}

async function createFixture() {
  const save = await fs.readFile('engine/qa-opening-save.rpg');
  save.writeUInt16LE(scenario.x - 160, 2);
  save.writeUInt16LE(scenario.y - 112, 4);
  save.writeUInt16LE(scenario.start, 8);
  if (!scenario.event) return save;
  const sss = await fs.readFile('resources/pal98-runtime/sss.mkf');
  const events = sss.subarray(sss.readUInt32LE(0), sss.readUInt32LE(4));
  const offset = (scenario.event.id - 1) * 32;
  const dest = save.length - events.length + offset;
  assert.deepEqual(save.subarray(dest, dest + 32), events.subarray(offset, offset + 32));
  assert.equal(save.readUInt16LE(dest + 8), scenario.event.nativeScript);
  // Set only the phase of the isolated local save. Point at the original
  // post-battle script or make the event visible as the preceding script does.
  if (scenario.event.resume) save.writeUInt16LE(scenario.event.resume, dest + 8);
  if (scenario.event.state) save.writeUInt16LE(scenario.event.state, dest + 12);
  if (scenario.event.triggerMode) save.writeUInt16LE(scenario.event.triggerMode, dest + 14);
  if (scenario.event.position) {
    save.writeUInt16LE(scenario.event.position[0], dest + 2);
    save.writeUInt16LE(scenario.event.position[1], dest + 4);
  }
  for (const { id, nativeScript, sprite, state } of scenario.event.precedingStates ?? []) {
    const offset = (id - 1) * 32;
    const at = save.length - events.length + offset;
    assert.deepEqual(save.subarray(at, at + 32), events.subarray(offset, offset + 32));
    assert.equal(save.readUInt16LE(at + 8), nativeScript);
    assert.equal(save.readUInt16LE(at + 16), sprite);
    save.writeUInt16LE(state, at + 12);
  }
  if (scenario.event.autoResume) {
    const scripts = sss.subarray(sss.readUInt32LE(16), sss.readUInt32LE(20));
    let setup = scenario.event.autoResume * 8;
    const instruction = offset => [0, 2, 4, 6].map(word => scripts.readUInt16LE(offset + word));
    if (scenario.event.beforeTransition) {
      assert.deepEqual(instruction(setup), scenario.event.beforeTransition);
      setup += 8;
    }
    if (scenario.event.entryScript) {
      assert.deepEqual(instruction(setup), [0x6d, scenario.scene, scenario.event.entryScript, 0]);
    }
    assert.deepEqual(instruction(setup + (scenario.event.entryScript ? 8 : 0)), [0x59, scenario.scene, 0, 0]);
    assert.equal(save.readUInt16LE(dest + 10), 0);
    // Run the chapter's original transition from an isolated prior-scene save.
    save.writeUInt16LE(scenario.event.autoResume, dest + 10);
  }
  if (scenario.exit) {
    const { id, nativeScript, resume, transitionAt, scene, x, y } = scenario.exit;
    const eventAt = (id - 1) * 32;
    const saveAt = save.length - events.length + eventAt;
    assert.deepEqual(save.subarray(saveAt, saveAt + 32), events.subarray(eventAt, eventAt + 32));
    assert.equal(save.readUInt16LE(saveAt + 8), nativeScript);
    const scriptsAt = sss.readUInt32LE(16);
    assert.deepEqual([0, 2, 4, 6].map(word => sss.readUInt16LE(scriptsAt + transitionAt * 8 + word)),
      [0x59, scene, 0, 0]);
    // Start the original post-guardian branch from a searchable fixture event.
    // The original red entrance, exit commands and destination entry still run.
    save.writeUInt16LE(x, saveAt + 2);
    save.writeUInt16LE(y, saveAt + 4);
    save.writeUInt16LE(resume, saveAt + 8);
  }
  return save;
}

async function main() {
  await fs.mkdir(folder, { recursive: true });
  const pack = await readJson(hdRoot + 'manifest.json');
  const provenance = registered ? await readRegistrations(pack) : null;
  const expectedAssets = registered ? Object.fromEntries(Object.entries(provenance.entries)
    .map(([key, { entry }]) => [key, entry])) : (await readJson(candidatePath)).assets;
  if (!registered) Object.assign(pack.assets, expectedAssets);
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1050 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    if (!registered) await page.route('**/resources/pal98-hd/manifest.json', route => route.fulfill({ json: pack }));
    await page.goto(`http://127.0.0.1:${port}/app/full-game.html?test=1`);
    await page.waitForFunction(() => window.palFullTest?.state().ready, {}, { timeout: 60000 });
    const save = await createFixture();
    await page.evaluate(bytes => Module.FS.writeFile('/data/1.rpg', new Uint8Array(bytes)), [...save]);
    if (registered) {
      const loadedAssets = await page.evaluate(keys => Object.fromEntries(keys.map(key =>
        [key, palFullTest.presenter.assets.frames.get(key)])), Object.keys(expectedAssets));
      assert.deepEqual(loadedAssets, expectedAssets, 'Browser must load the registered entries in pack order');
    }
    await page.evaluate(async ({ expectedAssets, expectedScene, chunks, registered, sceneActor, exit }) => {
      const { rgbaPixels, surfacePixels } = await import('/app/engine/graphics.mjs');
      const presenter = palFullTest.presenter;
      const present = presenter.present.bind(presenter);
      const drawEvent = presenter.draw.bind(presenter);
      const draw = presenter.assets.draw.bind(presenter.assets);
      const drawn = new Set();
      const trace = window.injuryTrace = { checks: 0, mismatches: 0, snapshotChecks: 0, snapshotMismatches: 0,
        frames: {}, changes: [], transitions: [], seenNative: {}, seenDraw: {}, mapPresented: false };
      let lastChange, lastPose, activeEvent;
      const screenHash = bitmap => {
        let hash = 2166136261;
        for (const value of bitmap.pixels) hash = Math.imul(hash ^ value, 16777619);
        return hash >>> 0;
      };
      presenter.draw = (state, event) => {
        activeEvent = event;
        try { return drawEvent(state, event); }
        finally { activeEvent = undefined; }
      };
      presenter.assets.draw = (ctx, archive, chunk, frame, ...args) => {
        const found = draw(ctx, archive, chunk, frame, ...args);
        const key = `mgo:${chunk}:${frame}`;
        if (found && activeEvent && archive === 'mgo' && chunks.includes(chunk) &&
            presenter.assets.frames.get(key)?.image === expectedAssets[key]?.image) {
          drawn.add(activeEvent);
        }
        return found;
      };
      presenter.present = packet => {
        const previous = Module._PAL_HD_ScreenHash() >>> 0;
        drawn.clear();
        present(packet);
        const snapshot = registered && packet.surfaces.findLast(surface => surface.id === packet.screen && !surface.initial);
        if (exit && packet.scene === exit.scene && presenter.latest === packet &&
            packet.events.some(event => event.op === 'map-end')) {
          const sprites = packet.events.filter(event =>
            event.op === 'rle' && event.archive === 'mgo' && event.surface === packet.screen).map(event => event.chunk);
          if (!sprites.length) return;
          const waves = packet.events.filter(event => event.op === 'scene-wave').length;
          const palette = snapshot?.palette ?? packet.palette ?? presenter.palette;
          const palettePeak = palette.reduce((peak, value, index) =>
            index % 4 === 3 ? peak : Math.max(peak, value), 0);
          trace.exit ??= { mapPackets: 0, visibleMapPackets: 0, waves: 0, redPackets: 0, paletteMatched: 0,
            nativeChecks: 0, nativeMismatches: 0, brightest: 0 };
          trace.exit.mapPackets++;
          trace.exit.waves += waves;
          if (sprites.some(sprite => exit.redSprites.includes(sprite))) trace.exit.redPackets++;
          if (snapshot?.depth === 8) {
            trace.exit.nativeChecks++;
            if (screenHash(surfacePixels(snapshot)) !== previous || (Module._PAL_HD_ScreenHash() >>> 0) !== previous) {
              trace.exit.nativeMismatches++;
            }
          }
          if (palettePeak > 0) {
            trace.exit.visibleMapPackets++;
            if (palette.every((value, index) => presenter.palette[index] === value)) trace.exit.paletteMatched++;
            if (palettePeak > trace.exit.brightest) {
              trace.exit.brightest = palettePeak;
              trace.exitImage = presenter.output.toDataURL();
            }
          }
        }
        if (packet.scene !== expectedScene) return;
        if (presenter.latest === packet && packet.events.some(event => event.op === 'map-end')) trace.mapPresented = true;
        trace.checks++;
        if ((Module._PAL_HD_ScreenHash() >>> 0) !== previous) trace.mismatches++;
        const bitmap = snapshot?.depth === 8 ? surfacePixels(snapshot) : null;
        if (bitmap) {
          trace.snapshotChecks++;
          if (screenHash(bitmap) !== previous) trace.snapshotMismatches++;
        }
        Module._PAL_HD_ReadState();
        const { x, y, direction, party, frame } = Module.palNativeState;
        const sprite = party[0]?.sprite;
        const change = [sprite, direction, x, y].join(':');
        if (lastChange !== change) {
          trace.changes.push({ sprite, direction, x, y, frame });
          lastChange = change;
        }
        if (!sceneActor && !chunks.includes(sprite)) return;
        for (const [eventIndex, pose] of packet.events.entries()) {
          if (pose.op !== 'rle' || pose.archive !== 'mgo') continue;
          const key = `mgo:${pose.chunk}:${pose.frame}`;
          trace.seenNative[key] = (trace.seenNative[key] || 0) + 1;
          if (drawn.has(pose)) trace.seenDraw[key] = (trace.seenDraw[key] || 0) + 1;
          const target = sceneActor ? chunks.includes(pose.chunk) : pose.chunk === sprite;
          if (!target || (registered && (pose.surface !== packet.screen || presenter.latest !== packet))) continue;
          if (registered && lastPose !== key) {
            trace.transitions.push({ key, packet: packet.frame, tick: packet.tick, eventIndex, drawn: drawn.has(pose) });
            lastPose = key;
          }
          if (!drawn.has(pose) || (trace.frames[key] && trace.frames[key].palettePeakRGB !== 0)) continue;
          const palette = snapshot?.palette ?? packet.palette ?? presenter.palette;
          if (registered && !bitmap) continue;
          const palettePeakRGB = registered ? palette.reduce((peak, value, index) =>
            index % 4 === 3 ? peak : Math.max(peak, value), 0) : undefined;
          if (trace.frames[key] && palettePeakRGB === 0) continue;
          trace.frames[key] = {
            x: pose.x, y: pose.y, width: pose.width, height: pose.height, frame,
            image: presenter.output.toDataURL()
          };
          if (registered) {
            const original = document.createElement('canvas');
            original.width = bitmap.width;
            original.height = bitmap.height;
            original.getContext('2d').putImageData(new ImageData(rgbaPixels(bitmap, palette), bitmap.width, bitmap.height), 0, 0);
            Object.assign(trace.frames[key], { packet: packet.frame, eventIndex, nativeScreenHash: previous, palettePeakRGB,
              original: original.toDataURL() });
          }
        }
      };
    }, { expectedAssets, expectedScene: scenario.scene, chunks: scenario.chunks, registered, sceneActor: scenario.sceneActor,
      exit: scenario.exit });
    const writeComparison = await enableStoryCompare(page, scenario.chunks, scenario.scene);
    const key = async (name, duration = 130, settle = 420) => {
      await page.keyboard.press(name, { delay: duration });
      await page.waitForTimeout(settle);
    };
    const readState = () => page.evaluate(() => {
      Module._PAL_HD_ReadState();
      const { x, y, scene, frame, party, inMainGame, enteringScene } = Module.palNativeState;
      return { x, y, scene, frame, party, inMainGame, enteringScene };
    });
    await page.locator('#start').click();
    await page.waitForFunction(() => palFullTest.presenter.coverage.has('fbp:4:0'), {}, { timeout: 60000 });
    await page.waitForTimeout(1000);
    await key('Enter');
    await page.waitForFunction(() => palFullTest.presenter.coverage.has('fbp:2:0'), {}, { timeout: 60000 });
    await page.waitForTimeout(3000);
    for (const name of ['ArrowDown', 'Enter', 'Enter']) await key(name);
    await page.waitForFunction(() => {
      Module._PAL_HD_ReadState();
      return Module.palNativeState.inMainGame;
    }, {}, { timeout: 60000 });
    const loaded = await readState();
    if (scenario.start !== scenario.scene) {
      for (let step = 0; step < 4 && (await readState()).scene === scenario.start; step++) {
        await key('ArrowLeft', 120);
      }
    }
    const entered = await readState();
    if (scenario.waitForMap) await page.waitForFunction(() => injuryTrace.mapPresented, null, { timeout: 30000 });
    const requiredKeys = registered ? (scenario.requiredFrames ?? []).map(frame => `mgo:${scenario.chunks[0]}:${frame}`) : [];
    for (let press = 0; press < 90 && (await readState()).scene === scenario.scene; press++) {
      await key('Enter');
      if (await page.evaluate(({ count, keys, requireVisible }) => Object.values(injuryTrace.frames)
        .filter(record => !requireVisible || record.palettePeakRGB > 0).length >= count &&
        keys.every(key => injuryTrace.frames[key] && (!requireVisible || injuryTrace.frames[key].palettePeakRGB > 0)),
      { count: scenario.naturalCount, keys: requiredKeys, requireVisible: scenario.requireVisible })) break;
    }
    if (scenario.exit) {
      for (let press = 0; press < 8 && (await readState()).scene === scenario.scene; press++) await key('Enter');
      await page.waitForFunction(() => injuryTrace.exit?.visibleMapPackets > 0, {}, { timeout: 60000 });
    }
    const trace = await page.evaluate(() => injuryTrace);
    if (trace.exitImage) {
      await fs.writeFile(path.join(folder, 'exit-scene.png'), Buffer.from(trace.exitImage.split(',')[1], 'base64'));
      delete trace.exitImage;
    }
    for (const [id, record] of Object.entries(trace.frames)) {
      const stem = id.replaceAll(':', '-');
      await fs.writeFile(path.join(folder, stem + '.png'), Buffer.from(record.image.split(',')[1], 'base64'));
      delete record.image;
      if (record.original) {
        await fs.writeFile(path.join(folder, stem + '-original.png'), Buffer.from(record.original.split(',')[1], 'base64'));
        delete record.original;
      }
    }
    await writeComparison();
    const presentation = await page.evaluate(() => palFullTest.state());
    const report = { mode: registered ? 'registered' : 'candidate', fixture: scenario, provenance,
      loaded, entered, final: await readState(), trace, errors, presentation };
    await fs.writeFile(path.join(folder, 'runtime.json'), JSON.stringify(report,null,2));
    console.log(JSON.stringify({ loaded, entered, final: report.final, frames: Object.keys(trace.frames), checks: trace.checks }));
    assert.equal(entered.scene, scenario.scene);
    assert(Object.keys(trace.frames).length >= scenario.naturalCount, 'Chapter event must actually draw its expected original frames');
    if (registered) {
      assert(trace.snapshotChecks > 0, 'No native screen snapshots were checked');
      assert.equal(trace.snapshotMismatches, 0);
      for (const key of requiredKeys) {
        const capture = trace.frames[key];
        assert(capture, `Missing registered frame ${key}`);
        if (scenario.requireVisible) assert(capture.palettePeakRGB > 0, `Registered frame ${key} appeared only in black scenes`);
      }
      if (scenario.requireVisible) assert(Object.values(trace.frames).filter(frame => frame.palettePeakRGB > 0).length >= scenario.naturalCount,
        'No visible capture of the target action');
      if (scenario.requireSceneWave) {
        assert(presentation.stats.sceneWaves > 0, 'Expected original scene wave packets');
        assert.equal(presentation.stats.sceneWaveFallbacks, 0);
      }
      if (scenario.exit) {
        assert.equal(trace.exit.redPackets, 0, 'No red sprite may be presented in the destination');
        assert.equal(trace.exit.waves, 0, 'No red-scene map wave may be presented in the destination');
        assert.equal(trace.exit.visibleMapPackets, trace.exit.paletteMatched, 'Destination uses the current native palette');
        assert(trace.exit.nativeChecks > 0, 'No destination native screen snapshots were checked');
        assert.equal(trace.exit.nativeMismatches, 0);
      }
    }
    assert.equal(trace.mismatches, 0);
    assert.equal(presentation.stats.overflows, 0);
    assert.deepEqual(presentation.errors, []);
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
