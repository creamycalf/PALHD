// Exercise the original item menus with a browser-local save and the QA battle entry.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require(process.env.PAL_PLAYWRIGHT ||
  'C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');

const port = process.env.PAL_TEST_PORT || 4176;
const out = process.argv[2];
const beforeFix = process.argv.includes('--before-fix');
const dense = process.argv.includes('--dense');
const items = [61, 153, 166];
if (dense) items.push(...Array.from({ length: 18 }, (_, index) => 180 + index), 72, 73, 74, 75);
assert(out, 'Pass an evidence directory');

async function fixture() {
  const save = await fs.readFile('engine/qa-opening-save.rpg');
  const sss = await fs.readFile('resources/pal98-runtime/sss.mkf');
  const eventBytes = sss.readUInt32LE(4) - sss.readUInt32LE(0);
  const inventoryOffset = save.length - eventBytes - 600 * 14 - 300 * 8 - 256 * 6;
  assert.equal(inventoryOffset, 1728, 'Expected Win95 save layout');
  save.fill(0, inventoryOffset, inventoryOffset + 256 * 6);
  for (const [index, id] of items.entries()) {
    save.writeUInt16LE(id, inventoryOffset + index * 6);
    save.writeUInt16LE(2, inventoryOffset + index * 6 + 2);
  }
  save.writeUInt16LE(12, 18); // Battlefield for the isolated battle.
  save.writeUInt16LE(999, 592); // Max HP, role 0.
  save.writeUInt16LE(150, 616); // Current HP, role 0, to exercise healing.
  save.writeUInt16LE(0, 676); // Empty hand, so equipping the sword consumes one from inventory.
  return save;
}

