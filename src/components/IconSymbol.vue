<script setup>
import { computed } from 'vue';

const props = defineProps({
  /** 装饰图标的路径键，未找到时使用 open 图案。可访问名称由外层控件提供。 */
  name: {
    type: String,
    required: true,
  },
  /** SVG 的宽高，数字和数字字符串使用像素，其他字符串直接用作 CSS 长度。 */
  size: {
    type: [Number, String],
    default: 24,
  },
});

// 只维护当前站点实际使用的装饰图标，避免再引入完整图标字体。
const paths = {
  server: [
    'M5 4h14a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Z',
    'M5 12h14a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4a2 2 0 0 1 2-2Z',
    'M7 8h.01M7 16h.01M11 8h6M11 16h6',
  ],
  network: [
    'M12 3v6',
    'M6 15v2a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2v-2',
    'M5 9h14a2 2 0 0 1 2 2v2a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-2a2 2 0 0 1 2-2Z',
    'M8 13h.01M12 13h.01M16 13h.01',
  ],
  github: [
    'M15 22v-4a4.8 4.8 0 0 0-1-3.5c3.4-.4 7-1.7 7-7.5a5.8 5.8 0 0 0-1.6-4.1 5.4 5.4 0 0 0-.1-4.1s-1.3-.4-4.2 1.6a14.5 14.5 0 0 0-7.2 0C5-.6 3.7-.2 3.7-.2a5.4 5.4 0 0 0-.1 4.1A5.8 5.8 0 0 0 2 8c0 5.8 3.6 7.1 7 7.5A4.8 4.8 0 0 0 8 19v3',
    'M8 19c-3 .9-3-1.5-4.2-2',
  ],
  mapSearch: [
    'M9 18l-6 3V6l6-3 6 3 6-3v9',
    'M9 3v15M15 6v7',
    'M18 18m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
    'M20.2 20.2 22 22',
  ],
  book: [
    'M4 19.5A2.5 2.5 0 0 1 6.5 17H21',
    'M4 4.5A2.5 2.5 0 0 1 6.5 2H21v20H6.5A2.5 2.5 0 0 1 4 19.5v-15Z',
    'M8 7h8M8 11h8',
  ],
  map: [
    'M9 18l-6 3V6l6-3 6 3 6-3v15l-6 3-6-3Z',
    'M9 3v15M15 6v15',
  ],
  open: [
    'M15 3h6v6',
    'M10 14 21 3',
    'M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6',
  ],
  arrowRight: [
    'M4 12h15m-6-6 6 6-6 6',
  ],
};

const iconPaths = computed(() => paths[props.name] ?? paths.open);
const normalizedSize = computed(() => (
  Number.isFinite(Number(props.size)) ? `${props.size}px` : props.size
));
</script>

<template>
  <svg
    class="icon-symbol"
    :style="{ width: normalizedSize, height: normalizedSize }"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="2"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
  >
    <path v-for="path in iconPaths" :key="path" :d="path"></path>
  </svg>
</template>
