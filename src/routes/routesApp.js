import Home from "../view/index/Main.vue";

/**
 * 常规页面路由。首页随入口加载，其他页面在导航时按需加载。
 * @type {import('vue-router').RouteRecordRaw[]}
 */
export default [
    {
        path: '/',
        name: 'Index',
        component: Home,
    },
    {
        path: '/About',
        name: 'Index-About',
        component: () => import('../view/index/About.vue')
    },
    {
        path: '/Projects',
        name: 'Index-Projects',
        component: () => import('../view/index/Projects.vue')
    },
    {
        path: '/FriendlyLinks',
        name: 'Index-FriendlyLinks',
        component: () => import('../view/index/FriendlyLinks.vue')
    },
    {
        path: '/Tos',
        name: 'Index-Tos',
        component: () => import('../view/index/Tos.vue')
    }
]
