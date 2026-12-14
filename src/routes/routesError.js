/**
 * 未匹配路径使用独立的 404 布局，保留原访问地址。HTTP 状态由服务器决定。
 * @type {import('vue-router').RouteRecordRaw[]}
 */
export default [
    {
        path: '/:pathMatch(.*)',
        name: '404',
        component:() => import('../view/code/404.vue')
    }
]
