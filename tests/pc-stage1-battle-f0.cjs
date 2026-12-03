// Isolated browser battle playback. The original engine selects every pose.
// The candidate manifest overrides F0 only in this browser context.
const {chromium} = require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs = require('node:fs/promises');
const path = require('node:path');
const crypto = require('node:crypto');
const assert = require('node:assert/strict');

const port = Number(process.env.PAL_TEST_PORT || 4187);
const output = process.env.PAL_F0_QA_DIR || 'qa/pc-remaster-stage1/battle-f0';
const candidateDir = 'resources/pal98-hd/battle-party/stage1-f0';
const scenarios = {
  attack: { hp: 9999, maxHP: 9999, spell: 345, keys: ['Enter', 'Enter'], expected: [0, 7, 8, 9] },
  magic: { hp: 9999, maxHP: 9999, spell: 345, keys: ['ArrowLeft', 'Enter', 'Enter', 'Enter'], expected: [0, 5, 6] },
  steal: { hp: 9999, maxHP: 9999, spell: 377, keys: ['ArrowLeft', 'Enter', 'Enter', 'Enter'], expected: [0, 10] },
  guard: { hp: 9999, maxHP: 9999, spell: 345, keys: ['d'], expected: [0, 3, 4] },
  defeat: { hp: 1, maxHP: 9999, spell: 345, keys: ['d'], expected: [1, 2] }
};

async function play(browser, candidate, pack, name, scenario) {
  const page = await browser.newPage({viewport: {width: 1440, height: 1050}});
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  try {
    await page.route('**/engine/dist/bridge/sdlpal.*', route =>
      route.fulfill({path: path.resolve('engine/dist/qa', new URL(route.request().url()).pathname.split('/').pop())})
    );
    await page.route('**/pal98-hd/battle-party/manifest.json', route => route.fulfill({json: pack}));
    await page.goto('http://127.0.0.1:'+port+'/app/full-game.html?test=1');
    await page.waitForFunction(() => window.palFullTest?.state().ready, {}, {timeout: 60000});
    const save = await fs.readFile('engine/qa-opening-save.rpg');
    save.writeUInt16LE(12, 18);
    // PLAYERROLES at 508: maxHP array 7, HP array 9.
    save.writeUInt16LE(scenario.maxHP, 592);
    save.writeUInt16LE(scenario.hp, 616);
    await page.evaluate(bytes => Module.FS.writeFile('/data/1.rpg', new Uint8Array(bytes)), [...save]);
    const key = async k => {
      await page.keyboard.press(k, {delay: 130});
      await page.waitForTimeout(410);
    };
    await page.locator('#start').click();
    await page.waitForFunction(() => palFullTest.presenter.coverage.has('fbp:4:0'), {}, {timeout: 60000});
    await page.waitForTimeout(1000);
    await key('Enter');
    await page.waitForFunction(() => palFullTest.presenter.coverage.has('fbp:2:0'), {}, {timeout: 60000});
    await page.waitForTimeout(3000);
    for (const k of ['ArrowDown', 'Enter', 'Enter']) await key(k);
    await page.waitForFunction(() => {
      Module._PAL_HD_ReadState();
      const s = Module.palNativeState;
      return s.scene === 2 && s.inMainGame && !s.enteringScene && s.frame > 1;
    }, {}, {timeout: 60000});
    const ready = await page.evaluate(({spell, candidateAssets}) => {
      window.f0Trace = {checks: 0, mismatch: 0, shots: {}, poses: []};
      const presenter = palFullTest.presenter;
      const render = presenter.present.bind(presenter);
      const assets = presenter.assets;
      const assetDraw = assets.draw.bind(assets);
      window.f0Rendered = new Set();
      assets.draw = (ctx, archive, chunk, frame, ...args) => {
        const drawn = assetDraw(ctx, archive, chunk, frame, ...args);
        if (drawn && archive === 'f' && chunk === 0 && assets.frames.get('f:0:'+frame)?.image === candidateAssets['f:0:'+frame]?.image) {
          f0Rendered.add(frame);
        }
        return drawn;
      };
      presenter.present = packet => {
        const hash = Module._PAL_HD_ScreenHash();
        f0Rendered.clear();
        render(packet);
        if (!packet.inBattle) return;
        f0Trace.checks++;
        if (hash !== Module._PAL_HD_ScreenHash()) f0Trace.mismatch++;
        const poses = packet.events.filter(e => e.archive === 'f' && e.chunk === 0 && !e.shadow)
          .map(e => ({frame: e.frame, x: e.x, y: e.y, width: e.width, height: e.height}));
        if (poses.length) f0Trace.poses.push({engineFrame: packet.frame, poses});
        for (const pose of poses) {
          if (!f0Rendered.has(pose.frame) || f0Trace.shots[pose.frame]) continue;
          const screen = packet.surfaces.findLast(s => s.id === packet.screen && !s.initial);
          if (!screen || screen.depth !== 8) continue;
          const native = document.createElement('canvas');
          native.width = screen.width;
          native.height = screen.height;
          const rgba = new Uint8ClampedArray(screen.width * screen.height * 4);
          const palette = screen.palette ?? packet.palette ?? presenter.palette;
          const stride = palette.length >= 1024 ? 4 : 3;
          for (let y = 0; y < screen.height; y++) {
            for (let x = 0; x < screen.width; x++) {
              const source = screen.pixels[y * screen.pitch + x] * stride;
              const at = (y * screen.width + x) * 4;
              rgba.set([palette[source], palette[source+1], palette[source+2], 255], at);
            }
          }
          native.getContext('2d').putImageData(new ImageData(rgba, screen.width, screen.height), 0, 0);
          f0Trace.shots[pose.frame] = {original: native.toDataURL(), hd: presenter.output.toDataURL(), pose};
        }
      };
      return Module._PAL_HD_QA_PrepareMagic(spell, 6) && Module._PAL_HD_QA_QueueBattle(1);
    }, {spell: scenario.spell, candidateAssets: candidate.assets});
    assert.equal(ready, 1);
    await page.waitForFunction(() => palFullTest.state().inBattle, {}, {timeout: 30000});
    await page.waitForTimeout(1800);
    for (const k of scenario.keys) await key(k);
    const until = Date.now() + 18000;
    while (Date.now() < until) {
      const {seen, active} = await page.evaluate(() => ({
        seen: Object.keys(f0Trace.shots).map(Number), active: palFullTest.state().inBattle
      }));
      if (!active || scenario.expected.every(frame => seen.includes(frame))) break;
      if (name === 'defeat' || name === 'guard') await key('d');
      else await page.waitForTimeout(400);
    }
    const data = await page.evaluate(() => ({...f0Trace, presentation: palFullTest.state()}));
    const observed = Object.keys(data.shots).map(Number);
    const sightings = {};
    for (const [frame, shot] of Object.entries(data.shots)) {
      sightings[frame] = shot.pose;
      for (const mode of ['original','hd']) {
        await fs.writeFile(path.join(output, name+'-'+frame+'-'+mode+'.png'), Buffer.from(shot[mode].split(',')[1], 'base64'));
      }
    }
    delete data.shots;
    return {name, scenario, observed, sightings, missingScenarioFrames: scenario.expected.filter(f => !observed.includes(f)), ...data, errors};
  } finally {
    await page.close();
  }
}

