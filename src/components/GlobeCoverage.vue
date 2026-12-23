<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import worldMapUrl from '../assets/image/world-map.svg';
import { AUTO_RESUME_DELAY, INERTIA_STOP, THETA_MAX, THETA_MIN, applyDrag, clamp, flickVelocity, stepRotation } from './globeRotation';
import { useI18n } from '../i18n';
import { createMediaQuery } from '../mediaQuery.js';

// 多节点覆盖：用 d3-geo 正射投影在 2D canvas 上渲染矢量地球。
// 特性：跨区域骨干弧线与流光、围绕东亚缓幅巡航、聚焦微放大 + 球面气泡标签 + 双向点击、立体光影。
const props = defineProps({
  /** 节点列表。按以度为单位的 lng、lat 投影，只绘制当前朝向观察者的节点。 */
  markers: { type: Array, default: () => [] },
  /** 当前聚焦的节点 key；变化时平滑转到该节点、微放大并显示气泡标签。 */
  focusedKey: { type: String, default: null },
});

const emit = defineEmits(['select-node']);

const { t } = useI18n();

const PALETTE = {
  oceanLight: '#f6faff',
  oceanMid: '#dde9f6',
  oceanDark: '#c5d7ec',
  land: '#283d55',
  landHighlight: 'rgba(130, 178, 218, 0.28)',
  graticule: 'rgba(0, 115, 176, 0.075)',
  rim: 'rgba(0, 115, 176, 0.32)',
  glow: 'rgba(0, 132, 204, 0.16)',
  arc: 'rgba(0, 132, 204, 0.34)',
  arcActive: 'rgba(0, 132, 204, 0.72)',
  arcPacket: '#38bdf8',
  marker: '#0073b0',
  markerActive: '#0084cc',
  markerRing: 'rgba(255, 255, 255, 0.96)',
  markerHalo: 'rgba(0, 115, 176, 0.18)',
};

// 跨区域骨干互联弧线（按节点 key 配对）
const ARC_PAIRS = [
  ['chengdu', 'beijing'],
  ['beijing', 'zhenjiang'],
  ['zhenjiang', 'shaoxing'],
  ['zhenjiang', 'guangzhou'],
  ['chengdu', 'guangzhou'],
  ['guangzhou', 'hong-kong'],
  ['beijing', 'hong-kong'],
];

const MARKER_RADIUS = 0.015;
const MIN_FRAME_INTERVAL = 1000 / 40;
const FOCUS_LERP_RATE = 0.13;
const ZOOM_LERP_RATE = 0.12;
const FOCUS_EPSILON = 0.004;
const ZOOM_REST = 1;
const ZOOM_FOCUSED = 1.38;
const CLICK_MAX_DRAG_PX = 6;
const HIT_RADIUS_PX = 22;

// 东亚巡航中心与摆幅：让 6 个国内/港澳节点默认常驻正面视野
const CRUISE_CENTER_PHI = 1.88; // ~108°E
const CRUISE_CENTER_THETA = 0.48; // ~27.5°N
const CRUISE_PHI_SWING = 0.34; // 左右约 ±19.5°
const CRUISE_THETA_SWING = 0.045;
const CRUISE_SPEED = 0.00034; // 约 18.5s 一个来回

const DEG = 180 / Math.PI;
const RAD = Math.PI / 180;
const TWO_PI = Math.PI * 2;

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
let engine = null;
let enginePromise = null;
let isUnmounted = false;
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
/** 无法跟踪动态偏好时禁用自转、惯性和流光，仍响应直接拖动和点击聚焦。 */
const reduceMotion = () => motionQuery?.matches ?? true;

// 视角状态
let phi = CRUISE_CENTER_PHI;
let theta = CRUISE_CENTER_THETA;
let zoom = ZOOM_REST;
let targetZoom = ZOOM_REST;
let cruisePhase = 0;
let velocity = 0;
let autoRotate = true;
let focusTarget = null;
let activePointerId = null;
let pointerDownX = 0;
let pointerDownY = 0;
let dragDistance = 0;
let lastPointerX = 0;
let lastPointerY = 0;
let lastPointerTime = 0;
let projectedMarkers = []; // 每帧缓存的可见节点屏幕坐标，用于球面点击命中

