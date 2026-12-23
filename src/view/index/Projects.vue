<script setup>
import { nextTick, onBeforeUnmount, ref } from 'vue';
import Footer from '../../components/template/Footer.vue';
import IconSymbol from '../../components/IconSymbol.vue';
import { serviceLinks } from '../../data/serviceLinks';
import { useI18n } from '../../i18n';
import clientScreenshot from '../../assets/image/projects/libgdx-bridges-over-lava.webp';

const { t, locale } = useI18n();

// 轻量图片灯箱：点击游戏截图放大查看，支持 Esc 与点击遮罩关闭并恢复焦点。
const previewModal = ref(null);
const closeButton = ref(null);
let previewTrigger = null;

const handleLightboxKeydown = (event) => {
  if (event.key === 'Escape') {
    closePreview();
  }
};

const openPreview = (screenshot, event) => {
  previewTrigger = event.currentTarget;
  previewModal.value = screenshot;
  document.addEventListener('keydown', handleLightboxKeydown);
  nextTick(() => closeButton.value?.focus());
};

const closePreview = () => {
  if (!previewModal.value) {
    return;
  }
  previewModal.value = null;
  document.removeEventListener('keydown', handleLightboxKeydown);
  const trigger = previewTrigger;
  previewTrigger = null;
  nextTick(() => trigger?.focus());
};

onBeforeUnmount(() => {
  document.removeEventListener('keydown', handleLightboxKeydown);
});

// 官网只收录已核实的公开仓库。仓库名同时用作链接，两个语言版本共用同一份目录。
const groups = [
  {
    id: 'multiplayer',
    titleKey: 'projects.multiplayer',
    icon: 'server',
    projects: [
      {
        repo: 'IronCore',
        zh: '为服主提供 Java 和原生版本的铁锈战争服务端，可运行自动开局、排位和 RELAY 房间。',
        en: 'A Rusted Warfare server for hosts. Java and native builds support automatic matches, ranked games and RELAY rooms.',
      },
      {
        repo: 'BetterGameList',
        zh: '为玩家提供过滤广告后的房间列表，服主和客户端可通过游戏已有的列表接口接入。',
        en: 'Filters advertising from multiplayer room listings and serves the results through the game’s existing server-list API.',
      },
      {
        repo: 'TimeTaskQuartz',
        zh: '为 IronCore 提供定时任务的 Kotlin 库。开发者可以安排倒计时、固定间隔任务或 Cron 计划。',
        en: 'A Kotlin scheduling library for IronCore. Developers can run countdowns, recurring tasks and cron schedules.',
      },
    ],
  },
  {
    id: 'creation',
    titleKey: 'projects.creation',
    icon: 'map',
    projects: [
      {
        repo: 'TMX-Web-Edit',
        zh: '在浏览器里制作铁锈战争地图。编辑地形和图层、放置单位、配置任务触发器后，可保存为游戏可读取的 TMX 文件。',
        en: 'A browser map editor for Rusted Warfare. Paint terrain, edit layers, place units and set mission triggers, then save a playable TMX map.',
      },
      {
        repo: 'RustedWarfare-For-libGDX',
        name: 'Rusted Warfare · libGDX',
        screenshot: {
          src: clientScreenshot,
          // 原仓库的固定版本保留了地图名称、平台和截图上下文。
          source: `${serviceLinks.github}/RustedWarfare-For-libGDX/blob/2749c5875c6eee461bc7693eeaeee0c9cf0dc0f6/docs/images/linux-bridges-over-lava.png`,
        },
        zh: '使用 libGDX 承载铁锈战争 1.15 的桌面和 Android 客户端，复用游戏逻辑与地图，提供选图、建房和对局界面。',
        en: 'Runs the Rusted Warfare 1.15 client on desktop and Android with libGDX, reusing game logic and maps for map selection, lobbies and matches.',
      },
    ],
  },
  {
    id: 'engineering',
    titleKey: 'projects.engineering',
    icon: 'network',
    projects: [
      {
        repo: 'RustedWarfare-Base-Engine',
        name: 'Rusted Warfare Base Engine',
        zh: '开发中的 C17 数值内核，已实现单位移动、碰撞、地形和寻路，可通过 C 接口嵌入其他程序。',
        en: 'An embeddable C17 simulation core in development. Its C interface exposes unit movement, collisions, terrain and pathfinding.',
      },
      {
        repo: 'RustedWarfare-Framework-Api',
        name: 'Rusted Warfare Framework API',
        zh: '为客户端提供游戏命令、状态快照和渲染接口，方便开发者替换界面或接入新的显示后端。',
        en: 'Exposes game commands, state snapshots and rendering interfaces so developers can replace the UI or connect a rendering backend.',
      },
      {
        repo: 'Devil',
        zh: '为桌面和 Android 版本的类、方法和字段建立有据可查的名称映射，帮助开发者对照不同版本。',
        en: 'Maps classes, methods and fields to readable names across desktop and Android versions, with evidence for each match.',
      },
      {
        repo: 'ASM-Framework',
        zh: '用 Kotlin 注解编写 JVM 字节码补丁，并支持在 class、JAR 和 DEX 文件中重定向静态调用。',
        en: 'Defines JVM bytecode patches with Kotlin annotations and redirects static calls in class, JAR and DEX files.',
      },
    ],
  },
];

