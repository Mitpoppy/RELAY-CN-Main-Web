<template>
  <nav
    ref="navbarElement"
    :class="[
      isCompact ? 'navbar-shell--compact h-[54px]' : 'h-[68px]',
      'navbar-shell fixed inset-x-0 top-0 z-[1030] border-b border-slate-900/10 bg-[rgba(244,248,251,0.9)] shadow-[0_10px_28px_rgba(17,19,25,0.05)] backdrop-blur-[22px] backdrop-saturate-[1.25] transition-[height,background,box-shadow] duration-200'
    ]"
    @keydown.esc.stop="handleEscape"
    @focusout="handleFocusOut"
  >
    <div class="page-container relative flex h-full items-center justify-between gap-3">
      <router-link class="inline-flex items-center text-[var(--portal-ink)]" to="/" @click="handleInternalNavigation('/')">
        <span class="brand-lockup">
          <strong class="brand-name" :class="{ 'brand-name--compact': isCompact }">RELAY-CN</strong>
          <small class="brand-subtitle" :class="{ 'brand-subtitle--compact': isCompact }">
            {{ t('nav.brandSubtitle') }}
          </small>
        </span>
      </router-link>

      <button
        ref="menuButton"
        class="inline-flex h-11 w-11 appearance-none cursor-pointer items-center justify-center rounded-lg border border-slate-900/10 bg-transparent p-0 text-[var(--portal-ink)] transition hover:border-[var(--portal-blue)] hover:text-[var(--portal-blue)] lg:hidden"
        type="button"
        aria-controls="header-nav"
        :aria-expanded="isMenuOpen.toString()"
        :aria-label="isMenuOpen ? t('nav.collapse') : t('nav.expand')"
        @click="toggleMenu"
      >
        <span class="flex flex-col gap-1.5" aria-hidden="true">
          <span class="menu-bar block h-0.5 w-5 rounded-full bg-current"></span>
          <span class="menu-bar block h-0.5 w-5 rounded-full bg-current"></span>
          <span class="menu-bar block h-0.5 w-5 rounded-full bg-current"></span>
        </span>
      </button>

      <!-- 顶栏滤镜限制子菜单的背景采样；菜单使用同色实底，避免正文透出。 -->
      <div
        ref="navPanel"
        id="header-nav"
        :inert="isMobile && !isMenuOpen"
        :class="[
          isMenuOpen ? 'nav-panel nav-panel--open' : 'nav-panel',
          'absolute left-0 right-0 top-full !mt-3 flex flex-col gap-1 rounded-lg border !border-slate-900/10 bg-[rgb(244,248,251)] !p-3 shadow-[0_18px_44px_rgba(17,19,25,0.14)] lg:static lg:!mt-0 lg:flex-1 lg:flex-row lg:items-center lg:justify-end lg:!border-0 lg:bg-transparent lg:!p-0 lg:shadow-none'
        ]"
      >
        <ul class="m-0 flex list-none w-full flex-col gap-1 p-0 lg:w-auto lg:flex-row lg:items-center lg:justify-end lg:gap-1">
          <li v-for="value in navbarData" :key="value.label">
            <router-link
              :to="value.url"
              class="nav-link block w-full min-h-11 rounded-lg px-3 py-2 text-[13px] font-semibold leading-5 text-[var(--portal-ink-soft)] transition hover:text-[var(--portal-blue)] lg:w-auto lg:min-h-0 lg:rounded-none lg:px-[11px] lg:py-1"
              active-class="!text-[var(--portal-blue)]"
              exact-active-class="!text-[var(--portal-blue)]"
              @click="handleInternalNavigation(value.url)"
            >
              {{ t(value.label) }}
            </router-link>
          </li>
          <li v-for="value in externalLinks" :key="value.label">
            <a
              :href="value.url"
              class="nav-link block w-full min-h-11 rounded-lg px-3 py-2 text-[13px] font-semibold leading-5 text-[var(--portal-ink-soft)] transition hover:text-[var(--portal-blue)] lg:w-auto lg:min-h-0 lg:rounded-none lg:px-[11px] lg:py-1"
              target="_blank"
              rel="noopener noreferrer"
              :aria-label="externalLinkLabel(value.label)"
              @click="closeMenu"
            >
              {{ t(value.label) }}
            </a>
          </li>
          <li v-for="(value, index) in navbarDatas" :key="value.label" class="relative">
            <button
              :ref="(element) => { if (element) dropdownButtons[index] = element; }"
              :class="[
                'flex w-full min-h-11 appearance-none cursor-pointer items-center justify-between rounded-lg border-0 bg-transparent px-3 py-2 text-left text-[13px] font-semibold leading-5 text-[var(--portal-ink-soft)] transition hover:text-[var(--portal-blue)] lg:w-auto lg:min-h-0 lg:rounded-none lg:px-[11px] lg:py-1',
                isDropdownRouteActive(value) ? '!text-[var(--portal-blue)]' : ''
              ]"
              type="button"
              :aria-controls="`header-nav-dropdown-${index}`"
              :aria-expanded="(openDropdown === index).toString()"
              :aria-current="isDropdownRouteActive(value) ? 'true' : undefined"
              aria-haspopup="true"
              @click="toggleDropdown(index)"
            >
              <span>{{ t(value.label) }}</span>
              <span class="nav-caret ml-2 text-[10px] leading-none" aria-hidden="true">▾</span>
            </button>
            <ul
              :id="`header-nav-dropdown-${index}`"
              v-show="openDropdown === index"
              class="nav-dropdown m-0 mt-1 flex list-none flex-col gap-1 rounded-lg border border-slate-900/10 bg-white/95 p-1 shadow-[0_18px_44px_rgba(17,19,25,0.14)] lg:absolute lg:left-0 lg:top-full lg:mt-2 lg:min-w-44"
            >
              <li v-for="valueC in value.children" :key="valueC.label">
                <router-link
                  :to="valueC.url"
                  class="block min-h-11 rounded-md px-3 py-2 text-[13px] font-medium leading-5 text-[var(--portal-ink-soft)] transition hover:bg-[rgba(31,111,235,0.08)] hover:text-[var(--portal-blue)] lg:min-h-0"
                  active-class="!text-[var(--portal-blue)]"
                  exact-active-class="!text-[var(--portal-blue)]"
                  @click="handleInternalNavigation(valueC.url)"
                >
                  {{ t(valueC.label) }}
                </router-link>
              </li>
              <li v-for="valueC in value.externalChildren" :key="valueC.label">
                <a
                  :href="valueC.url"
                  class="block min-h-11 rounded-md px-3 py-2 text-[13px] font-medium leading-5 text-[var(--portal-ink-soft)] transition hover:bg-[rgba(31,111,235,0.08)] hover:text-[var(--portal-blue)] lg:min-h-0"
                  target="_blank"
                  rel="noopener noreferrer"
                  :aria-label="externalLinkLabel(valueC.label)"
                  @click="closeMenu"
                >
                  {{ t(valueC.label) }}
                </a>
              </li>
            </ul>
          </li>
          <li>
            <button
              class="block w-full min-h-11 appearance-none cursor-pointer rounded-lg border-0 bg-transparent px-3 py-2 text-left text-[13px] font-semibold leading-5 text-[var(--portal-muted)] transition hover:text-[var(--portal-blue)] lg:w-auto lg:min-h-0 lg:rounded-none lg:px-[11px] lg:py-1 lg:text-center"
              type="button"
              :aria-label="t('nav.language')"
              @click="handleLanguageToggle"
            >
              {{ locale === 'zh' ? 'EN' : '中文' }}
            </button>
          </li>
          <li>
            <a
              class="inline-flex w-full min-h-11 items-center justify-between rounded-lg px-3 py-2 text-[13px] font-extrabold leading-5 text-[var(--portal-blue)] transition hover:text-[var(--portal-blue)] lg:w-auto lg:min-h-0 lg:rounded-none lg:px-[11px] lg:py-1"
              :href="serviceLinks.console"
              target="_blank"
              rel="noopener noreferrer"
              :aria-label="externalLinkLabel('nav.console')"
              @click="closeMenu"
            >
              {{ t('nav.console') }}
              <span aria-hidden="true">→</span>
            </a>
          </li>
        </ul>
      </div>
    </div>
  </nav>
