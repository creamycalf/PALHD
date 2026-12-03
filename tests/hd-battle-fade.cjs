const { chromium } = require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert = require('node:assert/strict');
(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    await page.goto('http://127.0.0.1:4176/app/engine/preview.html');
    const result = await page.evaluate(async () => {
      const { PALHDPresenter } = await import('/app/engine/presenter.mjs');
      const palette = new Uint8Array(1024);
      for (let i = 0; i < 256; i++) palette[i * 4 + 3] = 255;
      const r = new PALHDPresenter(document.createElement('canvas'), { palette, scale: 2 });
      const snapshot = (id, initial, values) => ({ id, initial, width: 2, height: 1, pitch: 2, depth: 8, pixels: Uint8Array.from(values) });
      r.make(snapshot(1, true, [1, 1]));
      r.make(snapshot(2, true, [2, 2]));
      const backup = r.surfaces.get(1), target = r.surfaces.get(2);
      backup.context.fillStyle = 'rgb(200 60 20)'; backup.context.fillRect(0, 0, 2, 1);
      target.context.fillStyle = 'rgb(20 100 60)'; target.context.fillRect(0, 0, 2, 1);
      r.battleFadeEvent(backup, { stage: 'start', target: 2 });
      r.battleFadeEvent(backup, { stage: 'step', target: 2, step: 35 });
      r.reconcile(backup, snapshot(1, false, [9, 10]));
      const middle = [...backup.context.getImageData(0, 0, 1, 1).data];
      const native = [...backup.native.pixels];
      r.battleFadeEvent(backup, { stage: 'step', target: 2, step: 71 });
      const end = [...backup.context.getImageData(0, 0, 1, 1).data];
      r.battleFadeEvent(backup, { stage: 'end', target: 2 });
      r.reconcile(backup, snapshot(1, false, [0, 0]));
      const fallback = [...backup.context.getImageData(0, 0, 1, 1).data];
      return { middle, end, native, fallback, ended: r.battleFade === null };
    });
    for (let i = 0; i < 3; i++) assert(Math.abs(result.middle[i] - [110, 80, 40][i]) <= 1);
    assert.deepEqual(result.end, [20, 100, 60, 255]);
    assert.deepEqual(result.native, [9, 10]);
    assert.deepEqual(result.fallback, [0, 0, 0, 255]);
    assert(result.ended);
    console.log('PASS HD fade retains smooth colors through native buffer updates and restores normal reconciliation afterward.');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });

