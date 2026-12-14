import { createRouter, createWebHistory } from "vue-router";
import {createRouterGuard} from "./guard/index.js";
import routesApp from "./routesApp.js";
import routesError from "./routesError.js";

/** 全站共用的 Web History 路由实例，常规路由在前，未匹配的路径交给 404 页。 */
const router = createRouter({
    history: createWebHistory(),
    routes: [...routesApp, ...routesError],
    /**
     * 优先恢复历史滚动位置。新导航有锚点时为顶栏留出 68 像素，否则回到页面左上角。
     * 启用减少动态时，锚点滚动交给浏览器按 auto 行为处理。
     */
    scrollBehavior(to, from, savedPosition) {
        if (savedPosition) {
            return savedPosition;
        }

        if (to.hash) {
            // 支持 matchMedia 时读取动态效果偏好，缺失时保持默认的平滑滚动。
            const reduceMotion = typeof window.matchMedia === 'function'
                && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
            return {
                el: to.hash,
                top: 68,
                behavior: reduceMotion ? 'auto' : 'smooth',
            };
        }

        return { top: 0, left: 0 };
    },
});
createRouterGuard(router)

export default router
