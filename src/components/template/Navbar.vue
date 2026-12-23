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
        <ul
          ref="navList"
          class="nav-list m-0 flex list-none w-full flex-col gap-1 p-0 lg:w-auto lg:flex-row lg:items-center lg:justify-end lg:gap-1"
          @pointerover="handleNavPointerOver"
          @pointerleave="handleNavPointerLeave"
        >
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
          <li
            v-for="(value, index) in navbarDatas"
            :key="value.label"
            class="relative"
            @pointerenter="handleDropdownPointerEnter(index, $event)"
            @pointerleave="handleDropdownPointerLeave(index, $event)"
          >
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
              @keydown.arrow-down.prevent="openDropdownAndFocus(index, 0)"
            >
              <span>{{ t(value.label) }}</span>
              <span class="nav-caret ml-2 text-[10px] leading-none" aria-hidden="true">▾</span>
            </button>
            <ul
              :id="`header-nav-dropdown-${index}`"
              :ref="(element) => { if (element) dropdownMenus[index] = element; }"
              v-if="openDropdown === index"
              class="nav-dropdown"
              @pointerover="handleDropdownHighlight(index, $event)"
              @focusin="handleDropdownHighlight(index, $event)"
              @pointerleave="clearDropdownHighlight(index)"
              @keydown="handleDropdownKeydown(index, $event)"
            >
              <li class="nav-dropdown-highlight-slot" aria-hidden="true">
                <span
                  :ref="(element) => { if (element) dropdownHighlights[index] = element; }"
                  class="nav-dropdown-highlight"
                ></span>
              </li>
              <li v-for="valueC in value.children" :key="valueC.label">
                <router-link
                  :to="valueC.url"
                  class="nav-dropdown-item"
                  active-class="is-current"
                  exact-active-class="is-current"
                  @click="handleInternalNavigation(valueC.url)"
                >
                  <span class="nav-dropdown-badge" aria-hidden="true">
                    <IconSymbol :name="valueC.icon" size="15" />
                  </span>
                  <span class="nav-dropdown-copy">
                    <strong>{{ t(valueC.label) }}</strong>
                    <small>{{ t(valueC.desc) }}</small>
                  </span>
                  <IconSymbol class="nav-dropdown-trail" name="arrowRight" size="14" />
                </router-link>
              </li>
              <li v-for="valueC in value.externalChildren" :key="valueC.label">
                <a
                  :href="valueC.url"
                  class="nav-dropdown-item"
                  target="_blank"
                  rel="noopener noreferrer"
                  :aria-label="externalLinkLabel(valueC.label)"
                  @click="closeMenu"
                >
                  <span class="nav-dropdown-badge" aria-hidden="true">
                    <IconSymbol :name="valueC.icon" size="15" />
                  </span>
                  <span class="nav-dropdown-copy">
                    <strong>{{ t(valueC.label) }}</strong>
                    <small>{{ t(valueC.desc) }}</small>
                  </span>
                  <IconSymbol class="nav-dropdown-trail nav-dropdown-trail--ext" name="open" size="14" />
                </a>
              </li>
            </ul>
          </li>
          <li class="nav-lang-item">
            <button
              class="nav-lang block w-full min-h-11 appearance-none cursor-pointer rounded-lg border-0 bg-transparent px-3 py-2 text-left text-[13px] font-semibold leading-5 text-[var(--portal-muted)] transition hover:text-[var(--portal-blue)] lg:w-auto lg:min-h-0 lg:rounded-none lg:px-[11px] lg:py-1 lg:text-center"
              type="button"
              :aria-label="t('nav.language')"
              @click="handleLanguageToggle"
            >
              {{ locale === 'zh' ? 'EN' : '中文' }}
            </button>
          </li>
          <li class="nav-cta-item">
            <a
              class="nav-cta inline-flex w-full min-h-11 items-center justify-between gap-6 rounded-lg px-3 py-2 text-[13px] font-extrabold leading-5 text-[var(--portal-blue)] transition hover:text-[var(--portal-blue)] lg:w-auto lg:min-h-0 lg:rounded-none lg:px-[11px] lg:py-1"
              :href="serviceLinks.console"
              target="_blank"
              rel="noopener noreferrer"
              :aria-label="externalLinkLabel('nav.console')"
              @click="closeMenu"
            >
              {{ t('nav.console') }}
              <span class="nav-cta-arrow" aria-hidden="true">→</span>
            </a>
          </li>
          <li class="nav-indicator-slot" aria-hidden="true">
            <span ref="indicator" class="nav-indicator"></span>
          </li>
        </ul>
      </div>
    </div>
  </nav>