</script>

<template>
  <main id="main-content" class="subpage" tabindex="-1">
    <header class="subpage-hero projects-hero">
      <div class="page-container" v-reveal>
        <h1>{{ t('projects.title') }}</h1>
        <p>{{ t('projects.intro') }}</p>
        <a class="catalogue-link" :href="serviceLinks.publicRepos">
          {{ t('projects.allRepos') }}
          <IconSymbol name="open" size="17" />
        </a>
      </div>
    </header>

    <div class="page-container project-directory">
      <section
        v-for="group in groups"
        :key="group.id"
        class="project-group"
        :aria-labelledby="`heading-${group.id}`"
      >
        <header class="group-heading" v-reveal>
          <IconSymbol :name="group.icon" size="26" />
          <h2 :id="`heading-${group.id}`">{{ t(group.titleKey) }}</h2>
        </header>
        <ul class="project-list">
          <li v-for="project in group.projects" :key="project.repo" v-reveal>
            <a class="project-link" :href="`${serviceLinks.github}/${project.repo}`">
              <div>
                <h3>{{ project.name ?? project.repo }}</h3>
                <p>{{ project[locale] }}</p>
              </div>
              <IconSymbol class="project-link-icon" name="open" size="18" />
            </a>
            <figure v-if="project.screenshot" class="client-preview">
              <button
                type="button"
                class="client-preview-trigger"
                :aria-label="`${t('projects.imageCaption')} — ${t('projects.zoomHint')}`"
                @click="openPreview(project.screenshot, $event)"
              >
                <img :src="project.screenshot.src" :alt="t('projects.imageAlt')" width="1024" height="640" loading="lazy" decoding="async">
                <span class="client-preview-badge" aria-hidden="true">{{ t('projects.zoomHint') }}</span>
              </button>
              <figcaption>
                <span>{{ t('projects.imageCaption') }}</span>
                <a :href="project.screenshot.source">
                  {{ t('projects.imageSource') }}
                  <IconSymbol name="open" size="14" />
                </a>
              </figcaption>
            </figure>
          </li>
        </ul>
      </section>
    </div>
  </main>
  <Teleport to="body">
    <div
      v-if="previewModal"
      class="lightbox-backdrop"
      role="dialog"
      aria-modal="true"
      :aria-label="t('projects.imageCaption')"
      @click.self="closePreview"
    >
      <div class="lightbox-dialog">
        <button
          ref="closeButton"
          type="button"
          class="lightbox-close"
          :aria-label="t('projects.closePreview')"
          @click="closePreview"
        >
          ×
        </button>
        <img :src="previewModal.src" :alt="t('projects.imageAlt')" width="1024" height="640">
        <p class="lightbox-caption">{{ t('projects.imageCaption') }}</p>
      </div>
    </div>
  </Teleport>
  <Footer />
</template>

<style scoped>
.projects-hero {
  padding-block: clamp(42px, 6vw, 76px);
}

.projects-hero .page-container {
  position: relative;
}

.catalogue-link,
.client-preview figcaption a {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  color: var(--portal-blue);
  font-weight: 700;
}

.catalogue-link {
  margin-top: 16px;
}

.catalogue-link:hover,
.client-preview figcaption a:hover {
  text-decoration: underline;
  text-underline-offset: 4px;
}

.client-preview {
  margin: 6px 0 4px;
}

.client-preview-trigger {
  position: relative;
  display: block;
  width: 100%;
  padding: 0;
  overflow: hidden;
  border: 1px solid var(--portal-line);
  border-radius: 10px;
  background: #0d141d;
  box-shadow: 0 14px 36px rgba(17, 19, 25, 0.1);
  cursor: zoom-in;
  transition:
    border-color 0.24s ease,
    box-shadow 0.28s cubic-bezier(0.22, 1, 0.36, 1),
    transform 0.28s cubic-bezier(0.22, 1, 0.36, 1);
}

