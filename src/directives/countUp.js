import { createMediaQuery } from '../mediaQuery.js';

// 核心数字滚动递增指令：元素滚入视口时从 0 平滑递增到目标数值。
// 支持整数与带前后缀的文本（如 "1200"、"8+"、"200M+"、"2亿+"）；
// 减少动态偏好下或无 IntersectionObserver 时直接保持终值，不产生跳动。

const DURATION_MS = 760;
const NUMBER_PATTERN = /^([^0-9]*)(\d+(?:\.\d+)?)(.*)$/;
const states = new WeakMap();
const motionQuery = createMediaQuery('(prefers-reduced-motion: reduce)');
const prefersReducedMotion = () => motionQuery?.matches ?? true;

let observer = null;

const parseValue = (text) => {
  const match = String(text ?? '').trim().match(NUMBER_PATTERN);
  if (!match) {
    return null;
  }
  const [, prefix, rawNumber, suffix] = match;
  const target = Number(rawNumber);
  if (!Number.isFinite(target) || target <= 0) {
    return null;
  }
  const decimals = rawNumber.includes('.') ? rawNumber.split('.')[1].length : 0;
  return { prefix, target, decimals, suffix, fullText: match[0] };
};

const formatValue = (parsed, value) => (
  `${parsed.prefix}${parsed.decimals ? value.toFixed(parsed.decimals) : Math.round(value)}${parsed.suffix}`
);

const stopAnimation = (element, restoreFinal = true) => {
  const state = states.get(element);
  if (!state) {
    return;
  }
  if (state.rafId) {
    window.cancelAnimationFrame(state.rafId);
    state.rafId = 0;
  }
  if (restoreFinal && state.parsed) {
    element.textContent = state.parsed.fullText;
  }
  state.done = true;
};

const animate = (element) => {
  const state = states.get(element);
  if (!state || state.done || state.started || !state.parsed) {
    return;
  }
  state.started = true;
  observer?.unobserve(element);

  if (prefersReducedMotion()) {
    stopAnimation(element, true);
    return;
  }

  const { parsed } = state;
  const startTime = performance.now();
  // 小数字（如 2、8）从 0 开始，大数字（如 1200、3000）从 15% 起步更紧凑
  const startValue = parsed.target >= 20 ? parsed.target * 0.15 : 0;

  const step = (now) => {
    const progress = Math.min((now - startTime) / DURATION_MS, 1);
    // easeOutCubic
    const eased = 1 - Math.pow(1 - progress, 3);
    const current = startValue + (parsed.target - startValue) * eased;
    element.textContent = formatValue(parsed, current);

    if (progress < 1) {
      state.rafId = window.requestAnimationFrame(step);
    } else {
      stopAnimation(element, true);
    }
  };

  state.rafId = window.requestAnimationFrame(step);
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
        animate(entry.target);
      }
    });
  }, { rootMargin: '0px', threshold: 0.15 });
  return observer;
};

const isAlreadyInView = (element) => {
  const rect = element.getBoundingClientRect();
  return rect.bottom > 0 && rect.top < window.innerHeight * 0.92;
};

export default {
  mounted(element, binding) {
    const parsed = parseValue(element.textContent);
    if (!parsed || prefersReducedMotion()) {
      return;
    }
    const io = getObserver();
    if (!io) {
      return;
    }

    const onlyBelowFold = Boolean(binding.modifiers?.scroll);
    states.set(element, { parsed, started: false, done: false, rafId: 0 });

    if (isAlreadyInView(element)) {
      if (onlyBelowFold) {
        states.get(element).done = true;
        return;
      }
      animate(element);
      return;
    }

    io.observe(element);
  },

  updated(element) {
    // 语言切换或文案变化时，立即停止旧动画并同步为新终值，避免被旧动画覆写
    const state = states.get(element);
    if (!state) {
      return;
    }
    if (state.rafId) {
      window.cancelAnimationFrame(state.rafId);
      state.rafId = 0;
    }
    const parsed = parseValue(element.textContent);
    if (parsed) {
      state.parsed = parsed;
    }
    state.done = true;
  },

  unmounted(element) {
    observer?.unobserve(element);
    stopAnimation(element, false);
    states.delete(element);
  },
};