const shortestAngleDiff = (from, to) => {
  let diff = (to - from) % TWO_PI;
  if (diff > Math.PI) diff -= TWO_PI;
  if (diff < -Math.PI) diff += TWO_PI;
  return diff;
};

const project = (lng, lat) => {
  if (!engine) {
    return null;
  }
  const point = engine.projection([lng, lat]);
  return point && Number.isFinite(point[0]) ? point : null;
};

const isVisible = (lng, lat) => {
  const cosLat = Math.cos(lat * RAD);
  const dot = cosLat * Math.cos(lng * RAD) * Math.cos(phi) * Math.cos(theta)
    + cosLat * Math.sin(lng * RAD) * Math.sin(phi) * Math.cos(theta)
    + Math.sin(lat * RAD) * Math.sin(theta);
  return dot > 0.02;
};

const drawRoundedRect = (x, y, w, h, r) => {
  const rad = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + rad, y);
  ctx.arcTo(x + w, y, x + w, y + h, rad);
  ctx.arcTo(x + w, y + h, x, y + h, rad);
  ctx.arcTo(x, y + h, x, y, rad);
  ctx.arcTo(x, y, x + w, y, rad);
  ctx.closePath();
};

const drawArcs = (radius, time) => {
  if (!engine?.geoInterpolate) {
    return;
  }
  const byKey = new Map(props.markers.map((m) => [m.key, m]));
  const animateFlow = !reduceMotion();
  const baseT = animateFlow ? ((time || 0) % 3200) / 3200 : 0;

  ARC_PAIRS.forEach(([fromKey, toKey], index) => {
    const a = byKey.get(fromKey);
    const b = byKey.get(toKey);
    if (!a || !b) {
      return;
    }

    const interp = engine.geoInterpolate([a.lng, a.lat], [b.lng, b.lat]);
    const steps = 20;
    const pts = [];
    for (let i = 0; i <= steps; i += 1) {
      const [lng, lat] = interp(i / steps);
      if (isVisible(lng, lat)) {
        const pt = project(lng, lat);
        pts.push(pt);
      } else {
        pts.push(null);
      }
    }

    const isHighlighted = Boolean(
      props.focusedKey && (props.focusedKey === fromKey || props.focusedKey === toKey),
    );

    ctx.beginPath();
    let penDown = false;
    for (const pt of pts) {
      if (!pt) {
        penDown = false;
        continue;
      }
      if (!penDown) {
        ctx.moveTo(pt[0], pt[1]);
        penDown = true;
      } else {
        ctx.lineTo(pt[0], pt[1]);
      }
    }
    ctx.strokeStyle = isHighlighted ? PALETTE.arcActive : PALETTE.arc;
    ctx.lineWidth = isHighlighted ? Math.max(1.5, radius * 0.0075) : Math.max(1, radius * 0.005);
    ctx.stroke();

    // 沿骨干弧线流动的数据光点
    if (animateFlow) {
      const flowT = (baseT + index * 0.19) % 1;
      const [fLng, fLat] = interp(flowT);
      if (isVisible(fLng, fLat)) {
        const head = project(fLng, fLat);
        if (head) {
          const pr = Math.max(2.1, radius * 0.011) * (isHighlighted ? 1.25 : 1);
          ctx.beginPath();
          ctx.arc(head[0], head[1], pr * 2.1, 0, TWO_PI);
          ctx.fillStyle = 'rgba(56, 189, 248, 0.28)';
          ctx.fill();

          ctx.beginPath();
          ctx.arc(head[0], head[1], pr, 0, TWO_PI);
          ctx.fillStyle = PALETTE.arcPacket;
          ctx.fill();
        }
      }
    }
  });
};

