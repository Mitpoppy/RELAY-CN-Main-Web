import { createMediaQuery } from '../mediaQuery.js';

const PENDING_CLASS = 'reveal-pending';
const PLAYING_CLASS = 'reveal-in';
const ANIMATION_MS = 620;
const VIEWPORT_RATIO = 0.92;

let observer = null;
const activeElements = new Map();
const motionQuery = createMediaQuery('(prefers-reduced-motion: reduce)');
let stopMotionListener;

const handleMotionChange = () => {
  if (motionQuery.matches) {
    [...activeElements.keys()].forEach(finish);
  }
};

/** 正延时按毫秒四舍五入，未指定、非有限数或负值均不延时。 */
const normalizeDelay = (value) => {
  const raw = value && typeof value === 'object' ? value.delay : value;
  const delay = Number(raw);
  return Number.isFinite(delay) && delay > 0 ? Math.round(delay) : 0;
};

/** 清理等待和播放状态，避免动画的填充模式覆盖元素自身的悬停变换。 */
const finish = (element) => {
  const state = activeElements.get(element);
  if (state) {
    window.clearTimeout(state.timer);
    element.removeEventListener('focusin', state.onFocus);
    element.removeEventListener('animationend', state.onEnd);
    observer?.unobserve(element);
    activeElements.delete(element);
    if (!activeElements.size) {
      stopMotionListener();
      stopMotionListener = undefined;
    }
  }
  element.classList.remove(PENDING_CLASS, PLAYING_CLASS);
  element.style.removeProperty('--reveal-delay');
  element.removeAttribute('data-reveal-delay');
};

const play = (element) => {
  // 只播放一次：开始播放时就移除 pending，重复回调会被这里挡掉。
  if (!element.classList.contains(PENDING_CLASS)) {
    return;
  }

  observer?.unobserve(element);

  const delay = Number(element.dataset.revealDelay || 0);
  element.classList.remove(PENDING_CLASS);
  element.classList.add(PLAYING_CLASS);

  // 兜底：动画被取消或元素被移出视口时，也要回到静态状态。
  activeElements.get(element).timer = window.setTimeout(
    () => finish(element), delay + ANIMATION_MS + 120,
  );
};

const getObserver = () => {
  if (observer) {
    return observer;
  }
  if (typeof window === 'undefined' || typeof window.IntersectionObserver !== 'function') {
    return null;
  }

  observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        play(entry.target);
      }
    });
  // 不能用负的底部 rootMargin：贴在页面最底部的元素（如底栏信息条）永远进不了
  // 收缩后的可视区，会一直停在 pending 状态。
  }, { rootMargin: '0px', threshold: 0.05 });

  return observer;
};

const isInInitialViewport = (element) => {
  const rect = element.getBoundingClientRect();
  return rect.bottom > 0 && rect.top < window.innerHeight * VIEWPORT_RATIO;
};

/**
 * v-reveal 在元素进入视口时播放一次淡入上移动画。用户要求减少动态、
 * 无法监听该偏好或缺少视口观察器时，内容始终静态可见。
 * @type {import('vue').ObjectDirective<HTMLElement, number | { delay: number } | undefined>}
 */
export default {
  /** 首屏元素直接播放，其余等待进入视口。绑定值可直接给出毫秒数或包含 delay 的对象。 */
  mounted(element, binding) {
    if (!motionQuery || motionQuery.matches) {
      return;
    }

    const io = getObserver();
    if (!io) {
      return;
    }

    // 键盘滚动到链接时同步显示，焦点轮廓不必等待入场动画。
    const state = {
      timer: null,
      onFocus: () => finish(element),
      onEnd: (event) => {
        if (event.target === element && event.animationName === 'revealRise') {
          finish(element);
        }
      },
    };
    if (!activeElements.size) {
      stopMotionListener = motionQuery.listen(handleMotionChange);
    }
    activeElements.set(element, state);
    element.addEventListener('focusin', state.onFocus);
    element.addEventListener('animationend', state.onEnd);

    const delay = normalizeDelay(binding.value);
    if (delay) {
      element.dataset.revealDelay = String(delay);
      element.style.setProperty('--reveal-delay', `${delay}ms`);
    }

    element.classList.add(PENDING_CLASS);

    if (isInInitialViewport(element)) {
      play(element);
      return;
    }

    io.observe(element);
  },

  /** 卸载时取消观察和计时，最后一个元素退出时解除动态偏好监听。 */
  unmounted(element) {
    finish(element);
  },
};
