import {createProgressGuard} from "./progress.js";

/**
 * 为官网路由安装加载进度、失败恢复和切页焦点处理。应在首屏导航前只调用一次。
 *
 * @param {import('vue-router').Router} router 已注册常规页面和 404 页的路由实例。
 * @returns {void} 守卫随传入的路由实例生效。
 */
export function createRouterGuard(router) {
    createProgressGuard(router);
}
