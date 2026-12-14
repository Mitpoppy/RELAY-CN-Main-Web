<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { geoGraticule10, geoOrthographic, geoPath } from 'd3-geo';
import { feature } from 'topojson-client';
import landTopology from 'world-atlas/land-110m.json';
import worldMapUrl from '../assets/image/world-map.svg';
import { AUTO_RESUME_DELAY, INERTIA_STOP, applyDrag, flickVelocity, stepRotation } from './globeRotation';
import { useI18n } from '../i18n';
import { createMediaQuery } from '../mediaQuery.js';

// 多节点覆盖：用 d3-geo 的正射投影在 2D canvas 上画一颗可拖动的点阵/矢量地球。
// 不依赖 WebGL，无法获取 2D 上下文时改用静态地图。
const props = defineProps({
  /** 节点列表。按以度为单位的 lng、lat 投影，只绘制当前朝向观察者的节点。 */
  markers: { type: Array, default: () => [] },
});

const { t } = useI18n();

const PALETTE = {
  oceanLight: '#f4f8fd',
  oceanDark: '#cfdcec',
  land: '#2c4159',
  landEdge: 'rgba(44, 65, 89, 0.35)',
  graticule: 'rgba(0, 115, 176, 0.07)',
  rim: 'rgba(0, 115, 176, 0.26)',
  glow: 'rgba(0, 115, 176, 0.13)',
  marker: '#0073b0',
  markerRing: 'rgba(255, 255, 255, 0.9)',
  markerHalo: 'rgba(0, 115, 176, 0.18)',
};

const MARKER_RADIUS = 0.015; // 相对球体半径
const MIN_FRAME_INTERVAL = 1000 / 40; // 最高 40fps，省电

const DEG = 180 / Math.PI;
const RAD = Math.PI / 180;

const land = feature(landTopology, landTopology.objects.land);
const graticule = geoGraticule10();

const holder = ref(null);
const canvas = ref(null);
const isUnsupported = ref(false);
const canvasSize = ref(0);
const dpr = ref(1);
const frameCount = ref(0);
const debugVisible = ref(false);
const renderer = ref('canvas2d');

const isFallback = computed(() => isUnsupported.value);

let ctx = null;
let projection = null;
let path = null;
let rafId = 0;
let startupFrame = 0;
let frames = 0;
let lastDrawAt = 0;
let lastFrameTime = 0;
let resumeTimer = null;
let debugTimer = null;
let resizeTimer = null;
let resizeObserver = null;
let intersectionObserver = null;
let inView = true;
let redrawNeeded = true;
let stopDensityListener;
let stopMotionListener;
const motionQuery = createMediaQuery('(prefers-reduced-motion: reduce)');
/** 无法跟踪动态偏好时禁用自转和惯性，仍响应直接拖动。 */
const reduceMotion = () => motionQuery?.matches ?? true;

// 视角：phi = 经度（弧度），theta = 纬度（弧度）
let phi = 1.83; // 约 105°E，正对东亚
let theta = 0.5; // 约 29°N
let velocity = 0; // 弧度/毫秒
let autoRotate = true;
let activePointerId = null;
let lastPointerX = 0;
let lastPointerY = 0;
let lastPointerTime = 0;

const project = (lng, lat) => {
  if (!projection) {
    return null;
  }
  const point = projection([lng, lat]);
  return point && Number.isFinite(point[0]) ? point : null;
};

// 判断点是否在朝向观察者的半球（正射投影下 d3 会把背面点压到边缘，需要自己剔除）
const isVisible = (lng, lat) => {
  const cosLat = Math.cos(lat * RAD);
  const dot = cosLat * Math.cos(lng * RAD) * Math.cos(phi) * Math.cos(theta)
    + cosLat * Math.sin(lng * RAD) * Math.sin(phi) * Math.cos(theta)
    + Math.sin(lat * RAD) * Math.sin(theta);
  return dot > 0.02;
};