async function run() {
  await fs.mkdir(out, { recursive: true });
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1050 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.route('**/engine/dist/bridge/sdlpal.*', route => route.fulfill({
      path: path.resolve('engine/dist/qa', new URL(route.request().url()).pathname.split('/').pop()),
    }));
    await page.goto(`http://127.0.0.1:${port}/?test=1`);
    const wait = (fn, arg) => page.waitForFunction(fn, arg, { timeout: 60000 });
    const press = async key => { await page.keyboard.press(key, { delay: 110 }); await page.waitForTimeout(250); };
    await wait(() => window.palFullTest?.state().ready);
    await page.evaluate(bytes => Module.FS.writeFile('/data/1.rpg', new Uint8Array(bytes)), [...await fixture()]);
    await page.locator('#start').click();
    await wait(() => palFullTest.presenter.coverage.has('fbp:4:0'));
    await page.waitForTimeout(1000);
    await press('Enter');
    await wait(() => palFullTest.presenter.coverage.has('fbp:2:0'));
    await page.waitForTimeout(3000);
    for (const key of ['ArrowDown', 'Enter', 'Enter']) await press(key);
    await wait(() => {
      Module._PAL_HD_ReadState();
      const state = Module.palNativeState;
      return state.scene === 2 && state.inMainGame && !state.enteringScene && state.frame > 1;
    });
    await page.evaluate(async () => {
      const { rgbaPixels, surfacePixels } = await import('/app/engine/graphics.mjs');
      const presenter = palFullTest.presenter;
      const present = presenter.present.bind(presenter);
      const draw = presenter.assets.draw.bind(presenter.assets);
      let drawn;
      window.itemTrace = { last: null, sequence: 0 };
      presenter.assets.draw = (ctx, archive, chunk, frame, ...args) => {
        const found = draw(ctx, archive, chunk, frame, ...args);
        if (found && archive === 'ball') drawn?.add(chunk);
        return found;
      };
      presenter.present = packet => {
        drawn = new Set();
        present(packet);
        const events = packet.events.filter(event => event.surface === packet.screen);
        const icons = events.filter(event => event.archive === 'ball' && !event.shadow);
        const snapshot = packet.surfaces.findLast(surface => surface.id === packet.screen && !surface.initial);
        if (!icons.length || snapshot?.depth !== 8) return;
        const bitmap = surfacePixels(snapshot);
        const canvas = Object.assign(document.createElement('canvas'), { width: bitmap.width, height: bitmap.height });
        canvas.getContext('2d').putImageData(new ImageData(rgbaPixels(bitmap,
          snapshot.palette ?? packet.palette ?? presenter.palette), bitmap.width, bitmap.height), 0, 0);
        const bounds = ({ x, y, width, height, chunk, frame }) => ({ x, y, width, height, chunk, frame });
        itemTrace.last = {
          packet: ++itemTrace.sequence, inBattle: packet.inBattle, icons: icons.map(bounds), drawn: [...drawn],
          hud: events.filter(event => event.archive === 'data' && event.chunk === 9 &&
            (event.frame === 18 || (event.frame >= 48 && event.frame < 54))).map(bounds),
          description: events.filter(event => event.op === 'glyph' && event.color === 0x3c && event.y >= 90).map(bounds),
          native: canvas.toDataURL(), hd: presenter.output.toDataURL(),
        };
      };
    });
    const state = () => page.evaluate(() => { Module._PAL_HD_ReadState(); return Module.palNativeState; });
    const count = (id, amount) => wait(([key, target]) => {
      Module._PAL_HD_ReadState();
      return Module.palNativeState.inventory.find(item => item.id === key)?.amount === target;
    }, [id, amount]);
    async function capture(label, icon, battle) {
      await wait(([target, isBattle]) => itemTrace.last?.inBattle === isBattle &&
        itemTrace.last.drawn.includes(target) && itemTrace.last.icons.some(event => event.chunk === target), [icon, battle]);
      const { native, hd, ...evidence } = await page.evaluate(() => itemTrace.last);
      for (const [kind, url] of Object.entries({ native, hd })) {
        await fs.writeFile(path.join(out, `${label}-${kind}.png`), Buffer.from(url.split(',')[1], 'base64'));
      }
      return evidence;
    }

    const initial = await state();
    assert.deepEqual(initial.inventory.map(item => [item.id, item.amount]), items.map(id => [id, 2]));
    await press('e');
    const use = await capture('use', 197, false);
    await press('Enter');
    await press('Enter');
    await count(61, 1);
    const healed = await state();
    assert(healed.party[0].hp > initial.party[0].hp);
    await press('Escape');
    await press('Escape');

    await press('w');
    await press('ArrowRight');
    await press('ArrowRight');
    const equip = await capture('equip', 56, false);
    await press('Enter');
    await press('Enter');
    await count(166, 1);
    await press('Escape');
    await press('Escape');

    assert.equal(await page.evaluate(() => Module._PAL_HD_QA_QueueBattle(38)), 1);
    await wait(() => { Module._PAL_HD_ReadState(); return Module.palNativeState.inBattle; });
    let battleUse;
    if (dense) {
      for (let retry = 0; retry < 20; retry++) {
        if (await page.evaluate(() => itemTrace.last?.inBattle)) break;
        await press('e');
      }
      await press('Home');
      await capture('battle-use-start', 197, true);
      await press('PageDown');
      battleUse = await capture('battle-use-3-lines', 214, true);
      assert.equal(new Set(battleUse.description.map(glyph => glyph.y)).size, 3);
      assert(battleUse.description.every(glyph => glyph.y + glyph.height + 1 <=
        Math.min(...battleUse.hud.map(event => event.y))));
      await press('PageUp');
      await capture('battle-use-page-up', 197, true);
      await press('Escape');
      await page.evaluate(() => { itemTrace.last = null; });
    }
    for (let retry = 0; retry < 20; retry++) {
      if (await page.evaluate(() => itemTrace.last?.inBattle)) break;
      await press('w');
    }
    await press('Home');
    await press('ArrowRight');
    await press('ArrowRight');
    const thrown = await capture('throw', 56, true);
    const lines = [...new Set(thrown.description.map(glyph => glyph.y))];
    const report = { use, equip, battleUse, throw: thrown, initial: initial.inventory, healed: healed.party[0].hp, lines, errors };
    await fs.writeFile(path.join(out, 'report.json'), JSON.stringify(report, null, 2) + '\n');
    assert(lines.length >= 2, 'Wooden sword must show both description lines');
    assert(thrown.hud.length >= 2, 'Battle HUD and face must share the captured frame');
    const hudTop = Math.min(...thrown.hud.map(event => event.y));
    const overlaps = thrown.description.some(glyph => glyph.y + glyph.height + 1 > hudTop);
    assert.equal(overlaps, beforeFix, 'Description must clear the top of the party HUD after the fix');
    await press('Enter');
    assert.equal((await state()).inventory.find(item => item.id === 166)?.amount, 1,
      'Choosing the sword must not consume it before target confirmation');
    await press('Enter');
    await wait(() => { Module._PAL_HD_ReadState();
      return !Module.palNativeState.inventory.some(item => item.id === 166 && item.amount > 0); });
    assert.deepEqual(errors, []);
    report.afterThrow = (await state()).inventory;
    await fs.writeFile(path.join(out, 'report.json'), JSON.stringify(report, null, 2) + '\n');
    console.log(`PASS use, equip and throw. Description Y: ${lines.join(', ')}. HUD starts at ${hudTop}.`);
  } finally {
    await browser.close();
  }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
