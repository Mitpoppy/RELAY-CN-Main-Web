<template>
  <div>
    <a class="skip-link" href="#main-content">{{ t('common.skipToContent') }}</a>
    <Navbar v-if="showNavbar"></Navbar>
    <div
      v-if="isRouteLoading"
      class="route-progress"
      role="progressbar"
      :aria-label="t('common.routeLoading')"
    >
      <span></span>
    </div>
    <div v-if="routeLoadError" class="route-error" role="alert">
      <p>{{ t('common.routeLoadError') }}</p>
      <button type="button" @click="reloadPage">
        {{ t('common.reloadPage') }}
      </button>
    </div>
    <router-view v-slot="{ Component, route: activeRoute }">
      <div :key="activeRoute.path" class="page-stage">
        <component :is="Component" />
      </div>
    </router-view>
  </div>
</template>

<script setup>
import { computed, watchEffect } from 'vue';
import { useRoute } from 'vue-router';
import Navbar from "../components/template/Navbar.vue";
import { useI18n } from '../i18n';
import { isRouteLoading, routeLoadError } from '../routes/guard/progress';

const route = useRoute();
const { t } = useI18n();
// 整页重试原目标，同时清除浏览器缓存的失败 import；URL 包含 query、hash 和部署 base。
const reloadPage = () => window.location.assign(routeLoadError.value);

const showNavbar = computed(() => (
  route.name !== undefined && String(route.name).startsWith('Index')
));

const titleKeysByRouteName = {
  'Index-About': 'nav.about',
  'Index-Projects': 'projects.title',
  'Index-FriendlyLinks': 'nav.links',
  'Index-Tos': 'nav.tos',
  '404': 'notFound.title',
};

const descriptionKeysByRouteName = {
  'Index-About': 'about.metaDescription',
  'Index-Projects': 'projects.metaDescription',
  'Index-FriendlyLinks': 'links.metaDescription',
  'Index-Tos': 'tos.metaDescription',
  '404': 'notFound.metaDescription',
};

watchEffect(() => {
  if (typeof document === 'undefined') {
    return;
  }

  // 路由与语言变化时同步浏览器标题，避免子页面沿用首页默认标题。
  const titleKey = titleKeysByRouteName[route.name];
  document.title = titleKey ? `${t(titleKey)} - RELAY-CN` : 'RELAY-CN';
  document.body.classList.toggle('app-no-navbar', !showNavbar.value);

  let metaDescription = document.querySelector('meta[name="description"]');
  if (!metaDescription) {
    metaDescription = document.createElement('meta');
    metaDescription.setAttribute('name', 'description');
    document.head.appendChild(metaDescription);
  }
  const descriptionKey = descriptionKeysByRouteName[route.name] ?? 'common.metaDescription';
  metaDescription.setAttribute('content', t(descriptionKey));
});
</script>