const drawFocusBubble = (x, y, label, canvasWidth) => {
  ctx.save();
  ctx.font = '700 12px system-ui, -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif';
  const textWidth = ctx.measureText(label).width;
  const padX = 10;
  const bubbleW = textWidth + padX * 2;
  const bubbleH = 26;
  const bx = clamp(x - bubbleW / 2, 10, canvasWidth - bubbleW - 10);
  const by = Math.max(10, y - bubbleH - 14);

  ctx.shadowColor = 'rgba(16, 24, 40, 0.16)';
  ctx.shadowBlur = 12;
  ctx.shadowOffsetY = 4;
  drawRoundedRect(bx, by, bubbleW, bubbleH, 7);
  ctx.fillStyle = 'rgba(255, 255, 255, 0.96)';
  ctx.fill();

  ctx.shadowColor = 'transparent';
  ctx.strokeStyle = 'rgba(0, 115, 176, 0.35)';
  ctx.lineWidth = 1;
  ctx.stroke();

  ctx.fillStyle = '#0073b0';
  ctx.textBaseline = 'middle';
  ctx.textAlign = 'center';
  ctx.fillText(label, bx + bubbleW / 2, by + bubbleH / 2 + 0.5);
  ctx.restore();
};

const drawMarkers = (radius, time, canvasWidth) => {
  const animatePulse = !reduceMotion();
  const basePulse = animatePulse ? ((time || 0) % 2400) / 2400 : 0;
  projectedMarkers = [];

  const ordered = props.markers.slice().sort((a, b) => (
    (a.key === props.focusedKey ? 1 : 0) - (b.key === props.focusedKey ? 1 : 0)
  ));

  let focusedBubble = null;

  ordered.forEach((marker, idx) => {
    if (!isVisible(marker.lng, marker.lat)) {
      return;
    }
    const point = project(marker.lng, marker.lat);
    if (!point) {
      return;
    }
    const [x, y] = point;
    projectedMarkers.push({ key: marker.key, x, y });

    const isFocused = Boolean(props.focusedKey && marker.key === props.focusedKey);
    const depth = Math.max(0.35, Math.min(1, Math.cos((marker.lat - theta * DEG) * RAD)));
    const r = Math.max(2.6, radius * MARKER_RADIUS) * (0.75 + depth * 0.45) * (isFocused ? 1.32 : 1);

    if (animatePulse) {
      const phase = (basePulse + idx * 0.16) % 1;
      const ringRadius = r * (1.2 + phase * (isFocused ? 3.2 : 2.2));
      const ringAlpha = (1 - phase) * (isFocused ? 0.58 : 0.28);
      ctx.beginPath();
      ctx.arc(x, y, ringRadius, 0, TWO_PI);
      ctx.strokeStyle = `rgba(0, 132, 204, ${ringAlpha.toFixed(3)})`;
      ctx.lineWidth = isFocused ? 1.8 : 1.1;
      ctx.stroke();
    }

    ctx.beginPath();
    ctx.arc(x, y, r * (isFocused ? 2.5 : 2.0), 0, TWO_PI);
    ctx.fillStyle = isFocused ? 'rgba(0, 132, 204, 0.26)' : PALETTE.markerHalo;
    ctx.fill();

    ctx.beginPath();
    ctx.arc(x, y, r, 0, TWO_PI);
    ctx.fillStyle = isFocused ? PALETTE.markerActive : PALETTE.marker;
    ctx.fill();

    ctx.beginPath();
    ctx.arc(x, y, r, 0, TWO_PI);
    ctx.strokeStyle = PALETTE.markerRing;
    ctx.lineWidth = Math.max(1.2, r * 0.34);
    ctx.stroke();

    if (isFocused && marker.city) {
      focusedBubble = { x, y, label: marker.city };
    }
  });

  if (focusedBubble) {
    drawFocusBubble(focusedBubble.x, focusedBubble.y, focusedBubble.label, canvasWidth);
  }
};

