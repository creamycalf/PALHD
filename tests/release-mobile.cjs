const {chromium} = require('C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');

const base = process.env.PAL_TEST_BASE_URL || 'http://127.0.0.1:4176';
const controls = '.touch-controls button';

async function checkLayout(page, label) {
  const layout = await page.evaluate(selector => {
    const box = element => element.getBoundingClientRect().toJSON();
    return {
      width: innerWidth,
      height: innerHeight,
      scrollWidth: document.documentElement.scrollWidth,
      stage: box(document.getElementById('stage')),
      buttons: [...document.querySelectorAll(selector)].map(element => ({key: element.dataset.key, ...box(element)}))
    };
  }, controls);
  const {width, height, stage, buttons, scrollWidth} = layout;
  assert.equal(scrollWidth, width, `${label}: horizontal page overflow`);
  assert(Math.abs(stage.width - 1.6 * stage.height) < 2, `${label}: viewport aspect ratio changed`);
  for (const box of [stage, ...buttons]) {
    assert(box.left >= -1 && box.top >= -1 && box.right <= width + 1 && box.bottom <= height + 1,
      `${label}: ${box.key || 'stage'} outside first screen (${JSON.stringify(box)})`);
  }
  for (const button of buttons) {
    assert(button.width >= 44 && button.height >= 44, `${label}: ${button.key} touch target is too small`);
    assert(button.right <= stage.left + 1 || button.left >= stage.right - 1 || button.top >= stage.bottom - 1,
      `${label}: ${button.key} covers the game viewport`);
  }
  return {label, ...layout};
}

async function openSettings(page) {
  await page.locator('#settings-toggle').tap();
  const panel = await page.locator('#settings').evaluate(element => {
    const {top, bottom, left, right} = element.getBoundingClientRect();
    return {top, bottom, left, right, width: innerWidth, height: innerHeight, scrolls: element.scrollHeight > element.clientHeight};
  });
  assert(panel.top >= 0 && panel.bottom <= panel.height && panel.left >= 0 && panel.right <= panel.width, JSON.stringify(panel));
  assert(await page.locator('.touch-controls').evaluate(element => element.inert));
  return panel;
}

(async () => {
  const browser = await chromium.launch({headless: true});
  const reports = [];
  try {
    const page = await browser.newPage({viewport: {width: 360, height: 480}, hasTouch: true, isMobile: true, deviceScaleFactor: 1});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(`${base}/?test=1`);
    await page.waitForFunction(() => window.palFullTest?.state().ready, null, {timeout: 90000});

    reports.push(await checkLayout(page, 'phone-portrait'));
    assert((await openSettings(page)).scrolls, 'short portrait settings should scroll inside the panel');
    await page.locator('#display-size').selectOption('large');
    await page.locator('#settings-close').tap();
    assert.equal(await page.evaluate(() => scrollY), 0, 'settings should not scroll the page');
    await page.locator('#start').tap();
    await page.waitForFunction(() => window.palFullTest.state().frame > 1);

    // Hold a real touch gesture while resizing the device viewport.
    const cdp = await page.context().newCDPSession(page);
    await page.evaluate(() => {
      window.touchEvents = [];
      for (const type of ['keydown', 'keyup']) {
        document.getElementById('canvas').addEventListener(type, event => window.touchEvents.push([type, event.key]));
      }
    });
    const {x, y, width, height} = await page.locator('[data-key=ArrowUp]').boundingBox();
    await cdp.send('Input.dispatchTouchEvent', {type: 'touchStart', touchPoints: [{x: x + width / 2, y: y + height / 2}]});
    await page.waitForFunction(() => window.touchEvents.some(([type, key]) => type === 'keydown' && key === 'ArrowUp'));
    await page.setViewportSize({width: 568, height: 320});
    await page.waitForFunction(() => window.touchEvents.some(([type, key]) => type === 'keyup' && key === 'ArrowUp'));
    assert.deepEqual(await page.evaluate(() => window.touchEvents), [['keydown', 'ArrowUp'], ['keyup', 'ArrowUp']]);
    await cdp.send('Input.dispatchTouchEvent', {type: 'touchEnd', touchPoints: []});
    reports.push(await checkLayout(page, 'compact-phone-landscape-large'));

    await openSettings(page);
    await page.evaluate(() => window.palHostBack());
    assert(await page.locator('#settings').isHidden());
    assert.deepEqual(await page.evaluate(() => window.touchEvents), [['keydown', 'ArrowUp'], ['keyup', 'ArrowUp']], 'host Back in settings must not dispatch a game key');

    await page.setViewportSize({width: 1280, height: 800});
    const tabletLarge = await checkLayout(page, 'tablet-landscape-large');
    reports.push(tabletLarge);
    await openSettings(page);
    await page.locator('#display-size').selectOption('fit');
    await page.locator('#settings-close').tap();
    const tabletFit = await checkLayout(page, 'tablet-landscape-fit');
    assert(tabletLarge.stage.width > tabletFit.stage.width, 'large mode should use more vertical space');
    reports.push(tabletFit);
    await page.setViewportSize({width: 800, height: 1280});
    reports.push(await checkLayout(page, 'tablet-portrait'));

    // Exercise the same calculations with nonzero display cutout and gesture insets.
    const insets = await page.addStyleTag({content: 'body {--safe-left: 32px; --safe-right: 24px; --safe-top: 16px; --safe-bottom: 24px}'});
    await page.setViewportSize({width: 844, height: 390});
    const insetLayout = await checkLayout(page, 'phone-landscape-with-insets');
    for (const box of [insetLayout.stage, ...insetLayout.buttons]) {
      assert(box.left >= 32 && box.right <= 820 && box.top >= 16 && box.bottom <= 366);
    }
    reports.push(insetLayout);
    await insets.evaluate(element => element.remove());
    await page.locator('[data-key=Enter]').tap();
    await page.waitForFunction(() => window.touchEvents.some(([type, key]) => type === 'keyup' && key === 'Enter'));
    assert.deepEqual(errors, []);
    await fs.writeFile('qa/release-mobile-report.json', JSON.stringify({layouts: reports, rotationReleasedTouch: true, settingsBackClosedPanel: true}, null, 2) + '\n');
    console.log('PASS six touch layouts, landscape insets, settings scrolling and Back, rotation release and confirm tap.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
