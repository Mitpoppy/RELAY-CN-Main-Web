import assert from 'node:assert/strict';
import { afterEach, test } from 'node:test';

let moduleId = 0;

afterEach(() => {
  delete globalThis.window;
  delete globalThis.IntersectionObserver;
});

async function setup({ reduceMotion = false, hasObserver = true, media = 'modern' } = {}) {
  const timers = new Map();
  const observed = new Set();
  const motionListeners = new Set();
  let timerId = 0;
  let observerCallback;
  const motionQuery = {
    matches: reduceMotion,
  };
  if (media === 'modern') {
    motionQuery.addEventListener = (_type, callback) => motionListeners.add(callback);
    motionQuery.removeEventListener = (_type, callback) => motionListeners.delete(callback);
  } else if (media === 'legacy') {
    motionQuery.addListener = callback => motionListeners.add(callback);
    motionQuery.removeListener = callback => motionListeners.delete(callback);
  }
  class Observer {
    constructor(callback) { observerCallback = callback; }
    observe(element) { observed.add(element); }
    unobserve(element) { observed.delete(element); }
  }
  globalThis.window = {
    innerHeight: 800,
    matchMedia: media === 'missing' ? undefined : () => motionQuery,
    IntersectionObserver: hasObserver ? Observer : undefined,
    setTimeout: (callback, delay) => { timers.set(++timerId, { callback, delay }); return timerId; },
    clearTimeout: id => timers.delete(id),
  };
  globalThis.IntersectionObserver = window.IntersectionObserver;
  const { default: reveal } = await import(`../src/directives/reveal.js?test=${moduleId++}`);
  return {
    reveal, timers, observed, motionListeners,
    intersect: element => observerCallback([{ target: element, isIntersecting: true }]),
    reduceMotion: () => { motionQuery.matches = true; [...motionListeners].forEach(callback => callback()); },
  };
}

// 只替换浏览器边界，指令的挂载、事件处理和卸载逻辑均调用生产实现。
function element(top = 1000) {
  const classes = new Set();
  const styles = new Map();
  const listeners = new Map();
  return {
    classes, styles, listeners, dataset: {},
    classList: {
      add: (...names) => names.forEach(name => classes.add(name)),
      remove: (...names) => names.forEach(name => classes.delete(name)),
      contains: name => classes.has(name),
    },
    style: { setProperty: (name, value) => styles.set(name, value), removeProperty: name => styles.delete(name) },
    addEventListener: (type, callback) => listeners.set(type, callback),
    removeEventListener: (type, callback) => {
      if (listeners.get(type) === callback) listeners.delete(type);
    },
    removeAttribute(name) { if (name === 'data-reveal-delay') delete this.dataset.revealDelay; },
    getBoundingClientRect: () => ({ top, bottom: top + 100 }),
    dispatch(type, event) { listeners.get(type)?.(event); },
  };
}

function assertFinished(target, fixture) {
  assert.equal(target.classes.size, 0);
  assert.equal(target.listeners.size, 0);
  assert.equal(target.styles.size, 0);
  assert.equal(target.dataset.revealDelay, undefined);
  assert.equal(fixture.timers.size, 0);
  assert.equal(fixture.observed.size, 0);
  assert.equal(fixture.motionListeners.size, 0);
}

test('离屏元素获得焦点后立即显示且忽略迟到的观察回调', async () => {
  const fixture = await setup();
  const target = element();
  fixture.reveal.mounted(target, { value: { delay: 80 } });
  assert(target.classes.has('reveal-pending'));
  assert(fixture.observed.has(target));
  target.dispatch('focusin');
  fixture.intersect(target);
  assertFinished(target, fixture);
});

test('只播放一次并仅处理自身动画结束事件', async () => {
  const fixture = await setup();
  const target = element();
  fixture.reveal.mounted(target, { value: 80 });
  fixture.intersect(target);
  fixture.intersect(target);
  assert.equal(fixture.timers.size, 1);
  assert.equal(target.styles.get('--reveal-delay'), '80ms');
  target.dispatch('animationend', { target: {}, animationName: 'revealRise' });
  target.dispatch('animationend', { target, animationName: 'unrelated' });
  assert(target.classes.has('reveal-in'));
  target.dispatch('animationend', { target, animationName: 'revealRise' });
  assertFinished(target, fixture);
});

test('首屏立即播放，动画超时或卸载后清理资源', async () => {
  for (const finish of ['timeout', 'unmount']) {
    const fixture = await setup();
    const target = element(10);
    fixture.reveal.mounted(target, { value: -1 });
    assert(target.classes.has('reveal-in'));
    assert.equal(target.styles.size, 0);
    if (finish === 'timeout') [...fixture.timers.values()][0].callback();
    else fixture.reveal.unmounted(target);
    fixture.intersect(target);
    assertFinished(target, fixture);
  }
});

test('动态偏好变化清理所有待播放及播放中的元素', async () => {
  const fixture = await setup();
  const pending = element();
  const playing = element(10);
  fixture.reveal.mounted(pending, { value: NaN });
  fixture.reveal.mounted(playing, { value: 40 });
  assert.equal(fixture.motionListeners.size, 1);
  fixture.reduceMotion();
  assertFinished(pending, fixture);
  assertFinished(playing, fixture);
});

test('旧版媒体查询也能在减少动态时结束入场并解除监听', async () => {
  const fixture = await setup({ media: 'legacy' });
  const target = element();
  fixture.reveal.mounted(target, { value: 80 });
  assert(target.classes.has('reveal-pending'));
  assert.equal(fixture.motionListeners.size, 1);
  fixture.reduceMotion();
  assertFinished(target, fixture);
});

test('减少动态、缺少观察器或无法监听动态偏好时内容保持静态可见', async () => {
  for (const options of [{ reduceMotion: true }, { hasObserver: false }, { media: 'missing' }, { media: 'static' }]) {
    const fixture = await setup(options);
    const target = element();
    fixture.reveal.mounted(target, { value: 80 });
    assertFinished(target, fixture);
    fixture.reveal.unmounted(target);
    assertFinished(target, fixture);
  }
});