const render = (time) => {
  const box = holder.value;
  if (!ctx || !engine || !box) {
    return;
  }
  lastDrawAt = time;

  const width = canvas.value.width / dpr.value;
  const height = canvas.value.height / dpr.value;
  const cx = width / 2;
  const cy = height / 2 - 4;
  const radius = Math.min(width, height) / 2 - 14;

  ctx.setTransform(dpr.value, 0, 0, dpr.value, 0, 0);
  ctx.clearRect(0, 0, width, height);

  // 底部悬浮接触阴影
  ctx.save();
  ctx.translate(cx, cy + radius + 5);
  ctx.scale(1, 0.16);
  const shadow = ctx.createRadialGradient(0, 0, 0, 0, 0, radius * 0.72);
  shadow.addColorStop(0, 'rgba(16, 24, 40, 0.16)');
  shadow.addColorStop(0.6, 'rgba(16, 24, 40, 0.06)');
  shadow.addColorStop(1, 'rgba(16, 24, 40, 0)');
  ctx.beginPath();
  ctx.arc(0, 0, radius * 0.72, 0, TWO_PI);
  ctx.fillStyle = shadow;
  ctx.fill();
  ctx.restore();

  // 大气外发光
  const glow = ctx.createRadialGradient(cx, cy, radius * 0.72, cx, cy, radius * 1.12);
  glow.addColorStop(0, PALETTE.glow);
  glow.addColorStop(1, 'rgba(0, 132, 204, 0)');
  ctx.beginPath();
  ctx.arc(cx, cy, radius * 1.12, 0, TWO_PI);
  ctx.fillStyle = glow;
  ctx.fill();

  engine.projection
    .translate([cx, cy])
    .scale(radius * zoom)
    .rotate([-phi * DEG, -theta * DEG, 0])
    .precision(0.6);

  // 球体内部裁剪：放大聚焦时仍保持整洁的圆形镜头边界
  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, radius, 0, TWO_PI);
  ctx.clip();

  // 海洋球面立体渐变
  const ocean = ctx.createRadialGradient(
    cx - radius * 0.34,
    cy - radius * 0.36,
    radius * 0.08,
    cx,
    cy,
    radius * 1.05,
  );
  ocean.addColorStop(0, PALETTE.oceanLight);
  ocean.addColorStop(0.58, PALETTE.oceanMid);
  ocean.addColorStop(1, PALETTE.oceanDark);
  ctx.beginPath();
  ctx.arc(cx, cy, radius, 0, TWO_PI);
  ctx.fillStyle = ocean;
  ctx.fill();

  // 经纬网
  ctx.beginPath();
  engine.path(engine.graticule);
  ctx.strokeStyle = PALETTE.graticule;
  ctx.lineWidth = Math.max(0.5, radius * 0.0038);
  ctx.stroke();

  // 陆地
  ctx.beginPath();
  engine.path(engine.land);
  ctx.fillStyle = PALETTE.land;
  ctx.fill();
  ctx.strokeStyle = PALETTE.landHighlight;
  ctx.lineWidth = Math.max(0.5, radius * 0.0032);
  ctx.stroke();

  // 跨区域骨干弧线与流光
  drawArcs(radius, time);

  // 菲涅尔大气边缘内发光 + 左上角柔和镜面高光
  const fresnel = ctx.createRadialGradient(cx, cy, radius * 0.72, cx, cy, radius);
  fresnel.addColorStop(0, 'rgba(255, 255, 255, 0)');
  fresnel.addColorStop(0.84, 'rgba(186, 224, 250, 0.22)');
  fresnel.addColorStop(1, 'rgba(255, 255, 255, 0.58)');
  ctx.beginPath();
  ctx.arc(cx, cy, radius, 0, TWO_PI);
  ctx.fillStyle = fresnel;
  ctx.fill();

  const specular = ctx.createRadialGradient(
    cx - radius * 0.38,
    cy - radius * 0.4,
    0,
    cx - radius * 0.38,
    cy - radius * 0.4,
    radius * 0.56,
  );
  specular.addColorStop(0, 'rgba(255, 255, 255, 0.36)');
  specular.addColorStop(1, 'rgba(255, 255, 255, 0)');
  ctx.beginPath();
  ctx.arc(cx, cy, radius, 0, TWO_PI);
  ctx.fillStyle = specular;
  ctx.fill();

  ctx.restore();

  // 球体精致外轮廓
  ctx.beginPath();
  ctx.arc(cx, cy, radius, 0, TWO_PI);
  ctx.strokeStyle = PALETTE.rim;
  ctx.lineWidth = Math.max(1, radius * 0.0055);
  ctx.stroke();

  // 节点标记与气泡标签（画在裁剪外，避免气泡被球边截断）
  drawMarkers(radius, time, width);

  frames += 1;
};