.client-preview-trigger:hover {
  border-color: rgba(0, 115, 176, 0.35);
  box-shadow: 0 20px 44px rgba(17, 19, 25, 0.15);
  transform: translateY(-2px);
}

.client-preview img {
  display: block;
  width: 100%;
  height: auto;
  transition: transform 0.36s cubic-bezier(0.22, 1, 0.36, 1);
}

.client-preview-trigger:hover img {
  transform: scale(1.018);
}

.client-preview-badge {
  position: absolute;
  right: 12px;
  bottom: 12px;
  padding: 5px 10px;
  border-radius: 999px;
  background: rgba(16, 24, 40, 0.72);
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.02em;
  backdrop-filter: blur(8px);
  opacity: 0.86;
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.client-preview-trigger:hover .client-preview-badge {
  opacity: 1;
  transform: translateY(-1px);
}

.client-preview figcaption {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0 12px;
  padding: 6px 2px 2px;
  color: var(--portal-ink-soft);
  font-size: 13px;
  line-height: 1.5;
}

.project-directory {
  padding-block: clamp(36px, 5vw, 64px);
}

.project-group {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 2fr);
  gap: clamp(24px, 5vw, 72px);
  align-items: start;
  padding-block: 32px;
  border-top: 1px solid var(--portal-line);
}

.group-heading {
  display: flex;
  align-items: center;
  gap: 12px;
}

.group-heading svg,
.project-link-icon {
  flex: none;
  color: var(--portal-blue);
}

.group-heading h2 {
  margin: 0;
  color: var(--portal-ink);
  font-size: 28px;
  line-height: 1.18;
}

.project-list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.project-list li + li {
  border-top: 1px solid var(--portal-line);
}

.project-link {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: baseline;
  gap: 16px;
  min-height: 44px;
  padding: 18px 10px;
  border-radius: var(--portal-radius);
  overflow-wrap: anywhere;
  transition: background-color 0.22s ease, color 0.22s ease;
}

.project-link > div,
.project-link-icon {
  transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1), color 0.22s ease;
}

.project-link:hover,
.project-link:focus-visible {
  background: rgba(0, 115, 176, 0.045);
  color: var(--portal-blue);
}

.project-link:hover > div {
  transform: translateX(4px);
}

.project-link:hover .project-link-icon {
  transform: translate(2px, -2px);
}
.project-link h3 {
  margin: 0;
  font-size: 19px;
  line-height: 1.3;
}

.project-link p {
  max-width: 70ch;
  margin: 6px 0 0;
  color: var(--portal-ink-soft);
  font-size: 15px;
  line-height: 1.7;
}

@media (max-width: 767px) {
  .group-heading h2 {
    font-size: 22px;
  }

  .project-group {
    grid-template-columns: minmax(0, 1fr);
    gap: 10px;
    padding-block: 24px;
  }

  .project-link {
    padding-inline: 2px;
  }
}

.lightbox-backdrop {
  position: fixed;
  inset: 0;
  z-index: 1200;
  display: grid;
  place-items: center;
  padding: 20px;
  background: rgba(16, 24, 40, 0.8);
  backdrop-filter: blur(8px);
  animation: lightboxFade 0.18s ease-out;
}

.lightbox-dialog {
  position: relative;
  width: min(100%, 1040px);
  animation: lightboxZoom 0.22s cubic-bezier(0.22, 1, 0.36, 1);
}

.lightbox-dialog img {
  display: block;
  width: 100%;
  height: auto;
  max-height: calc(100dvh - 110px);
  object-fit: contain;
  border-radius: 10px;
  box-shadow: 0 24px 64px rgba(0, 0, 0, 0.45);
}

.lightbox-close {
  position: absolute;
  top: -48px;
  right: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 44px;
  height: 44px;
  border: 1px solid rgba(255, 255, 255, 0.28);
  border-radius: 999px;
  background: rgba(16, 24, 40, 0.65);
  color: #fff;
  font-size: 24px;
  line-height: 1;
  cursor: pointer;
  transition: background-color 0.18s ease, border-color 0.18s ease;
}

.lightbox-close:hover {
  border-color: #fff;
  background: rgba(0, 115, 176, 0.9);
}

.lightbox-caption {
  margin: 12px 0 0;
  text-align: center;
  color: rgba(255, 255, 255, 0.86);
  font-size: 13px;
  font-weight: 600;
}

@keyframes lightboxFade {
  from { opacity: 0; }
  to { opacity: 1; }
}

@keyframes lightboxZoom {
  from {
    opacity: 0;
    transform: scale(0.96);
  }
  to {
    opacity: 1;
    transform: none;
  }
}
</style>