</template>

<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { serviceLinks } from '../../data/serviceLinks';
import { useI18n } from '../../i18n';
import { createMediaQuery } from '../../mediaQuery.js';

const isCompact = ref(false);
const isMenuOpen = ref(false);
const openDropdown = ref(null);
const navbarElement = ref(null);
const menuButton = ref(null);
const navPanel = ref(null);
const mobileQuery = createMediaQuery('(max-width: 1023.98px)');
/** 缺少媒体查询时按 CSS 的桌面断点判断折叠状态。 */
const isMobileViewport = () => mobileQuery?.matches ?? (window.innerWidth < 1024);
const isMobile = ref(isMobileViewport());
let stopBreakpointListener;
const dropdownButtons = ref([]);
const route = useRoute();
const router = useRouter();
const { locale, t, toggleLocale } = useI18n();

const navbarData = [
  { url: '/', label: 'nav.home' },
  { url: '/About', label: 'nav.about' },
  { url: '/Projects', label: 'nav.projects' },
  { url: '/FriendlyLinks', label: 'nav.links' },
];

const externalLinks = [
  { url: serviceLinks.maps, label: 'nav.maps' },
];

const navbarDatas = [
  {
    label: 'nav.resources',
    children: [
      { url: '/Tos', label: 'nav.tos' },
    ],
    externalChildren: [
      { url: serviceLinks.docs, label: 'nav.docs' },
    ],
  },
];

