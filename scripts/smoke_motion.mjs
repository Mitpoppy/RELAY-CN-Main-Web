import assert from 'node:assert/strict';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { preview } from 'vite';

const modulePath = process.env.PLAYWRIGHT_MODULE
  ? pathToFileURL(resolve(process.env.PLAYWRIGHT_MODULE)).href
  : 'playwright';
const { chromium } = await import(modulePath);
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const server = await preview({ root, preview: { host: '127.0.0.1', port: 0 } });
const base = `http://127.0.0.1:${server.httpServer.address().port}`;
let browser;
let checks = 0;

async function ready(page) {
  await page.goto(base, { waitUntil: 'networkidle' });
  await page.locator('.provider-ticker img').evaluateAll(images =>
    Promise.all(images.map(image => { image.loading = 'eager'; return image.decode(); })),
  );
}

async function assertCanvasIdle(page, reason) {
  await page.waitForTimeout(180);
  const before = await page.evaluate(() => window.globeDraws);
  await page.waitForTimeout(350);
  assert.equal(await page.evaluate(() => window.globeDraws), before, reason);
}

try {
  browser = await chromium.launch();
  // 样式先切换到窄屏、媒体查询通知晚于用户点击时，点击仍应有效。
  const delayed = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  await delayed.addInitScript(() => {
    const match = window.matchMedia.bind(window);
    window.matchMedia = query => {
      const media = match(query);
      if (query.includes('max-width')) {
        const add = media.addEventListener.bind(media);
        media.addEventListener = (type, callback) => add(type, () => { window.notifyBreakpoint = callback; });
      }
      return media;
    };
  });
  await ready(delayed);
  await delayed.setViewportSize({ width: 844, height: 300 });
  await delayed.waitForFunction(() => typeof window.notifyBreakpoint === 'function');
  const delayedMenu = delayed.locator('button[aria-controls="header-nav"]');
  await delayedMenu.click();
  assert.equal(await delayedMenu.getAttribute('aria-expanded'), 'true');
  await delayed.evaluate(() => window.notifyBreakpoint());
  assert.equal(await delayedMenu.getAttribute('aria-expanded'), 'true', 'Late breakpoint closed the menu');
  await delayed.locator('#header-nav a[href="/About"]').click();
  await delayed.waitForURL(`${base}/About`);
  await delayed.close();
  checks++;

  // 浏览器没有媒体查询或只有旧监听接口时，首页、菜单和地球仍应可用。
  for (const mode of ['missing', 'legacy']) {
    const page = await browser.newPage({ viewport: { width: 375, height: 812 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('console', message => {
      if (message.type() === 'error') errors.push(message.text());
    });
    await page.addInitScript(mode => {
      if (mode === 'missing') {
        window.matchMedia = undefined;
        return;
      }
      const match = window.matchMedia.bind(window);
      window.matchMedia = query => {
        const media = match(query);
        return {
          get matches() { return media.matches; },
          addListener: media.addListener.bind(media),
          removeListener: media.removeListener.bind(media),
        };
      };
    }, mode);
    await ready(page);
    assert.deepEqual(errors, []);
    const menu = page.locator('button[aria-controls="header-nav"]');
    const panel = page.locator('#header-nav');
    assert(await panel.evaluate(node => node.inert));
    await menu.click();
    await page.setViewportSize({ width: 812, height: 375 });
    await page.locator('#header-nav a[href="/About"]').focus();
    assert.equal(await menu.getAttribute('aria-expanded'), 'true');
    await page.setViewportSize({ width: 1024, height: 768 });
    await page.locator('button[aria-controls="header-nav"][aria-expanded="false"]').waitFor({ state: 'attached' });
    assert.equal(await panel.evaluate(node => node.inert), false);
    if (mode === 'legacy') {
      assert(await page.locator('.reveal-pending').count() > 0);
      await page.emulateMedia({ reducedMotion: 'reduce' });
    }
    await page.waitForFunction(() => !document.querySelector('.reveal-pending, .reveal-in'));
    const canvas = page.locator('.globe-canvas');
    await canvas.scrollIntoViewIfNeeded();
    await page.waitForFunction(() => {
      const node = document.querySelector('.globe-canvas');
      // 跨断点后先等画布同步新尺寸，避免把分辨率变化当成自转。
      const holder = node.parentElement;
      return node.width === Math.min(holder.clientWidth, holder.clientHeight)
        && node.getContext('2d').getImageData(node.width / 2, node.height / 2, 1, 1).data[3] > 0;
    });
    const before = await canvas.evaluate(node => node.toDataURL());
    await page.waitForTimeout(350);
    assert(await canvas.evaluate((node, image) => node.toDataURL() === image, before), 'Static globe kept rotating');
    const box = await canvas.boundingBox();
    await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
    await page.mouse.down();
    await page.mouse.move(box.x + box.width / 2 + 80, box.y + box.height / 2);
    await page.mouse.up();
    await page.waitForFunction(value => document.querySelector('.globe-canvas').toDataURL() !== value, before);
    await page.locator('#header-nav a[href="/About"]').click();
    await page.waitForURL(`${base}/About`);
    assert.deepEqual(errors, []);
    await page.close();
    checks++;
  }

  // 观察逐字呈现期间的实际几何位置，覆盖英文换行和减少动态下的品牌打字。
  for (const viewport of [{ width: 390, height: 844 }, { width: 667, height: 280 }]) {
    for (const reducedMotion of ['reduce', 'no-preference']) {
      const context = await browser.newContext({
        viewport, reducedMotion,
        storageState: { cookies: [], origins: [{ origin: base, localStorage: [{ name: 'relay-cn-locale', value: 'en' }] }] },
      });
      await context.addInitScript(() => {
        window.typingSamples = [];
        const observer = new MutationObserver(() => {
          const text = document.querySelector('.typing-text');
          const actions = document.querySelector('.hero-actions');
          if (text && actions) {
            // offsetTop 排除整块首屏入场的 translate，单独捕获文字换行造成的重排。
            window.typingSamples.push({ text: text.textContent.trim(), top: actions.offsetTop });
          }
        });
        observer.observe(document, { subtree: true, childList: true, characterData: true });
      });
      const page = await context.newPage();
      await ready(page);
      await page.waitForFunction(() =>
        document.querySelector('.typing-text').textContent.trim() === document.querySelector('.typing-reserve').textContent.trim(),
      );
      const samples = await page.evaluate(() => window.typingSamples);
      assert(samples.some(item => item.text.length === 0), 'Typing must include the initial empty frame');
      assert(new Set(samples.map(item => item.text)).size > 3, 'Typing must progress through multiple visible values');
      const positions = [...new Set(samples.map(item => item.top))];
      assert(Math.max(...positions) - Math.min(...positions) < 1,
        `CTA moved during typing at ${viewport.width}/${reducedMotion}: ${positions.join(', ')}`);
      await context.close();
      checks++;
    }
  }

  const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await ready(page);
  const menu = page.locator('button[aria-controls="header-nav"]');
  await menu.click();
  await page.locator('#header-nav a[href="/"]').focus();
  await page.keyboard.press('Escape');
  assert(await menu.evaluate(node => node === document.activeElement), 'Escape must restore the menu button');
  await page.keyboard.press('Tab');
  assert(await page.locator('.hero-actions a').first().evaluate(node => node === document.activeElement), 'Tab must reach the first hero action');

  // 跨断点只恢复即将隐藏的焦点，仍可见的顶级链接保持原位。
  const resources = page.locator('button[aria-controls="header-nav-dropdown-0"]');
  await menu.focus();
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.locator('#header-nav a[href="/"]:focus').waitFor();
  await resources.click();
  await page.locator('#header-nav a[href="/Tos"]').focus();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.locator('button[aria-controls="header-nav"]:focus').waitFor();
  await menu.click();
  await resources.click();
  await page.locator('#header-nav a[href="/Tos"]').focus();
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.locator('button[aria-controls="header-nav-dropdown-0"]:focus').waitFor();
  await page.setViewportSize({ width: 390, height: 844 });
  await menu.click();
  await page.locator('#header-nav a[href="/About"]').focus();
  await page.setViewportSize({ width: 1440, height: 900 });
  // 顶级链接在两种布局中都能保持焦点。等桌面断点确实收起菜单，
  // 否则浏览器可能把连续两次改宽合并，下一次点击反而关掉已打开的菜单。
  await page.locator('button[aria-controls="header-nav"][aria-expanded="false"]').waitFor({ state: 'attached' });
  await page.locator('#header-nav a[href="/About"]:focus').waitFor();

  await page.setViewportSize({ width: 844, height: 300 });
  await page.locator('button[aria-controls="header-nav"]:focus').waitFor();
  await menu.click();
  await page.locator('button[aria-controls="header-nav-dropdown-0"]').click();
  await page.locator('#header-nav a[href="https://dash.rw.der.kim"]').scrollIntoViewIfNeeded();
  assert(await page.locator('#header-nav').evaluate(node => node.scrollTop > 0));
  await page.keyboard.press('Escape');
  await menu.click();
  assert.equal(await page.locator('#header-nav').evaluate(node => node.scrollTop), 0, 'Reopened navigation retained scroll');
  await page.keyboard.press('Escape');

  // 焦点进入 pending/playing 元素时必须同步显示，包括带入场指令的祖先。
  await page.setViewportSize({ width: 390, height: 844 });
  await ready(page);
  assert(await page.locator('.footer-links').evaluate(node => node.classList.contains('reveal-pending')), 'Focus target must start inside pending content');
  assert(await page.locator('.footer-links a').first().evaluate(node => {
    node.focus();
    for (let current = node; current; current = current.parentElement) {
      if (getComputedStyle(current).opacity !== '1') return false;
    }
    return true;
  }), 'Focused content remained transparent');
  assert(await page.locator('.reveal-pending').count() > 0, 'Motion preference test requires pending content');
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.waitForFunction(() => document.querySelectorAll('.reveal-pending, .reveal-in').length === 0);

  const language = page.locator('.footer-lang-button');
  await language.click();
  assert.equal(await page.locator('[role="option"]:focus').getAttribute('aria-selected'), 'true');
  await page.keyboard.press('ArrowDown');
  assert.equal(await page.locator('[role="option"]:focus').innerText(), 'English');
  await page.keyboard.press('Enter');
  assert.equal(await page.locator('html').getAttribute('lang'), 'en');
  await language.click();
  await page.keyboard.press('Home');
  assert.match(await page.locator('[role="option"]:focus').innerText(), /中文/);
  await page.keyboard.press('End');
  assert.match(await page.locator('[role="option"]:focus').innerText(), /English/);
  await page.keyboard.press('Escape');
  await page.locator('.footer-lang-button:focus').waitFor();
  await language.click();
  await page.locator('footer a[href="mailto:dr@der.kim"]').focus();
  assert.equal(await page.locator('[role="listbox"]').count(), 0);
  await page.keyboard.press('Escape');
  assert.equal(await page.locator('footer a[href="mailto:dr@der.kim"]:focus').count(), 1);
  // 增加测试用的下一焦点，避免页尾 Tab 进入浏览器地址栏而无法观测。
  await page.evaluate(() => {
    const next = document.createElement('button');
    next.id = 'after-footer';
    next.textContent = 'Next focus';
    document.body.append(next);
  });
  for (const option of ['中文', 'English']) {
    await language.click();
    await page.locator('[role="option"]').filter({ hasText: option }).click();
    await language.click();
    await page.locator('[role="listbox"]').click({ position: { x: 2, y: 2 } });
    assert.equal(await page.locator('[role="option"]:focus').count(), 1, 'Listbox padding must preserve focus');
    await page.keyboard.press('Tab');
    assert.equal(await page.locator('#after-footer:focus').count(), 1, 'Tab order must not depend on the selected language');
    assert.equal(await page.locator('[role="listbox"]').count(), 0);
    await language.click();
    await page.keyboard.press('Shift+Tab');
    assert.equal(await page.locator('footer a[href="mailto:dr@der.kim"]:focus').count(), 1);
    assert.equal(await page.locator('[role="listbox"]').count(), 0);
  }
  assert.deepEqual(errors, []);
  await context.close();
  checks++;

  const globeContext = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
  // 记录实际 canvas 绘制和事件解绑，避免仅检查元素存在便误判动画正确。
  await globeContext.addInitScript(() => {
    window.globeDraws = 0;
    window.resizeCallbacks = new Set();
    window.densityQueries = [];
    const match = window.matchMedia;
    window.matchMedia = function (query) {
      const result = match.call(this, query);
      if (query.startsWith('(resolution:')) window.densityQueries.push(result);
      return result;
    };
    const clear = CanvasRenderingContext2D.prototype.clearRect;
    CanvasRenderingContext2D.prototype.clearRect = function (...args) {
      if (this.canvas.classList.contains('globe-canvas')) window.globeDraws++;
      return clear.apply(this, args);
    };
    const add = window.addEventListener;
    const remove = window.removeEventListener;
    window.addEventListener = function (type, callback, options) {
      if (type === 'resize') window.resizeCallbacks.add(callback);
      return add.call(this, type, callback, options);
    };
    window.removeEventListener = function (type, callback, options) {
      if (type === 'resize') window.resizeCallbacks.delete(callback);
      return remove.call(this, type, callback, options);
    };
  });
  const globePage = await globeContext.newPage();
  const globeErrors = [];
  globePage.on('pageerror', error => globeErrors.push(error.message));
  await ready(globePage);
  const initialListeners = await globePage.evaluate(() => window.resizeCallbacks.size);
  await assertCanvasIdle(globePage, 'Offscreen globe kept drawing');
  const globe = globePage.locator('.globe-canvas');
  await globe.scrollIntoViewIfNeeded();
  const frames = await globePage.evaluate(() => window.globeDraws);
  await globePage.waitForFunction(value => window.globeDraws > value + 3, frames);
  await globePage.emulateMedia({ reducedMotion: 'reduce' });
  await assertCanvasIdle(globePage, 'Reduced-motion globe kept drawing');
  const box = await globe.boundingBox();
  await globePage.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await globePage.mouse.down();
  const beforeDrag = await globe.evaluate(node => node.toDataURL());
  const beforeDragFrames = await globePage.evaluate(() => window.globeDraws);
  await globePage.mouse.move(box.x + box.width / 2 + 110, box.y + box.height / 2 + 30);
  await globePage.waitForFunction(value => window.globeDraws > value, beforeDragFrames);
  assert.notEqual(await globe.evaluate(node => node.toDataURL()), beforeDrag, 'Direct drag must still work');
  const releaseFrames = await globePage.evaluate(() => window.globeDraws);
  await globePage.mouse.up();
  await globePage.waitForTimeout(350);
  assert.equal(await globePage.evaluate(() => window.globeDraws), releaseFrames, 'Reduced-motion drag retained inertia');

  const cdp = await globeContext.newCDPSession(globePage);
  await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 2, mobile: false });
  // CDP 只覆写设备数值；独立模拟分辨率通知，避免 resize 路径掩盖监听缺失。
  await globePage.evaluate(() => {
    const query = window.densityQueries.at(-1);
    query.dispatchEvent(new MediaQueryListEvent('change', { media: query.media, matches: false }));
  });
  await globePage.waitForFunction(() => {
    const node = document.querySelector('.globe-canvas');
    return node.width === Math.round(parseFloat(node.style.width) * 2);
  });
  await globePage.emulateMedia({ reducedMotion: 'no-preference' });
  const beforeHide = await globePage.evaluate(() => window.globeDraws);
  await globePage.waitForFunction(value => window.globeDraws > value + 3, beforeHide);
  await globePage.evaluate(() => {
    Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
    document.dispatchEvent(new Event('visibilitychange'));
  });
  await assertCanvasIdle(globePage, 'Hidden document kept drawing');
  const beforeShow = await globePage.evaluate(() => window.globeDraws);
  await globePage.evaluate(() => {
    delete document.hidden;
    document.dispatchEvent(new Event('visibilitychange'));
  });
  await globePage.waitForFunction(value => window.globeDraws > value + 3, beforeShow);
  for (let cycle = 0; cycle < 3; cycle++) {
    await globePage.locator('#header-nav a[href="/About"]').click();
    await globePage.waitForURL(`${base}/About`);
    assert.equal(await globePage.evaluate(() => window.resizeCallbacks.size), initialListeners - 1, 'Globe leaked a resize listener');
    await globePage.locator('#header-nav a[href="/"]').click();
    await globePage.waitForURL(`${base}/`);
    assert.equal(await globePage.evaluate(() => window.resizeCallbacks.size), initialListeners);
  }
  assert.deepEqual(globeErrors, []);
  await globePage.close();
  checks++;

  // CDP 发送真实多点触控，观察像素与捕获状态，不用合成 pointer 事件代替浏览器手势。
  const touchContext = await browser.newContext({ viewport: { width: 1440, height: 1000 }, hasTouch: true });
  const touchPage = await touchContext.newPage();
  const touchErrors = [];
  touchPage.on('pageerror', error => touchErrors.push(error.message));
  await ready(touchPage);
  const touchGlobe = touchPage.locator('.globe-canvas');
  await touchGlobe.scrollIntoViewIfNeeded();
  await touchGlobe.evaluate(node => {
    window.touchEvents = [];
    for (const type of ['pointerdown', 'pointerup', 'pointercancel', 'lostpointercapture']) {
      node.addEventListener(type, event => window.touchEvents.push([type, event.pointerId]));
    }
    node.addEventListener('pointerdown', event => { window.lastTouchPointer = event.pointerId; });
  });
  const touchBox = await touchGlobe.boundingBox();
  const first = { id: 0, x: touchBox.x + touchBox.width / 2 - 40, y: touchBox.y + touchBox.height / 2 };
  const second = { id: 1, x: first.x + 60, y: first.y };
  const touchCdp = await touchContext.newCDPSession(touchPage);
  const touch = (type, touchPoints) => touchCdp.send('Input.dispatchTouchEvent', { type, touchPoints });
  await touch('touchStart', [first]);
  await touchPage.waitForTimeout(100);
  const initialTouchImage = await touchGlobe.evaluate(node => node.toDataURL());
  await touch('touchStart', [first, second]);
  await touch('touchMove', [first, { ...second, x: second.x + 32 }]);
  await touchPage.waitForTimeout(150);
  assert.equal(await touchGlobe.evaluate(node => node.toDataURL()), initialTouchImage, 'Second finger moved the globe');
  await touch('touchEnd', [{ ...second, x: second.x + 32 }]);
  assert(await touchGlobe.evaluate(node => node.classList.contains('is-dragging')),
    `Second finger release ended the first drag: ${JSON.stringify(await touchPage.evaluate(() => window.touchEvents))}`);
  await touch('touchMove', [{ ...first, x: first.x + 35 }]);
  await touchPage.waitForFunction(value => document.querySelector('.globe-canvas').toDataURL() !== value, initialTouchImage);
  await touch('touchCancel', []);
  await touchPage.waitForTimeout(120);
  const cancelledImage = await touchGlobe.evaluate(node => node.toDataURL());
  await touchPage.waitForTimeout(350);
  assert.equal(await touchGlobe.evaluate(node => node.toDataURL()), cancelledImage, 'Cancelled touch retained inertia');
  assert.equal(await touchGlobe.evaluate(node => node.classList.contains('is-dragging')), false);
  await touch('touchStart', [first]);
  await touch('touchMove', [{ ...first, x: first.x + 20 }]);
  await touchGlobe.evaluate(node => node.releasePointerCapture(window.lastTouchPointer));
  await touch('touchMove', [{ ...first, x: first.x + 40 }]);
  await touchPage.waitForTimeout(120);
  assert.equal(await touchGlobe.evaluate(node => node.classList.contains('is-dragging')), false, 'Lost capture retained drag state');
  const lostCaptureImage = await touchGlobe.evaluate(node => node.toDataURL());
  await touchPage.waitForTimeout(350);
  assert.equal(await touchGlobe.evaluate(node => node.toDataURL()), lostCaptureImage, 'Lost capture retained inertia');
  await touch('touchEnd', []);
  assert.deepEqual(touchErrors, []);
  await touchContext.close();
  checks++;

  // 在同一真实浏览器中移除观察 API，验证降级环境滚入后仍能显示和拖动。
  await globeContext.addInitScript(() => { window.IntersectionObserver = undefined; });
  const compatibilityPage = await globeContext.newPage();
  const compatibilityErrors = [];
  compatibilityPage.on('pageerror', error => compatibilityErrors.push(error.message));
  await ready(compatibilityPage);
  await compatibilityPage.emulateMedia({ reducedMotion: 'reduce' });
  const compatibilityGlobe = compatibilityPage.locator('.globe-canvas');
  await compatibilityGlobe.scrollIntoViewIfNeeded();
  await compatibilityPage.waitForFunction(() => window.globeDraws > 0);
  const compatibilityBox = await compatibilityGlobe.boundingBox();
  const initialImage = await compatibilityGlobe.evaluate(node => node.toDataURL());
  await compatibilityPage.mouse.move(compatibilityBox.x + compatibilityBox.width / 2, compatibilityBox.y + compatibilityBox.height / 2);
  await compatibilityPage.mouse.down();
  await compatibilityPage.mouse.move(compatibilityBox.x + compatibilityBox.width / 2 + 90, compatibilityBox.y + compatibilityBox.height / 2 + 20);
  await compatibilityPage.mouse.up();
  await compatibilityPage.waitForFunction(value => document.querySelector('.globe-canvas').toDataURL() !== value, initialImage);
  assert.deepEqual(compatibilityErrors, []);
  await globeContext.close();
  checks++;
  console.log(`Motion smoke passed: ${checks} groups (typing, keyboard, canvas lifecycle)`);
} finally {
  await browser?.close();
  await server.close();
}