const drawMarkers = (radius) => {
  props.markers.forEach((marker) => {
    if (!isVisible(marker.lng, marker.lat)) {
      return;
    }
    const point = project(marker.lng, marker.lat);
    if (!point) {
      return;
    }
    const [x, y] = point;
    const depth = Math.max(0.35, Math.min(1, Math.cos((marker.lat - theta * DEG) * RAD)));
    const r = Math.max(2.4, radius * MARKER_RADIUS) * (0.75 + depth * 0.45);

    ctx.beginPath();
    ctx.arc(x, y, r * 2.1, 0, Math.PI * 2);
    ctx.fillStyle = PALETTE.markerHalo;
    ctx.fill();

    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fillStyle = PALETTE.marker;
    ctx.fill();

    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.strokeStyle = PALETTE.markerRing;
    ctx.lineWidth = Math.max(1, r * 0.32);
    ctx.stroke();
  });
};

const render = (time) => {
  const box = holder.value;
  if (!ctx || !projection || !box) {
    return;
  }
  lastDrawAt = time;

  const width = canvas.value.width / dpr.value;
  const height = canvas.value.height / dpr.value;
  const cx = width / 2;
  const cy = height / 2;
  const radius = Math.min(width, height) / 2 - 6;

  ctx.setTransform(dpr.value, 0, 0, dpr.value, 0, 0);
  ctx.clearRect(0, 0, width, height);

  projection
    .translate([cx, cy])
    .scale(radius)
    .rotate([-phi * DEG, -theta * DEG, 0])
    .precision(0.6);

  // 外发光
  const glow = ctx.createRadialGradient(cx, cy, radius * 0.62, cx, cy, radius * 1.16);
  glow.addColorStop(0, PALETTE.glow);
  glow.addColorStop(1, 'rgba(0, 115, 176, 0)');
  ctx.beginPath();
  ctx.arc(cx, cy, radius * 1.16, 0, Math.PI * 2);
  ctx.fillStyle = glow;
  ctx.fill();

  // 球体（海洋）：轻微上浅下深，像一颗有体积的球
  const ocean = ctx.createRadialGradient(cx - radius * 0.3, cy - radius * 0.34, radius * 0.1, cx, cy, radius);
  ocean.addColorStop(0, PALETTE.oceanLight);
  ocean.addColorStop(1, PALETTE.oceanDark);
  ctx.beginPath();
  path({ type: 'Sphere' });
  ctx.fillStyle = ocean;
  ctx.fill();

  // 经纬网
  ctx.beginPath();
  path(graticule);
  ctx.strokeStyle = PALETTE.graticule;
  ctx.lineWidth = Math.max(0.5, radius * 0.004);
  ctx.stroke();

  // 陆地
  ctx.beginPath();
  path(land);
  ctx.fillStyle = PALETTE.land;
  ctx.fill();
  ctx.strokeStyle = PALETTE.landEdge;
  ctx.lineWidth = Math.max(0.4, radius * 0.003);
  ctx.stroke();

  // 球体轮廓
  ctx.beginPath();
  path({ type: 'Sphere' });
  ctx.strokeStyle = PALETTE.rim;
  ctx.lineWidth = Math.max(1, radius * 0.006);
  ctx.stroke();

  drawMarkers(radius);

  frames += 1;
};

const tick = (time) => {
  rafId = 0;
  if (!inView || document.hidden) {
    lastFrameTime = 0;
    return;
  }
  if (time - lastDrawAt < MIN_FRAME_INTERVAL) {
    updateRendering();
    return;
  }
  const delta = lastFrameTime ? time - lastFrameTime : 16.7;
  lastFrameTime = time;

  const next = stepRotation({
    phi,
    velocity,
    isDragging: activePointerId !== null,
    autoRotate,
    reduceMotion: reduceMotion(),
    inView,
  }, delta);
  phi = next.phi;
  velocity = next.velocity;

  render(time);
  redrawNeeded = false;
  updateRendering();
};

// 离屏或静止时停止预约帧；拖动、尺寸和动态偏好变化时只按需重画。
const updateRendering = () => {
  const moving = activePointerId === null && !reduceMotion()
    && (autoRotate || Math.abs(velocity) > INERTIA_STOP);
  if (!ctx || !projection || !inView || document.hidden || (!redrawNeeded && !moving)) {
    window.cancelAnimationFrame(rafId);
    rafId = 0;
    lastFrameTime = 0;
    return;
  }
  if (!rafId) {
    rafId = window.requestAnimationFrame(tick);
  }
};