// 由 Router 统一识别页面，兼容大小写和尾斜杠等价路径。
const isCurrentRoute = (targetPath) => router.resolve(targetPath).name === route.name;
const isDropdownRouteActive = (menu) => menu.children.some((child) => isCurrentRoute(child.url));

const externalLinkLabel = (labelKey) => `${t(labelKey)}${t('common.labelSeparator')}${t('common.newWindowLabel')}`;

const updateNavbarCompact = () => {
  isCompact.value = window.scrollY > 24;
};

const toggleMenu = () => {
  // CSS 可能先于媒体查询通知显示按钮。先同步断点，迟到的通知便不会关掉新菜单。
  handleBreakpointChange();
  isMenuOpen.value = !isMenuOpen.value;
  openDropdown.value = null;
  if (isMenuOpen.value) {
    navPanel.value.scrollTop = 0;
  }
};

const closeMenu = ({ restoreFocus = false } = {}) => {
  const openDropdownIndex = openDropdown.value;
  const menuWasOpen = isMenuOpen.value;
  isMenuOpen.value = false;
  openDropdown.value = null;

  if (!restoreFocus) {
    return;
  }

  nextTick(() => {
    if (menuWasOpen) {
      menuButton.value?.focus();
      return;
    }
    if (openDropdownIndex !== null) {
      dropdownButtons.value[openDropdownIndex]?.focus();
    }
  });
};

const handleEscape = () => closeMenu({ restoreFocus: true });

const handleFocusOut = (event) => {
  if (!navbarElement.value?.contains(event.relatedTarget)) {
    closeMenu();
  }
};