const stepFocusAndZoom = (delta) => {
  const step = Math.min(delta, 48) / 16.7;

  if (Math.abs(targetZoom - zoom) > 0.002) {
    const zFactor = 1 - Math.pow(1 - ZOOM_LERP_RATE, step);
    zoom += (targetZoom - zoom) * zFactor;
  } else {
    zoom = targetZoom;
  }

  if (!focusTarget) {
    return;
  }
  const factor = 1 - Math.pow(1 - FOCUS_LERP_RATE, step);
  const dPhi = shortestAngleDiff(phi, focusTarget.phi);
  const dTheta = focusTarget.theta - theta;

  if (Math.abs(dPhi) < FOCUS_EPSILON && Math.abs(dTheta) < FOCUS_EPSILON) {
    phi = focusTarget.phi;
    theta = focusTarget.theta;
    focusTarget = null;
    return;
  }

  phi += dPhi * factor;
  theta += dTheta * factor;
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
  const delta = lastFrameTime ? Math.min(time - lastFrameTime, 48) : 16.7;
  lastFrameTime = time;

  if (activePointerId === null) {
    stepFocusAndZoom(delta);

    if (!focusTarget) {
      if (Math.abs(velocity) > INERTIA_STOP) {
        // 甩动惯性仍复用 globeRotation 纯函数
        const next = stepRotation({
          phi,
          velocity,
          isDragging: false,
          autoRotate: false,
          reduceMotion: reduceMotion(),
          inView,
        }, delta);
        phi = next.phi;
        velocity = next.velocity;
      } else if (autoRotate && !props.focusedKey && !reduceMotion()) {
        // 围绕东亚缓幅巡航，让国内/港澳节点常驻正面视野
        cruisePhase += delta * CRUISE_SPEED;
        const desiredPhi = CRUISE_CENTER_PHI + Math.sin(cruisePhase) * CRUISE_PHI_SWING;
        const desiredTheta = CRUISE_CENTER_THETA + Math.sin(cruisePhase * 0.7) * CRUISE_THETA_SWING;
        const blend = 1 - Math.pow(1 - 0.06, delta / 16.7);
        phi += shortestAngleDiff(phi, desiredPhi) * blend;
        theta += (desiredTheta - theta) * blend;
      }
    }
  }

  render(time);
  redrawNeeded = false;
  updateRendering();
};

const updateRendering = () => {
  const zooming = Math.abs(targetZoom - zoom) > 0.002;
  const moving = activePointerId === null && !reduceMotion()
    && (autoRotate || Boolean(focusTarget) || zooming || Math.abs(velocity) > INERTIA_STOP || Boolean(props.focusedKey));
  if (!ctx || !engine || !inView || document.hidden || (!redrawNeeded && !moving)) {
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
  if (!engine && inView) {
    ensureEngine();
    return;
  }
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

const ensureEngine = () => {
  if (engine || enginePromise || !ctx) {
    return;
  }
  enginePromise = import('./globeEngine.js')
    .then(({ createGlobeEngine }) => {
      if (isUnmounted || !ctx) {
        return;
      }
      engine = createGlobeEngine(ctx);
      renderer.value = 'canvas2d';
      redrawNeeded = true;
      updateRendering();
    })
    .catch(() => {
      if (!isUnmounted) {
        isUnsupported.value = true;
      }
    });
};

const startRendering = () => {
  startupFrame = 0;
  ctx = canvas.value?.getContext('2d');
  if (!ctx) {
    isUnsupported.value = true;
    return;
  }
  if (!syncCanvasSize()) {
    startupFrame = window.requestAnimationFrame(startRendering);
    return;
  }

  if (engine) {
    requestRender();
  } else if (inView) {
    ensureEngine();
  }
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
    if (!props.focusedKey) {
      autoRotate = true;
      updateRendering();
    }
  }, AUTO_RESUME_DELAY);
};

