const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const {chromium} = require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');

async function main() {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    const port = process.env.PAL_TEST_PORT || '4187';
    await page.goto(`http://127.0.0.1:${port}/app/full-game.html?test=1`);
    await page.waitForFunction(() => window.palFullTest?.state().ready, {}, {timeout: 60000});
    const result = await page.evaluate(async () => {
      const assets = palFullTest.presenter.assets;
      const canvas = document.createElement('canvas');
      canvas.width = 12 * 96;
      canvas.height = 3 * 224;
      const context = canvas.getContext('2d', {willReadFrequently: true});
      context.scale(4, 4);
      const frames = [];
      for (const [row, group] of [2, 531, 532].entries()) {
        await assets.preloadChunk('mgo', group);
        for (let frame = 0; frame < 12; frame++) {
          const x = frame * 24;
          const y = row * 56;
          const asset = assets.frames.get(`mgo:${group}:${frame}`);
          const rendered = assets.draw(context, 'mgo', group, frame, x, y, ...asset.logicalSize);
          const data = context.getImageData(x * 4, y * 4, 88, 208).data;
          const channels = [0, 0, 0];
          let opaquePixels = 0;
          for (let i = 0; i < data.length; i += 4) {
            if (data[i + 3] < 128) continue;
            opaquePixels++;
            for (let k = 0; k < channels.length; k++) channels[k] += data[i + k];
          }
          frames.push({group, frame, rendered, opaquePixels, rgb: channels.map(sum => Math.round(sum / opaquePixels))});
        }
      }
      return {frames, failed: [...assets.failed], image: canvas.toDataURL()};
    });
    assert.deepEqual(result.failed, []);
    for (const {frame, group, rendered, opaquePixels, rgb: [r, , b]} of result.frames) {
      assert(rendered && opaquePixels > 0, `missing MGO${group}:${frame}`);
      if (group === 531) assert(b > r, `MGO531:${frame} must draw blue`);
      if (group === 532) {
        assert(r > b, `MGO532:${frame} must draw red`);
        assert.equal(opaquePixels, result.frames[12 + frame].opaquePixels, `MGO532:${frame} changed coverage`);
      }
    }
    const folder = process.env.PAL_TINT_TRACE_DIR || 'qa/pc-remaster-stage1/story-catalog';
    await fs.mkdir(folder, { recursive: true });
    await fs.writeFile(`${folder}/531-532-production-draw.png`, Buffer.from(result.image.split(',')[1], 'base64'));
    delete result.image;
    await fs.writeFile(`${folder}/531-532-production-draw.json`, JSON.stringify(result, null, 2));
    console.log('36 production draw calls passed, including all 24 tinted frames.');
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