/** 仅在跨越断点时收起菜单，避免手机地址栏伸缩导致菜单意外关闭。 */
const handleBreakpointChange = () => {
  const mobile = isMobileViewport();
  if (mobile === isMobile.value) return;
  isMobile.value = mobile;
  const activeElement = document.activeElement;
  let focusTarget = null;
  // 断点两侧都会隐藏控件：手机隐藏导航，桌面隐藏汉堡和已展开的子菜单。
  if (isMobile.value && navPanel.value?.contains(activeElement)) {
    focusTarget = menuButton.value;
  } else if (!isMobile.value && activeElement === menuButton.value) {
    focusTarget = navPanel.value?.querySelector('.nav-link');
  } else if (!isMobile.value && navPanel.value?.contains(activeElement)
    && activeElement.closest('.nav-dropdown')) {
    focusTarget = dropdownButtons.value[openDropdown.value];
  }
  closeMenu();
  if (focusTarget) {
    nextTick(() => focusTarget.focus());
  }
};

const scrollToPageTop = () => {
  const reduceMotion = typeof window.matchMedia === 'function'
    && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  window.scrollTo({ top: 0, left: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
};

const handleInternalNavigation = (targetPath) => {
  const isCurrentPage = isCurrentRoute(targetPath) && !route.hash && !Object.keys(route.query).length;
  // 重复导航不会触发成功跳转的焦点转移，需在菜单隐藏后返回可见的触发按钮。
  closeMenu({ restoreFocus: isCurrentPage });

  if (isCurrentPage) {
    scrollToPageTop();
  }
};

const toggleDropdown = (index) => {
  handleBreakpointChange();
  openDropdown.value = openDropdown.value === index ? null : index;
};

const handleDocumentPointerDown = (event) => {
  if (!isMenuOpen.value && openDropdown.value === null) {
    return;
  }

  if (navbarElement.value?.contains(event.target)) {
    return;
  }

  closeMenu();
};

const handleLanguageToggle = () => {
  toggleLocale();
  closeMenu({ restoreFocus: isMenuOpen.value });
};

// 浏览器前进/后退等非点击导航不会经过链接处理器，路由变化时直接收起菜单。
watch(() => route.path, () => closeMenu());

onMounted(() => {
  updateNavbarCompact();
  window.addEventListener('scroll', updateNavbarCompact, { passive: true });
  document.addEventListener('pointerdown', handleDocumentPointerDown);
  if (mobileQuery) {
    stopBreakpointListener = mobileQuery.listen(handleBreakpointChange);
  } else {
    window.addEventListener('resize', handleBreakpointChange);
    stopBreakpointListener = () => window.removeEventListener('resize', handleBreakpointChange);
  }
});

onBeforeUnmount(() => {
  window.removeEventListener('scroll', updateNavbarCompact);
  document.removeEventListener('pointerdown', handleDocumentPointerDown);
  stopBreakpointListener?.();
});
</script>

<style>
/* 当前页面/当前分组增加底线标记，避免只靠文字颜色辨识选中状态。
   标记用独立的伪元素而不是 inset box-shadow：阴影会贴着圆角向内勾起，
   在移动端整行和下拉子项上看起来像断掉的描边。 */
#header-nav a[aria-current="page"],
#header-nav button[aria-current="true"] {
  position: relative;
  background-color: rgba(0, 115, 176, 0.04);
}

/* 一级项的底线标记；下拉子项已用浅色底 + 蓝色文字区分，不再叠加底线。 */
#header-nav > ul > li > a[aria-current="page"]::before,
#header-nav > ul > li > button[aria-current="true"]::before {
  content: "";
  position: absolute;
  right: 12px;
  bottom: 0;
  left: 12px;
  height: 2px;
  border-radius: 2px;
  background: var(--portal-blue);
}

@media (min-width: 1024px) {
  /* 桌面端一级项没有圆角，底线铺满整项宽度，作为导航条的一部分。 */
  #header-nav > ul > li > a[aria-current="page"]::before,
  #header-nav > ul > li > button[aria-current="true"]::before {
    right: 0;
    left: 0;
  }
}