watch(() => props.focusedKey, (nextKey) => {
  if (!nextKey) {
    focusTarget = null;
    targetZoom = ZOOM_REST;
    if (reduceMotion()) {
      zoom = ZOOM_REST;
    }
    autoRotate = true;
    requestRender();
    return;
  }

  const marker = props.markers.find((item) => item.key === nextKey);
  if (!marker) {
    return;
  }

  window.clearTimeout(resumeTimer);
  autoRotate = false;
  velocity = 0;
  const targetPhi = marker.lng * RAD;
  const targetTheta = clamp(marker.lat * RAD, THETA_MIN, THETA_MAX);
  targetZoom = ZOOM_FOCUSED;

  if (reduceMotion()) {
    phi = targetPhi;
    theta = targetTheta;
    zoom = ZOOM_FOCUSED;
    focusTarget = null;
  } else {
    focusTarget = { phi: targetPhi, theta: targetTheta };
  }
  requestRender();
});

const trySelectMarkerAt = (clientX, clientY) => {
  const el = canvas.value;
  if (!el || !projectedMarkers.length) {
    return;
  }
  const rect = el.getBoundingClientRect();
  const x = clientX - rect.left;
  const y = clientY - rect.top;

  let hit = null;
  let minDist = HIT_RADIUS_PX;
  for (const item of projectedMarkers) {
    const dist = Math.hypot(item.x - x, item.y - y);
    if (dist < minDist) {
      minDist = dist;
      hit = item;
    }
  }

  if (hit) {
    emit('select-node', hit.key);
  } else if (props.focusedKey) {
    emit('select-node', null);
  }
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
  focusTarget = null;
  velocity = 0;
  dragDistance = 0;
  window.clearTimeout(resumeTimer);
  pointerDownX = event.clientX;
  pointerDownY = event.clientY;
  lastPointerX = event.clientX;
  lastPointerY = event.clientY;
  lastPointerTime = performance.now();
  canvas.value.setPointerCapture?.(event.pointerId);
  canvas.value.classList.add('is-dragging');
  ensureEngine();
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
  dragDistance = Math.max(dragDistance, Math.hypot(event.clientX - pointerDownX, event.clientY - pointerDownY));

  const next = applyDrag({ phi, theta }, -deltaX, deltaY);
  phi = next.phi;
  theta = next.theta;
  velocity = flickVelocity(-deltaX, elapsed);

  lastPointerX = event.clientX;
  lastPointerY = event.clientY;
  lastPointerTime = now;
  requestRender();
};

const endDrag = (cancelled = false, pointerEvent = null) => {
  if (activePointerId === null) {
    return;
  }

  const pointerId = activePointerId;
  activePointerId = null;
  if (canvas.value?.hasPointerCapture(pointerId)) {
    canvas.value.releasePointerCapture(pointerId);
  }
  canvas.value?.classList.remove('is-dragging');

  if (!cancelled && pointerEvent && dragDistance <= CLICK_MAX_DRAG_PX) {
    velocity = 0;
    trySelectMarkerAt(pointerEvent.clientX, pointerEvent.clientY);
    scheduleAutoRotate();
    updateRendering();
    return;
  }

  if (cancelled || reduceMotion() || performance.now() - lastPointerTime > 120) {
    velocity = 0;
  }
  scheduleAutoRotate();
  updateRendering();
};

const handlePointerEnd = (event) => {
  if (event.pointerId === activePointerId) {
    endDrag(event.type !== 'pointerup', event);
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
  if (reduceMotion()) {
    if (focusTarget) {
      phi = focusTarget.phi;
      theta = focusTarget.theta;
      focusTarget = null;
    }
    zoom = targetZoom;
  }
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
  isUnmounted = true;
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
  engine = null;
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
    <p v-else class="globe-hint" aria-hidden="true">{{ t('home.globeHint') }}</p>
    <p v-if="debugVisible" class="globe-debug" aria-hidden="true">
      renderer:{{ renderer }} · size:{{ canvasSize }}px · dpr:{{ dpr }} · frames:{{ frameCount }} · markers:{{ markers.length }}
    </p>
  </div>
</template>
