<script setup>
import { computed } from "vue";
import Footer from "../../components/template/Footer.vue";
import IconSymbol from '../../components/IconSymbol.vue';
import { serviceLinks } from '../../data/serviceLinks';
import { useI18n } from '../../i18n';

const { t } = useI18n();

const stats = computed(() => [
  { value: '2021', label: t('home.founded') },
  { value: '8+', label: t('about.nodes') },
  { value: t('home.servedPlayersValue'), label: t('home.servedPlayers') },
]);

const workAreas = computed(() => [
  {
    icon: 'server',
    title: t('about.multiplayer'),
    text: t('about.multiplayerText'),
  },
  {
    icon: 'map',
    title: t('about.creation'),
    text: t('about.creationText'),
  },
  {
    icon: 'network',
    title: t('about.engineering'),
    text: t('about.engineeringText'),
  },
]);
</script>

<template>
  <main id="main-content" class="subpage" tabindex="-1">
    <section class="subpage-hero">
      <div class="page-container subpage-hero-grid">
        <div v-reveal>
          <p class="section-eyebrow">{{ t('about.eyebrow') }}</p>
          <h1>{{ t('about.title') }}</h1>
          <p>
            {{ t('about.desc') }}
          </p>
        </div>
        <div class="subpage-panel" role="group" :aria-label="t('about.panelLabel')" v-reveal="{ delay: 90 }">
          <span>{{ t('about.panelLabel') }}</span>
          <strong>{{ t('about.panelValue') }}</strong>
          <p>{{ t('about.panelText') }}</p>
          <router-link to="/Projects" class="team-link">
            {{ t('about.browseProjects') }}
            <IconSymbol name="arrowRight" size="18" />
          </router-link>
        </div>
      </div>
    </section>

    <section class="subpage-metrics" :aria-label="t('about.metricsSummary')">
      <div class="page-container subpage-metric-grid">
        <div v-for="(stat, index) in stats" :key="stat.label" v-reveal="{ delay: index * 80 }">
          <span v-count-up.scroll>{{ stat.value }}</span>
          <p>{{ stat.label }}</p>
        </div>
      </div>
    </section>

    <section class="portal-section">
      <div class="page-container split-heading" v-reveal>
        <div>
          <h2>{{ t('about.workTitle') }}</h2>
        </div>
        <p>
          {{ t('about.workDesc') }}
        </p>
      </div>
      <div class="page-container capability-grid about-principles">
        <article
          class="capability-card"
          v-for="(item, index) in workAreas"
          :key="item.title"
          v-reveal="{ delay: index * 80 }"
        >
          <IconSymbol class="capability-icon" :name="item.icon" size="28" />
          <h3>{{ item.title }}</h3>
          <p>{{ item.text }}</p>
        </article>
      </div>
    </section>

    <section class="portal-section portal-section-muted" aria-labelledby="team-contact">
      <div class="page-container split-heading">
        <div v-reveal>
          <h2 id="team-contact">{{ t('about.contactTitle') }}</h2>
          <p class="team-contact-copy">{{ t('about.contactText') }}</p>
        </div>
        <dl class="team-contacts" v-reveal="{ delay: 80 }">
          <div>
            <dt>{{ t('about.contactPerson') }}</dt>
            <dd><a href="https://github.com/deng-rui">Dr <IconSymbol name="open" size="15" /></a></dd>
          </div>
          <div>
            <dt>{{ t('about.email') }}</dt>
            <dd><a :href="serviceLinks.email">dr@der.kim</a></dd>
          </div>
          <div>
            <dt>{{ t('about.organization') }}</dt>
            <dd><a :href="serviceLinks.github">RELAY-CN <IconSymbol name="open" size="15" /></a></dd>
          </div>
        </dl>
      </div>
    </section>
  </main>

  <Footer></Footer>
</template>

<style scoped>
/* 关于页的指标、工作介绍与联系方式就近维护，沿用全站色彩和断点。 */
.subpage-metrics {
  border-bottom: 1px solid var(--portal-line);
  background: var(--portal-paper);
}

.subpage-metric-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.subpage-metric-grid > div {
  min-height: 118px;
  padding: 24px 22px;
  border-right: 1px solid var(--portal-line);
  background: transparent;
}

.subpage-metric-grid > div:last-child {
  border-right: 0;
}

.subpage-metric-grid span {
  display: block;
  color: var(--portal-ink);
  font-size: 36px;
  line-height: 1;
  font-weight: 700;
}

.subpage-metric-grid p {
  margin: 12px 0 0;
  color: var(--portal-muted);
  font-size: 13px;
  font-weight: 700;
}

.about-principles {
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin-top: 36px;
}

.team-link,
.team-contacts a {
  display: inline-flex;
  min-height: 44px;
  align-items: center;
  gap: 8px;
  color: var(--portal-blue);
  font-weight: 700;
}

.team-link {
  margin-top: 12px;
}

.team-link:hover,
.team-contacts a:hover {
  text-decoration: underline;
  text-underline-offset: 4px;
}

.portal-section .team-contact-copy {
  max-width: 42ch;
  margin-top: 16px;
}

.team-contacts {
  margin: 0;
  border-top: 1px solid var(--portal-line);
}

.team-contacts > div {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 0 16px;
  border-bottom: 1px solid var(--portal-line);
  padding: 4px 0;
}

.team-contacts dt {
  color: var(--portal-muted);
  font-size: 14px;
}

.team-contacts dd {
  margin: 0;
}

@media (max-width: 991.98px) {
  .about-principles {
    grid-template-columns: 1fr;
  }

  .subpage-metric-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .subpage-metric-grid > div:nth-child(2) {
    border-right: 0;
  }

  .subpage-metric-grid > div:nth-child(-n + 2) {
    border-bottom: 1px solid var(--portal-line);
  }
}

@media (max-width: 640px) {
  .subpage-metric-grid {
    grid-template-columns: 1fr;
  }

  .subpage-metric-grid > div,
  .subpage-metric-grid > div:nth-child(2) {
    min-height: 104px;
    padding: 22px 18px;
    border-right: 0;
    border-bottom: 1px solid var(--portal-line);
  }

  .subpage-metric-grid > div:last-child {
    border-bottom: 0;
  }

  .subpage-metric-grid span {
    font-size: 32px;
  }
}
</style>