/* 移动端折叠面板：收起时用 visibility 延迟切换，保证动画结束后不进入 Tab 序列。 */
.nav-panel {
  opacity: 0;
  visibility: hidden;
  pointer-events: none;
  transform: translateY(-8px);
  transition:
    opacity 0.2s ease,
    transform 0.24s cubic-bezier(0.22, 1, 0.36, 1),
    visibility 0s linear 0.24s;
}

.nav-panel--open {
  opacity: 1;
  visibility: visible;
  pointer-events: auto;
  transform: none;
  transition:
    opacity 0.22s ease,
    transform 0.3s cubic-bezier(0.22, 1, 0.36, 1),
    visibility 0s linear 0s;
}

/* 桌面端导航常驻，不参与折叠动画。 */
@media (min-width: 1024px) {
  .nav-panel {
    opacity: 1;
    visibility: visible;
    pointer-events: auto;
    transform: none;
    transition: none;
  }
}

/* 品牌锁定：滚动到紧凑态时标题缩小、副标题收起，全部走过渡而不是瞬间切换。 */
.brand-lockup {
  display: block;
}

.brand-name {
  display: block;
  font-size: 16px;
  font-weight: 800;
  line-height: 1.15;
  letter-spacing: 0.01em;
  transition:
    font-size 0.24s cubic-bezier(0.22, 1, 0.36, 1),
    letter-spacing 0.24s cubic-bezier(0.22, 1, 0.36, 1);
}

.brand-name--compact {
  font-size: 14px;
  letter-spacing: 0.03em;
}

.brand-subtitle {
  display: block;
  max-height: 14px;
  margin-top: 3px;
  overflow: hidden;
  font-size: 11px;
  line-height: 1;
  color: var(--portal-muted);
  opacity: 1;
  transform: translateY(0);
  transition:
    max-height 0.24s cubic-bezier(0.22, 1, 0.36, 1),
    margin-top 0.24s ease,
    opacity 0.16s ease,
    transform 0.24s cubic-bezier(0.22, 1, 0.36, 1);
}

.brand-subtitle--compact {
  max-height: 0;
  margin-top: 0;
  opacity: 0;
  transform: translateY(-4px);
}

/* 汉堡按钮的边框：<button> 的 UA 默认边框是 outset，配上 1px 宽度会渲染成
   上浅下深的"立体"描边，和页面其它细线不一致；这里显式改成实线。 */
button[aria-controls="header-nav"] {
  border-style: solid;
}

/* 触摸设备没有真正的悬停，点过之后 :hover 会一直挂着，
   让按钮看起来仍停留在高亮态；这里只保留按压反馈。 */
@media (hover: none) {
  button[aria-controls="header-nav"]:hover {
    border-color: rgba(15, 23, 42, 0.1);
    color: var(--portal-ink);
  }

  button[aria-controls="header-nav"]:active {
    border-color: rgba(0, 115, 176, 0.35);
    background-color: rgba(0, 115, 176, 0.06);
    color: var(--portal-blue);
  }
}

/* 汉堡按钮：三条横线收起成叉，中间一条淡出缩短。 */
.menu-bar {
  transform-origin: center;
  transition:
    transform 0.28s cubic-bezier(0.22, 1, 0.36, 1),
    opacity 0.16s ease;
}

button[aria-controls="header-nav"][aria-expanded="true"] .menu-bar:nth-child(1) {
  transform: translateY(8px) rotate(45deg);
}

button[aria-controls="header-nav"][aria-expanded="true"] .menu-bar:nth-child(2) {
  opacity: 0;
  transform: scaleX(0.2);
}

button[aria-controls="header-nav"][aria-expanded="true"] .menu-bar:nth-child(3) {
  transform: translateY(-8px) rotate(-45deg);
}

button[aria-controls="header-nav"][aria-expanded="true"] {
  border-color: rgba(0, 115, 176, 0.35);
  background-color: rgba(0, 115, 176, 0.06);
  color: var(--portal-blue);
}