</template>

<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import IconSymbol from '../IconSymbol.vue';
import { serviceLinks } from '../../data/serviceLinks';
import { useI18n } from '../../i18n';
import { createMediaQuery } from '../../mediaQuery.js';

const isCompact = ref(false);
const isMenuOpen = ref(false);
const openDropdown = ref(null);
const navbarElement = ref(null);
const menuButton = ref(null);
const navPanel = ref(null);
const navList = ref(null);
const indicator = ref(null);
const mobileQuery = createMediaQuery('(max-width: 1023.98px)');
/** 缺少媒体查询时按 CSS 的桌面断点判断折叠状态。 */
const isMobileViewport = () => mobileQuery?.matches ?? (window.innerWidth < 1024);
const isMobile = ref(isMobileViewport());
let stopBreakpointListener;
const dropdownButtons = ref([]);
const dropdownMenus = ref([]);
const dropdownHighlights = ref([]);
/** 导航内最后获得焦点的元素；断点切换时被隐藏的控件可能已先失焦，用它兜底恢复焦点。 */
let lastFocusedElement = null;
let dropdownCloseTimer = null;
let dropdownHoverOpenedAt = 0;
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
      { url: '/Tos', label: 'nav.tos', desc: 'nav.tosDesc', icon: 'book' },
    ],
    externalChildren: [
      { url: serviceLinks.docs, label: 'nav.docs', desc: 'nav.docsDesc', icon: 'network' },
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

// 桌面端滑动指示线：跟随悬停项移动，离开后回到当前页（与静态底线位置重合，不会重影）
const placeIndicator = (target) => {
  const list = navList.value;
  const mark = indicator.value;
  if (!list || !mark) {
    return;
  }
  if (isMobile.value) {
    mark.classList.remove('is-visible');
    return;
  }
  const item = target || list.querySelector(
    ':scope > li > a[aria-current="page"]',
  );
  if (!item) {
    mark.classList.remove('is-visible');
    return;
  }
  const listRect = list.getBoundingClientRect();
  const itemRect = item.getBoundingClientRect();
  mark.style.setProperty('--nav-indicator-x', `${Math.round(itemRect.left - listRect.left)}px`);
  mark.style.setProperty('--nav-indicator-w', `${Math.round(itemRect.width)}px`);
  mark.classList.add('is-visible');
};

const handleNavPointerOver = (event) => {
  if (isMobile.value) {
    return;
  }
  const item = event.target.closest('li > a.nav-link');
  if (item && navList.value?.contains(item)) {
    placeIndicator(item);
  }
};

const handleNavPointerLeave = () => {
  if (!isMobile.value) {
    placeIndicator();
  }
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
  window.clearTimeout(dropdownCloseTimer);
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
  const focused = document.activeElement;
  // 控件随断点隐藏后，浏览器会先把焦点丢到 body；这种时候用导航内最后的焦点兜底。
  const activeElement = focused && focused !== document.body
    ? focused
    : (navbarElement.value?.contains(lastFocusedElement) ? lastFocusedElement : focused);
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
  nextTick(() => {
    placeIndicator();
    if (focusTarget) {
      focusTarget.focus();
    }
  });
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
  window.clearTimeout(dropdownCloseTimer);
  // 鼠标移上触发悬停展开后紧接着点击按钮，不应把刚打开的菜单反向关掉。
  if (openDropdown.value === index && performance.now() - dropdownHoverOpenedAt < 400) {
    dropdownHoverOpenedAt = 0;
    return;
  }
  openDropdown.value = openDropdown.value === index ? null : index;
  dropdownHoverOpenedAt = 0;
  clearDropdownHighlight(index);
};

/** 桌面端鼠标悬停自动展开（忽略触摸指针，避免手机点击与悬停冲突）。 */
const handleDropdownPointerEnter = (index, event) => {
  if (isMobile.value || event.pointerType !== 'mouse') {
    return;
  }
  window.clearTimeout(dropdownCloseTimer);
  if (openDropdown.value !== index) {
    dropdownHoverOpenedAt = performance.now();
  }
  openDropdown.value = index;
};

const handleDropdownPointerLeave = (index, event) => {
  if (isMobile.value || event.pointerType !== 'mouse') {
    return;
  }
  window.clearTimeout(dropdownCloseTimer);
  // 留 140ms 缓冲，避免鼠标斜移进面板或经过触发器间隙时误关闭。
  dropdownCloseTimer = window.setTimeout(() => {
    if (openDropdown.value === index) {
      openDropdown.value = null;
      clearDropdownHighlight(index);
    }
  }, 140);
};

/** 桌面/键盘：从触发按钮按 ↓ 直接展开下拉并把焦点移到目标项。 */
const openDropdownAndFocus = (index, itemIndex = 0) => {
  handleBreakpointChange();
  window.clearTimeout(dropdownCloseTimer);
  openDropdown.value = index;
  nextTick(() => {
    const items = dropdownMenus.value[index]?.querySelectorAll('.nav-dropdown-item');
    items?.[itemIndex]?.focus();
  });
};

/** 下拉菜单内支持 ↑/↓/Home/End 键盘循环导航。 */
const handleDropdownKeydown = (index, event) => {
  const items = Array.from(dropdownMenus.value[index]?.querySelectorAll('.nav-dropdown-item') || []);
  if (!items.length) {
    return;
  }
  const current = items.indexOf(document.activeElement);
  let nextIndex = -1;
  if (event.key === 'ArrowDown') {
    nextIndex = current < 0 ? 0 : (current + 1) % items.length;
  } else if (event.key === 'ArrowUp') {
    nextIndex = current <= 0 ? items.length - 1 : current - 1;
  } else if (event.key === 'Home') {
    nextIndex = 0;
  } else if (event.key === 'End') {
    nextIndex = items.length - 1;
  }
  if (nextIndex >= 0) {
    event.preventDefault();
    items[nextIndex].focus();
  }
};

/** 下拉菜单内的滑动高亮底板：平滑追踪鼠标悬停或键盘焦点。 */
const handleDropdownHighlight = (index, event) => {
  const menu = dropdownMenus.value[index];
  const highlight = dropdownHighlights.value[index];
  const item = event.target?.closest?.('.nav-dropdown-item');
  if (!menu || !highlight || !item || !menu.contains(item)) {
    return;
  }
  const menuRect = menu.getBoundingClientRect();
  const itemRect = item.getBoundingClientRect();
  highlight.style.setProperty('--dd-y', `${Math.round(itemRect.top - menuRect.top)}px`);
  highlight.style.setProperty('--dd-h', `${Math.round(itemRect.height)}px`);
  highlight.classList.add('is-visible');
};

const clearDropdownHighlight = (index) => {
  dropdownHighlights.value[index]?.classList.remove('is-visible');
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
watch(() => route.path, () => {
  closeMenu();
  nextTick(() => placeIndicator());
});

// 中英文案宽度不同，切换语言后指示线要重新对齐
watch(locale, () => {
  nextTick(() => placeIndicator());
});

let navResizeObserver = null;

onMounted(() => {
  updateNavbarCompact();
  window.addEventListener('scroll', updateNavbarCompact, { passive: true });
  document.addEventListener('pointerdown', handleDocumentPointerDown);
  navbarElement.value?.addEventListener('focusin', (event) => {
    lastFocusedElement = event.target;
  });

  nextTick(() => placeIndicator());
  // 字体加载完成、容器宽度变化（窗口缩放 / 语言切换）后重新对齐
  document.fonts?.ready?.then(() => placeIndicator());
  if (typeof ResizeObserver === 'function' && navList.value) {
    navResizeObserver = new ResizeObserver(() => placeIndicator());
    navResizeObserver.observe(navList.value);
  }
  if (mobileQuery) {
    stopBreakpointListener = mobileQuery.listen(handleBreakpointChange);
  } else {
    window.addEventListener('resize', handleBreakpointChange);
    stopBreakpointListener = () => window.removeEventListener('resize', handleBreakpointChange);
  }
});

onBeforeUnmount(() => {
  window.clearTimeout(dropdownCloseTimer);
  navResizeObserver?.disconnect();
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

/* 移动端一级项的底线标记；桌面端由可滑动的 .nav-indicator 承担同样的标记。 */
@media (max-width: 1023.98px) {
  #header-nav > ul > li > a[aria-current="page"]::before {
    content: "";
    position: absolute;
    right: 12px;
    bottom: 0;
    left: 12px;
    height: 2px;
    border-radius: 2px;
    background: var(--portal-blue);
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
    transform: translateY(-8px) scale(0.97);
  }

  to {
    opacity: 1;
    transform: none;
  }
}

/* 下拉面板每次展开重新播放；v-show 由 display 切换触发动画重播。 */
.nav-dropdown {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin: 6px 0 2px;
  padding: 6px 6px 6px 10px;
  list-style: none;
  border-left: 2px solid rgba(0, 115, 176, 0.24);
  border-radius: 0 10px 10px 0;
  background: rgba(0, 115, 176, 0.035);
  transform-origin: top center;
  animation: navDropdownIn 0.22s cubic-bezier(0.22, 1, 0.36, 1) both;
}

@media (min-width: 1024px) {
  .nav-dropdown {
    position: absolute;
    top: calc(100% + 10px);
    right: -10px;
    min-width: 248px;
    margin: 0;
    padding: 6px;
    border: 1px solid rgba(15, 23, 42, 0.09);
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.96);
    box-shadow:
      0 4px 12px rgba(17, 19, 25, 0.06),
      0 20px 48px rgba(17, 19, 25, 0.14);
    backdrop-filter: blur(20px) saturate(1.3);
  }

  /* 顶部指向「资源」按钮的精致小三角 */
  .nav-dropdown::before {
    content: "";
    position: absolute;
    top: -6px;
    right: 30px;
    width: 10px;
    height: 10px;
    border-top: 1px solid rgba(15, 23, 42, 0.09);
    border-left: 1px solid rgba(15, 23, 42, 0.09);
    background: rgba(255, 255, 255, 0.98);
    transform: rotate(45deg);
  }
}

.nav-dropdown-highlight-slot {
  position: absolute;
  inset: 0;
  pointer-events: none;
  z-index: 0;
}

.nav-dropdown-highlight {
  position: absolute;
  top: 0;
  right: 6px;
  left: 6px;
  height: var(--dd-h, 0px);
  border-radius: 8px;
  background: rgba(0, 115, 176, 0.075);
  opacity: 0;
  transform: translateY(var(--dd-y, 0px));
  transition:
    transform 0.22s cubic-bezier(0.22, 1, 0.36, 1),
    height 0.22s cubic-bezier(0.22, 1, 0.36, 1),
    opacity 0.16s ease;
}

.nav-dropdown-highlight.is-visible {
  opacity: 1;
}

.nav-dropdown > li:not(.nav-dropdown-highlight-slot) {
  position: relative;
  z-index: 1;
  animation: navItemIn 0.22s cubic-bezier(0.22, 1, 0.36, 1) both;
}

.nav-dropdown > li:nth-child(2) {
  animation-delay: 0.02s;
}

.nav-dropdown > li:nth-child(3) {
  animation-delay: 0.055s;
}

.nav-dropdown > li:nth-child(n + 4) {
  animation-delay: 0.08s;
}

.nav-dropdown-item {
  display: grid;
  grid-template-columns: 32px minmax(0, 1fr) 16px;
  align-items: center;
  gap: 11px;
  min-height: 44px;
  padding: 9px 10px;
  border-radius: 8px;
  color: var(--portal-ink-soft);
  transition: color 0.18s ease;
}

.nav-dropdown-item:hover,
.nav-dropdown-item:focus-visible,
.nav-dropdown-item.is-current {
  color: var(--portal-blue);
}

.nav-dropdown-item:focus-visible {
  outline: 2px solid var(--portal-blue);
  outline-offset: -2px;
  border-radius: 8px;
}

.nav-dropdown-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: rgba(15, 23, 42, 0.045);
  color: var(--portal-blue);
  transition:
    background-color 0.2s ease,
    transform 0.22s cubic-bezier(0.22, 1, 0.36, 1);
}

.nav-dropdown-item:hover .nav-dropdown-badge,
.nav-dropdown-item:focus-visible .nav-dropdown-badge,
.nav-dropdown-item.is-current .nav-dropdown-badge {
  background: rgba(0, 115, 176, 0.12);
  transform: scale(1.04);
}

.nav-dropdown-copy {
  min-width: 0;
}

.nav-dropdown-copy strong {
  display: block;
  font-size: 13px;
  font-weight: 700;
  line-height: 1.3;
  color: var(--portal-ink);
  transition: color 0.18s ease;
}

.nav-dropdown-item:hover .nav-dropdown-copy strong,
.nav-dropdown-item:focus-visible .nav-dropdown-copy strong,
.nav-dropdown-item.is-current .nav-dropdown-copy strong {
  color: var(--portal-blue);
}

.nav-dropdown-copy small {
  display: block;
  margin-top: 2px;
  font-size: 11px;
  font-weight: 500;
  line-height: 1.35;
  color: var(--portal-muted);
}

.nav-dropdown-trail {
  color: rgba(102, 112, 133, 0.55);
  transition:
    transform 0.22s cubic-bezier(0.22, 1, 0.36, 1),
    color 0.18s ease;
}

.nav-dropdown-item:hover .nav-dropdown-trail,
.nav-dropdown-item:focus-visible .nav-dropdown-trail {
  color: var(--portal-blue);
  transform: translateX(3px);
}

.nav-dropdown-item:hover .nav-dropdown-trail--ext,
.nav-dropdown-item:focus-visible .nav-dropdown-trail--ext {
  transform: translate(2px, -2px);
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

/* 滑动指示线只服务桌面导航，移动端菜单用每项自己的底线标记。 */
.nav-indicator-slot {
  display: none;
}

/* 桌面端：滑动指示线 —— 悬停时移到悬停项，离开后回到当前页，切换页面时从旧项滑到新项。 */
@media (min-width: 1024px) {
  .nav-list {
    position: relative;
  }

  .nav-indicator-slot {
    display: block;
    position: absolute;
    inset: 0;
    pointer-events: none;
  }

  .nav-indicator {
    position: absolute;
    bottom: 0;
    left: 0;
    width: var(--nav-indicator-w, 0px);
    height: 2px;
    border-radius: 2px;
    background: var(--portal-blue);
    transform: translateX(var(--nav-indicator-x, 0px));
    opacity: 0;
    pointer-events: none;
    transition:
      transform 0.34s cubic-bezier(0.22, 1, 0.36, 1),
      width 0.34s cubic-bezier(0.22, 1, 0.36, 1),
      opacity 0.18s ease;
  }

  .nav-indicator.is-visible {
    opacity: 1;
  }

  /* 控制台入口：浅色描边按钮，悬停填充为实心 */
  #header-nav .nav-cta {
    gap: 8px;
    border: 1px solid rgba(0, 115, 176, 0.22);
    border-radius: 8px;
    background: rgba(0, 115, 176, 0.06);
    padding: 5px 12px;
  }

  #header-nav .nav-cta:hover {
    border-color: var(--portal-blue);
    background: var(--portal-blue);
    color: #fff;
  }

  #header-nav .nav-cta-arrow {
    transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1);
  }

  #header-nav .nav-cta:hover .nav-cta-arrow {
    transform: translateX(3px);
  }

  /* 语言切换：和小按钮对齐的镂空样式 */
  #header-nav .nav-lang {
    min-width: 40px;
    border: 1px solid var(--portal-line);
    border-radius: 8px;
    padding: 5px 10px;
  }

  #header-nav .nav-lang:hover {
    border-color: var(--portal-blue);
  }
}

/* 移动端：语言项上方加分隔线，控制台入口做成整行主按钮 */
@media (max-width: 1023.98px) {
  .nav-lang-item {
    margin-top: 4px;
    padding-top: 4px;
    border-top: 1px solid var(--portal-line);
  }

  #header-nav .nav-cta {
    justify-content: center;
    gap: 6px;
    background: var(--portal-blue);
    color: #fff;
  }

  #header-nav .nav-cta:hover {
    color: #fff;
  }
}

/* 紧凑态：滚动后阴影略加强，与正文分层更清楚 */
nav.navbar-shell.navbar-shell--compact {
  box-shadow: 0 12px 32px rgba(17, 19, 25, 0.09);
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