const requestRender = () => {
  redrawNeeded = true;
  updateRendering();
};

const measure = () => {
  const box = holder.value;
  if (!box) {
    return 0;
  }
  const width = box.clientWidth || 0;
  const height = box.clientHeight || 0;
  if (!width || !height) {
    return 0;
  }
  return Math.max(1, Math.round(Math.min(width, height)));
};

const syncCanvasSize = () => {
  const size = measure();
  const el = canvas.value;
  if (!size || !el) {
    return false;
  }

  dpr.value = Math.min(window.devicePixelRatio || 1, 2);
  canvasSize.value = size;
  el.width = Math.round(size * dpr.value);
  el.height = Math.round(size * dpr.value);
  el.style.width = `${size}px`;
  el.style.height = `${size}px`;
  return true;
};

const startRendering = () => {
  startupFrame = 0;
  ctx = canvas.value?.getContext('2d');
  if (!ctx) {
    isUnsupported.value = true;
    return;
  }
  if (!syncCanvasSize()) {
    // 布局还没算好，下一帧再试
    startupFrame = window.requestAnimationFrame(startRendering);
    return;
  }

  projection = geoOrthographic().clipAngle(90);
  path = geoPath(projection, ctx);
  renderer.value = 'canvas2d';
  requestRender();
};

const restart = () => {
  window.cancelAnimationFrame(rafId);
  window.cancelAnimationFrame(startupFrame);
  rafId = 0;
  lastFrameTime = 0;
  lastDrawAt = 0;
  startRendering();
};

const scheduleAutoRotate = () => {
  window.clearTimeout(resumeTimer);
  resumeTimer = window.setTimeout(() => {
    autoRotate = true;
    updateRendering();
  }, AUTO_RESUME_DELAY);
};

const handlePointerDown = (event) => {
  if (isFallback.value || !canvas.value || activePointerId !== null) {
    return;
  }
  if (event.pointerType === 'mouse' && event.button !== 0) {
    return;
  }

  activePointerId = event.pointerId;
  autoRotate = false;
  velocity = 0;
  window.clearTimeout(resumeTimer);
  lastPointerX = event.clientX;
  lastPointerY = event.clientY;
  lastPointerTime = performance.now();
  canvas.value.setPointerCapture?.(event.pointerId);
  canvas.value.classList.add('is-dragging');
  updateRendering();
};

const handlePointerMove = (event) => {
  if (event.pointerId !== activePointerId) {
    return;
  }

  const now = performance.now();
  const elapsed = Math.max(now - lastPointerTime, 1);
  const deltaX = event.clientX - lastPointerX;
  const deltaY = event.clientY - lastPointerY;

  const next = applyDrag({ phi, theta }, -deltaX, deltaY);
  phi = next.phi;
  theta = next.theta;
  velocity = flickVelocity(-deltaX, elapsed);

  lastPointerX = event.clientX;
  lastPointerY = event.clientY;
  lastPointerTime = now;
  requestRender();
};

const endDrag = (cancelled = false) => {
  if (activePointerId === null) {
    return;
  }

  const pointerId = activePointerId;
  activePointerId = null;
  if (canvas.value?.hasPointerCapture(pointerId)) {
    canvas.value.releasePointerCapture(pointerId);
  }
  canvas.value?.classList.remove('is-dragging');
  if (cancelled || reduceMotion() || performance.now() - lastPointerTime > 120) {
    velocity = 0;
  }
  scheduleAutoRotate();
  updateRendering();
};

const handlePointerEnd = (event) => {
  // 只有发起拖动的指针可以结束手势；系统取消或捕获丢失时不保留甩动惯性。
  if (event.pointerId === activePointerId) {
    endDrag(event.type !== 'pointerup');
  }
};

