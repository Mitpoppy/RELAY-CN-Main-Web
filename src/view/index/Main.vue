<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import Footer from "../../components/template/Footer.vue";
import GlobeCoverage from "../../components/GlobeCoverage.vue";
import IconSymbol from "../../components/IconSymbol.vue";
import { serviceLinks } from '../../data/serviceLinks';
import { useI18n } from '../../i18n';

const typedLine = ref('');
const isProviderHovered = ref(false);
const activeNodeKey = ref(null);
let typingTimer = null;
const { locale, t } = useI18n();

const heroTypingText = computed(() => t('home.heroLine'));

const foundationStats = computed(() => [
  { label: t('home.founded'), value: '2021' },
  { label: t('home.team'), value: 'NebulaPause / RELAY-CN', isTeam: true },
]);

const metrics = computed(() => [
  {
    major: t('home.servedPlayersMajor'),
    unit: t('home.servedPlayersUnit'),
    suffix: '+',
    label: t('home.servedPlayers'),
    note: t('home.servedPlayersNote'),
  },
  {
    major: t('home.uplistMajor'),
    unit: t('home.uplistUnit'),
    suffix: '+',
    label: t('home.uplist'),
    note: t('home.uplistNote'),
  },
  {
    major: t('home.roomsMajor'),
    unit: t('home.roomsUnit'),
    suffix: '+',
    label: t('home.rooms'),
    note: t('home.roomsNote'),
  },
]);

const capabilities = computed(() => [
  {
    icon: 'server',
    title: t('home.capabilityServer'),
    text: t('home.capabilityServerText'),
  },
  {
    icon: 'network',
    title: t('home.capabilityLatency'),
    text: t('home.capabilityLatencyText'),
  },
  {
    icon: 'github',
    title: t('home.capabilityProjects'),
    text: t('home.capabilityProjectsText'),
  },
  {
    icon: 'mapSearch',
    title: t('home.capabilityMaps'),
    text: t('home.capabilityMapsText'),
  },
]);

const resourceLinks = computed(() => [
  { title: t('home.docs'), desc: t('home.docsDesc'), url: serviceLinks.docs, icon: 'book' },
  { title: t('home.projects'), desc: t('home.projectsDesc'), to: '/Projects', icon: 'github' },
  { title: t('home.maps'), desc: t('home.mapsDesc'), url: serviceLinks.maps, icon: 'map' },
]);

const externalLinkLabel = (title, desc) => {
  const separator = t('common.labelSeparator');
  return `${title}${separator}${desc.replace(/[。.!！?？]+$/, '')}${separator}${t('common.newWindowLabel')}`;
};

// 球面标记只需要经纬度；地名交给节点列表展示，避免在球面上挤成一团。
const nodePositions = [
  { key: 'chengdu', cityKey: 'home.nodeChengdu', lat: 30.5728, lng: 104.0668 },
  { key: 'beijing', cityKey: 'home.nodeBeijing', lat: 39.9042, lng: 116.4074 },
  { key: 'zhenjiang', cityKey: 'home.nodeZhenjiang', lat: 32.1878, lng: 119.4250 },
  { key: 'shaoxing', cityKey: 'home.nodeShaoxing', lat: 30.0023, lng: 120.5810 },
  { key: 'guangzhou', cityKey: 'home.nodeGuangzhou', lat: 23.1291, lng: 113.2644 },
  { key: 'hong-kong', cityKey: 'home.nodeHongKong', lat: 22.3193, lng: 114.1694 },
];

const nodes = computed(() => nodePositions.map((node) => ({
  ...node,
  city: t(node.cityKey),
})));

const toggleNode = (key) => {
  activeNodeKey.value = activeNodeKey.value === key ? null : key;
};

const providerLogos = [
  { src: new URL('../../assets/image/coop/pccw.a8170082.svg', import.meta.url).href, alt: 'PCCW' },
  { src: new URL('../../assets/image/coop/ntt.43b79005.svg', import.meta.url).href, alt: 'NTT Communications' },
  { src: new URL('../../assets/image/coop/telia.cc774df0.svg', import.meta.url).href, alt: 'Telia' },
  { src: new URL('../../assets/image/coop/he.704c85cf.svg', import.meta.url).href, alt: 'Hurricane Electric' },
  { src: new URL('../../assets/image/coop/cogent.580d5411.svg', import.meta.url).href, alt: 'Cogent Communications' },
  { src: new URL('../../assets/image/coop/ali.02f9c6af.svg', import.meta.url).href, alt: 'Alibaba Cloud' },
  { src: new URL('../../assets/image/coop/tx.bc5549b3.svg', import.meta.url).href, alt: 'Tencent Cloud' },
  { src: new URL('../../assets/image/coop/hw.931deb9e.svg', import.meta.url).href, alt: 'Huawei Cloud' },
  { src: new URL('../../assets/image/coop/ct.81b70eeb.svg', import.meta.url).href, alt: 'China Telecom' },
  { src: new URL('../../assets/image/coop/cm.7c2e6087.svg', import.meta.url).href, alt: 'China Mobile' },
  { src: new URL('../../assets/image/coop/cu.6c7525cd.svg', import.meta.url).href, alt: 'China Unicom' },
];

