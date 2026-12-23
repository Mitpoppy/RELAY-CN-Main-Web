<script setup>
import Footer from "../../components/template/Footer.vue";
import IconSymbol from "../../components/IconSymbol.vue";
import { computed } from 'vue';
import { serviceLinks } from '../../data/serviceLinks';
import { useI18n } from '../../i18n';

const { t } = useI18n();

const links = computed(() => [
  {
    name: t('links.fancyName'),
    url: 'https://rust.someo.top/',
    desc: t('links.fancyDesc'),
    mark: 'FC',
    markTone: 'sky',
  },
  {
    name: t('links.rankName'),
    url: 'https://xmrank.someo.top/',
    desc: t('links.rankDesc'),
    mark: 'RC',
    markTone: 'green',
  },
  {
    name: t('links.simpCloudName'),
    url: 'https://v2.simpcloud.cn/',
    desc: t('links.simpCloudDesc'),
    mark: 'SC',
    markTone: 'amber',
  },
  {
    name: t('links.githubName'),
    url: serviceLinks.github,
    desc: t('links.githubDesc'),
    mark: 'GH',
    markTone: 'slate',
  },
  {
    name: t('links.mapsName'),
    url: serviceLinks.maps,
    desc: t('links.mapsDesc'),
    mark: 'MP',
    markTone: 'teal',
  },
  {
    name: t('links.docsName'),
    url: serviceLinks.docs,
    desc: t('links.docsDesc'),
    mark: 'DOC',
    markTone: 'violet',
  },
]);

const externalLinkLabel = (name, desc) => {
  const separator = t('common.labelSeparator');
  return `${name}${separator}${desc.replace(/[。.!！?？]+$/, '')}${separator}${t('common.newWindowLabel')}`;
};
</script>

<template>
  <main id="main-content" class="subpage" tabindex="-1">
    <section class="subpage-hero links-hero">
      <div class="page-container links-hero-inner" v-reveal>
        <p class="section-eyebrow">{{ t('links.resources') }}</p>
        <h1>{{ t('links.title') }}</h1>
        <p>{{ t('links.desc') }}</p>
      </div>
    </section>

    <section class="portal-section links-section">
      <div class="page-container split-heading">
        <div v-reveal>
          <p class="section-eyebrow">{{ t('links.directory') }}</p>
          <h2>{{ t('links.directoryTitle') }}</h2>
        </div>
        <p v-reveal="{ delay: 80 }">
          {{ t('links.directoryDesc') }}
        </p>
      </div>

      <div class="page-container links-grid">
        <a
          v-for="(link, index) in links"
          :key="link.name"
          v-reveal="{ delay: index * 60 }"
          class="link-card"
          :href="link.url"
          target="_blank"
          rel="noopener noreferrer"
          :aria-label="externalLinkLabel(link.name, link.desc)"
        >
          <span class="link-card-mark">
            <span :class="['link-mark__badge', `link-mark__badge--${link.markTone}`]" aria-hidden="true">
              {{ link.mark }}
            </span>
          </span>
          <span class="link-card-body">
            <strong>{{ link.name }}</strong>
            <small>{{ link.desc }}</small>
          </span>
          <IconSymbol class="link-open-icon" name="open" size="18" />
        </a>
      </div>
    </section>
  </main>

  <Footer></Footer>
</template>

<style scoped>
.links-hero-inner {
  position: relative;
  z-index: 1;
}

.links-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-top: 40px;
}

.link-card {
  position: relative;
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr) 18px;
  align-items: center;
  gap: 16px;
  min-height: 118px;
  padding: 20px;
  border: 1px solid var(--portal-line);
  border-radius: var(--portal-radius);
  background: rgba(251, 253, 255, 0.78);
  color: inherit;
  transition:
    border-color 0.22s ease,
    background-color 0.22s ease,
    box-shadow 0.26s cubic-bezier(0.22, 1, 0.36, 1),
    transform 0.26s cubic-bezier(0.22, 1, 0.36, 1);
}

.link-card:hover,
.link-card:focus-visible {
  border-color: rgba(0, 115, 176, 0.34);
  background: rgba(251, 253, 255, 0.98);
  box-shadow: 0 14px 32px rgba(17, 19, 25, 0.08);
  transform: translateY(-2px);
}

.link-card-mark {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
}

.link-card-body {
  min-width: 0;
}

.link-card-body strong {
  display: block;
  color: var(--portal-ink);
  font-size: 16px;
  font-weight: 700;
  line-height: 1.3;
  transition: color 0.2s ease;
}

.link-card:hover .link-card-body strong {
  color: var(--portal-blue);
}

.link-card-body small {
  display: block;
  margin-top: 6px;
  color: var(--portal-muted);
  font-size: 13px;
  line-height: 1.5;
}

.link-open-icon {
  transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1), color 0.2s ease;
}

.link-card:hover .link-open-icon {
  color: var(--portal-blue);
  transform: translate(2px, -2px);
}

@media (max-width: 1023.98px) {
  .links-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 639.98px) {
  .links-grid {
    grid-template-columns: 1fr;
    gap: 12px;
    margin-top: 24px;
  }

  .link-card {
    grid-template-columns: 36px minmax(0, 1fr) 18px;
    gap: 12px;
    min-height: 92px;
    padding: 16px;
  }

  .link-card-mark {
    width: 36px;
    height: 36px;
  }
}
</style>