const handleResize = () => {
  window.clearTimeout(resizeTimer);
  resizeTimer = window.setTimeout(() => {
    const size = measure();
    const nextDpr = Math.min(window.devicePixelRatio || 1, 2);
    if (size && (size !== canvasSize.value || nextDpr !== dpr.value)) {
      restart();
    }
  }, 160);
};

/** 缩放或切换显示器后，以新的设备像素比重新订阅下一次变化。 */
const watchDensity = () => {
  stopDensityListener?.();
  const densityQuery = createMediaQuery(`(resolution: ${window.devicePixelRatio}dppx)`);
  stopDensityListener = densityQuery?.listen(handleDensityChange);
};

const handleDensityChange = () => {
  watchDensity();
  handleResize();
};

const handleMotionChange = () => {
  velocity = 0;
  requestRender();
};

const handleVisibilityChange = () => {
  if (document.hidden) {
    endDrag(true);
    velocity = 0;
  }
  updateRendering();
};

onMounted(() => {
  const params = new URLSearchParams(window.location.search);
  debugVisible.value = params.has('globe-debug');
  const bounds = holder.value.getBoundingClientRect();
  // 没有可见性观察 API 时保持可绘制，避免首屏下方的地球永久空白。
  inView = typeof IntersectionObserver !== 'function'
    || (bounds.bottom > 0 && bounds.top < window.innerHeight);

  startRendering();
  watchDensity();

  canvas.value?.addEventListener('pointerdown', handlePointerDown);
  canvas.value?.addEventListener('lostpointercapture', handlePointerEnd);
  window.addEventListener('pointermove', handlePointerMove);
  window.addEventListener('pointerup', handlePointerEnd);
  window.addEventListener('pointercancel', handlePointerEnd);

  if (debugVisible.value) {
    debugTimer = window.setInterval(() => {
      frameCount.value = frames;
    }, 1000);
  }

  if (typeof IntersectionObserver === 'function' && holder.value) {
    intersectionObserver = new IntersectionObserver(([entry]) => {
      inView = entry.isIntersecting;
      if (!inView) {
        velocity = 0;
      }
      requestRender();
    }, { threshold: 0.1 });
    intersectionObserver.observe(holder.value);
  }

  if (typeof ResizeObserver === 'function' && holder.value) {
    resizeObserver = new ResizeObserver(handleResize);
    resizeObserver.observe(holder.value);
  }

  window.addEventListener('resize', handleResize);
  stopMotionListener = motionQuery?.listen(handleMotionChange);
  document.addEventListener('visibilitychange', handleVisibilityChange);
});

onBeforeUnmount(() => {
  endDrag(true);
  window.cancelAnimationFrame(rafId);
  window.cancelAnimationFrame(startupFrame);
  window.clearInterval(debugTimer);
  window.clearTimeout(resumeTimer);
  window.clearTimeout(resizeTimer);
  intersectionObserver?.disconnect();
  resizeObserver?.disconnect();
  window.removeEventListener('resize', handleResize);
  stopMotionListener?.();
  stopDensityListener?.();
  document.removeEventListener('visibilitychange', handleVisibilityChange);
  canvas.value?.removeEventListener('pointerdown', handlePointerDown);
  canvas.value?.removeEventListener('lostpointercapture', handlePointerEnd);
  window.removeEventListener('pointermove', handlePointerMove);
  window.removeEventListener('pointerup', handlePointerEnd);
  window.removeEventListener('pointercancel', handlePointerEnd);
  ctx = null;
  projection = null;
  path = null;
});
</script>

<template>
  <div ref="holder" class="globe-holder">
    <canvas ref="canvas" class="globe-canvas" :class="{ 'globe-canvas--hidden': isFallback }"></canvas>
    <img
      v-if="isFallback"
      class="globe-fallback globe-fallback--visible"
      :src="worldMapUrl"
      alt=""
      decoding="async"
    >
    <p v-if="isFallback" class="globe-note">{{ t('home.globeFallback') }}</p>
    <p v-if="debugVisible" class="globe-debug" aria-hidden="true">
      renderer:{{ renderer }} · size:{{ canvasSize }}px · dpr:{{ dpr }} · frames:{{ frameCount }} · markers:{{ markers.length }}
    </p>
  </div>
</template>