const providerLogoSize = {
  width: 232,
  height: 82,
};

const providerTickerLogos = [
  ...providerLogos.map((provider) => ({ ...provider, isDuplicate: false })),
  ...providerLogos.map((provider) => ({ ...provider, isDuplicate: true })),
];

const clearHeroTypingTimer = () => {
  if (typingTimer) {
    window.clearInterval(typingTimer);
    typingTimer = null;
  }
};

// 企业门户品牌动效：打字机始终逐字呈现，不因系统减少动态偏好跳过。
const startHeroTyping = () => {
  clearHeroTypingTimer();

  typedLine.value = '';
  let index = 0;
  const text = heroTypingText.value;
  typingTimer = window.setInterval(() => {
    index += 1;
    typedLine.value = text.slice(0, index);
    if (index >= text.length) {
      window.clearInterval(typingTimer);
      typingTimer = null;
    }
  }, 48);
};

onMounted(() => {
  startHeroTyping();
});

watch(locale, () => {
  startHeroTyping();
});

onBeforeUnmount(() => {
  clearHeroTypingTimer();
});
</script>

<template>
  <main id="main-content" class="enterprise-page" tabindex="-1">
    <section class="portal-hero" aria-labelledby="hero-title">
      <div class="hero-backdrop"></div>
      <div class="hero-signal-layer" aria-hidden="true">
        <span></span>
        <span></span>
        <span></span>
      </div>
      <div class="page-container hero-meta" aria-hidden="true">
        <span>{{ t('home.heroIssue') }}</span>
        <span>/</span>
        <span>{{ t('home.heroVolume') }}</span>
      </div>
      <div class="page-container hero-layout">
        <div class="hero-copy">
          <h1 id="hero-title" class="hero-title" :aria-label="`RELAY-CN ${heroTypingText}`">
            <span class="title-kicker">
              <span class="hero-badge" aria-hidden="true"></span>
              <span>— 01 / {{ t('home.heroKicker') }}</span>
            </span>
            <span class="title-main">RELAY-CN</span>
            <span class="typing-line" aria-hidden="true">
              <span class="typing-reserve">{{ heroTypingText }}<span class="typing-caret"></span></span>
              <span class="typing-text">{{ typedLine }}<span class="typing-caret"></span></span>
            </span>
          </h1>
          <p class="hero-lead">
            {{ t('home.heroLead') }}
          </p>
          <div class="hero-actions">
            <a
              class="hero-action hero-action--primary"
              :href="serviceLinks.console"
              target="_blank"
              rel="noopener noreferrer"
              :aria-label="externalLinkLabel(t('home.consoleCta'), t('home.consoleCtaDesc'))"
            >
              {{ t('home.consoleCta') }}
            </a>
            <a
              class="hero-action hero-action--secondary"
              :href="serviceLinks.docs"
              target="_blank"
              rel="noopener noreferrer"
              :aria-label="externalLinkLabel(t('home.docsCta'), t('home.docsCtaDesc'))"
            >
              {{ t('home.docsCta') }}
            </a>
          </div>
          <div class="hero-foundation" role="group" :aria-label="t('home.foundationSummary')">
            <div class="hero-foundation-item" v-for="item in foundationStats" :key="item.label">
              <span>{{ item.label }}</span>
              <strong v-if="item.isTeam" class="foundation-team-value">
                <router-link class="team-entry" to="/About">
                  {{ item.value }}
                  <IconSymbol name="arrowRight" size="16" />
                </router-link>
              </strong>
              <strong v-else>{{ item.value }}</strong>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="metrics-section" :aria-label="t('home.performanceSummary')">
      <div class="page-container metrics-layout">
        <div class="metrics-intro" v-reveal>
          <p class="section-eyebrow">— 02 / {{ t('home.performance') }}</p>
          <h2>{{ t('home.performanceTitle') }}</h2>
          <p>{{ t('home.performanceDesc') }}</p>
        </div>
        <div class="metrics-grid">
          <div
            class="metric-item"
            v-for="(metric, index) in metrics"
            :key="metric.label"
            v-reveal="{ delay: index * 90 }"
          >
            <small>{{ metric.label }}</small>
            <div class="metric-value" role="group" :aria-label="`${metric.major}${metric.suffix}${metric.unit}`">
              <div class="metric-number">
                <strong v-count-up>{{ metric.major }}</strong>
                <sup>{{ metric.suffix }}</sup>
              </div>
              <span class="metric-unit">{{ metric.unit }}</span>
            </div>
            <p class="metric-note">{{ metric.note }}</p>
          </div>
        </div>
      </div>
    </section>

    <section class="overflow-hidden bg-[var(--portal-paper)] pt-16 text-[var(--portal-ink)] md:pt-20">
      <div
        class="provider-heading page-container mb-16 flex max-w-[860px] flex-col items-center text-center md:mb-20"
        v-reveal
      >
        <p class="section-eyebrow">— 03 / {{ t('home.partnersEyebrow') }}</p>
        <h2>{{ t('home.partnersTitle') }}</h2>
        <p class="mx-auto mb-0 mt-[7px] max-w-[740px] text-xs leading-[1.62] text-[var(--portal-muted)]">
          {{ t('home.partnersDesc') }}
        </p>
      </div>
      <div
        class="provider-ticker"
        role="group"
        :class="{ 'provider-ticker--paused': isProviderHovered }"
        :aria-label="t('home.partnersLabel')"
        @pointerenter="isProviderHovered = true"
        @pointerleave="isProviderHovered = false"
      >
        <div class="provider-track">
          <span
            class="provider-logo"
            v-for="(provider, index) in providerTickerLogos"
            :key="`${provider.alt}-${index}`"
            :aria-hidden="provider.isDuplicate ? 'true' : undefined"
          >
            <img
              :src="provider.src"
              :alt="provider.isDuplicate ? '' : provider.alt"
              :width="providerLogoSize.width"
              :height="providerLogoSize.height"
              loading="lazy"
              decoding="async"
              fetchpriority="low"
            >
          </span>
        </div>
      </div>
    </section>

    <section class="portal-section">
      <div class="page-container split-heading" v-reveal>
        <div>
          <p class="section-eyebrow">{{ t('home.serviceEyebrow') }}</p>
          <h2>{{ t('home.serviceTitle') }}</h2>
        </div>
      </div>

      <div class="page-container capability-grid">
        <article
          class="capability-card"
          v-for="(item, index) in capabilities"
          :key="item.title"
          v-reveal="{ delay: index * 80 }"
        >
          <IconSymbol class="capability-icon" :name="item.icon" size="30" />
          <h3>{{ item.title }}</h3>
          <p>{{ item.text }}</p>
        </article>
      </div>
    </section>

    <section class="portal-section portal-section-muted">
      <div class="page-container resource-layout">
        <div class="resource-copy" v-reveal>
          <p class="section-eyebrow">{{ t('home.serviceEntry') }}</p>
          <h2>{{ t('home.serviceEntryTitle') }}</h2>
          <p>
            {{ t('home.serviceEntryDesc') }}
          </p>
        </div>
        <div class="resource-list">
          <component
            :is="link.to ? 'router-link' : 'a'"
            class="resource-link"
            v-for="(link, index) in resourceLinks"
            :key="link.title"
            v-bind="link.to ? { to: link.to } : {
              href: link.url, target: '_blank', rel: 'noopener noreferrer',
              'aria-label': externalLinkLabel(link.title, link.desc),
            }"
            v-reveal="{ delay: index * 70 }"
          >
            <IconSymbol class="resource-icon" :name="link.icon" size="28" />
            <span>
              <strong>{{ link.title }}</strong>
              <small>{{ link.desc }}</small>
            </span>
            <IconSymbol class="resource-open-icon" :name="link.to ? 'arrowRight' : 'open'" size="22" />
          </component>
        </div>
      </div>
    </section>

    <section class="portal-section">
      <div class="page-container network-layout">
        <div v-reveal>
          <p class="section-eyebrow">{{ t('home.network') }}</p>
          <h2>{{ t('home.networkTitle') }}</h2>
          <p>
            {{ t('home.networkDesc') }}
          </p>
          <ul class="node-list">
            <li v-for="node in nodes" :key="node.key">
              <button
                type="button"
                class="node-chip"
                :class="{ 'is-active': activeNodeKey === node.key }"
                :aria-pressed="(activeNodeKey === node.key).toString()"
                @click="toggleNode(node.key)"
              >
                <span class="node-chip-dot" aria-hidden="true"></span>{{ node.city }}
              </button>
            </li>
          </ul>
        </div>
        <div class="topology-map" aria-hidden="true" v-reveal="{ delay: 90 }">
          <GlobeCoverage :markers="nodes" :focused-key="activeNodeKey" @select-node="toggleNode" />
        </div>
      </div>
    </section>

  </main>

  <Footer></Footer>
</template>

<style scoped>
/* 均衡章节标题的换行，避免窄屏末行只剩一个汉字。 */
h2 {
  text-wrap: balance;
}

/* 完整文案预留换行高度，打字过程中按钮和后续内容保持位置稳定。 */
.typing-line {
  display: grid;
  max-width: 760px;
}

.typing-reserve,
.typing-text {
  grid-area: 1 / 1;
}

.typing-reserve {
  visibility: hidden;
  color: var(--portal-blue);
  font-size: 22px;
  line-height: 1.5;
  font-weight: 700;
}

@media (max-width: 640px) {
  .typing-reserve {
    font-size: 15px;
  }
}

.team-entry {
  display: inline-flex;
  min-height: 44px;
  align-items: center;
  gap: 8px;
}

.team-entry svg,
.team-entry:hover {
  color: var(--portal-blue);
}
</style>