@keyframes navItemIn {
  from {
    opacity: 0;
    transform: translateY(-6px);
  }

  to {
    opacity: 1;
    transform: none;
  }
}

/* 展开时逐项滑入，形成自上而下的引导；移动端才需要（桌面端导航常驻）。 */
@media (max-width: 1023.98px) {
  /* 100% 跟随顶栏实际高度，横屏或展开子菜单时，末尾选项仍可滚动到达。 */
  .nav-panel {
    max-height: calc(100dvh - 100% - 1.5rem);
    overflow-y: auto;
    overscroll-behavior-y: contain;
  }

  .nav-panel--open > ul > li {
    animation: navItemIn 0.26s cubic-bezier(0.22, 1, 0.36, 1) both;
  }

  .nav-panel--open > ul > li:nth-child(1) {
    animation-delay: 0.02s;
  }

  .nav-panel--open > ul > li:nth-child(2) {
    animation-delay: 0.05s;
  }

  .nav-panel--open > ul > li:nth-child(3) {
    animation-delay: 0.08s;
  }

  .nav-panel--open > ul > li:nth-child(4) {
    animation-delay: 0.11s;
  }

  .nav-panel--open > ul > li:nth-child(5) {
    animation-delay: 0.14s;
  }

  .nav-panel--open > ul > li:nth-child(6) {
    animation-delay: 0.17s;
  }

  .nav-panel--open > ul > li:nth-child(7) {
    animation-delay: 0.2s;
  }

  .nav-panel--open > ul > li:nth-child(n + 8) {
    animation-delay: 0.22s;
  }
}

@keyframes navDropdownIn {
  from {
    opacity: 0;
    transform: translateY(-6px);
  }

  to {
    opacity: 1;
    transform: none;
  }
}

/* 下拉面板每次展开重新播放；v-show 由 display 切换触发动画重播。 */
.nav-dropdown {
  animation: navDropdownIn 0.2s cubic-bezier(0.22, 1, 0.36, 1) both;
}

.nav-dropdown > li {
  animation: navItemIn 0.22s ease both;
}

.nav-dropdown > li:nth-child(2) {
  animation-delay: 0.03s;
}

.nav-dropdown > li:nth-child(3) {
  animation-delay: 0.06s;
}

.nav-dropdown > li:nth-child(n + 4) {
  animation-delay: 0.08s;
}

/* 下拉箭头跟随展开状态翻转。 */
.nav-caret {
  display: inline-block;
  transform-origin: center;
  transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1);
}

button[aria-controls^="header-nav-dropdown"][aria-expanded="true"] .nav-caret {
  transform: rotate(180deg);
}

/* 桌面端导航项的悬停底线：从中间展开，与激活态的实线区分开。 */
@media (min-width: 1024px) {
  .nav-link {
    position: relative;
  }

  .nav-link::after {
    content: "";
    position: absolute;
    left: 11px;
    right: 11px;
    bottom: 0;
    height: 2px;
    border-radius: 999px;
    background: var(--portal-cyan);
    opacity: 0;
    transform: scaleX(0);
    transform-origin: center;
    transition:
      transform 0.26s cubic-bezier(0.22, 1, 0.36, 1),
      opacity 0.2s ease;
  }

  .nav-link:hover::after,
  .nav-link:focus-visible::after {
    opacity: 0.45;
    transform: scaleX(1);
  }

  /* 选中项已有实线标记，悬停线不再叠加。 */
  .nav-link[aria-current="page"]::after {
    display: none;
  }
}

@media (prefers-reduced-motion: reduce) {
  /* 折叠面板的 visibility 延迟需归零，否则关闭后仍有约 240ms 可被读屏/焦点命中 */
  .nav-panel,
  .nav-panel--open,
  .menu-bar {
    transition: none !important;
  }
}
</style>