(async () => {
  await fs.mkdir(output, {recursive:true});
  const candidateBytes = await fs.readFile(path.join(candidateDir, 'candidate-registration.json'));
  const candidate = JSON.parse(candidateBytes);
  const pack = JSON.parse(await fs.readFile('resources/pal98-hd/battle-party/manifest.json','utf8'));
  Object.assign(pack.assets, candidate.assets);
  const browser = await chromium.launch({headless:true});
  try {
    const results = [];
    const selected = process.argv[2] ? process.argv[2].split(',') : Object.keys(scenarios);
    for (const name of selected) {
      results.push(await play(browser, candidate, pack, name, scenarios[name]));
      console.log(name, results.at(-1).observed, results.at(-1).checks);
    }
    const observed = [...new Set(results.flatMap(r => r.observed))].sort((a,b) => a-b);
    const missing = Array.from({length:11}, (_,i) => i).filter(f => !observed.includes(f));
    const report = {
      candidateSHA256: crypto.createHash('sha256').update(candidateBytes).digest('hex'),
      candidateProvenance: candidate.provenance,
      scope: 'Isolated original engine battle playback with a QA-started original enemy team, temporary HP/spell fixture and per-browser F0 manifest override.',
      observed, missing, results
    };
    await fs.writeFile(path.join(output, 'runtime.json'),JSON.stringify(report,null,2));
    assert(results.every(r => r.checks > 0 && r.mismatch === 0 && !r.errors.length && r.presentation.stats.overflows === 0));
    if (!process.argv[2]) assert.deepEqual(missing, [], 'Missing dynamic F0 candidate frames');
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error); process.exitCode = 1});
