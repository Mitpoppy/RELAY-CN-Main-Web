# 页面与部署

[返回 README](../README.md)

## 页面与源码入口

| 路径 | 内容 | 源码 |
| --- | --- | --- |
| `/` | 服务介绍与控制台、接入文档入口 | [`Main.vue`](../src/view/index/Main.vue) |
| `/About` | 维护团队、服务范围与节点 | [`About.vue`](../src/view/index/About.vue) |
| `/Projects` | 公开项目 | [`Projects.vue`](../src/view/index/Projects.vue) |
| `/FriendlyLinks` | 合作资源 | [`FriendlyLinks.vue`](../src/view/index/FriendlyLinks.vue) |
| `/Tos` | 服务条款 | [`Tos.vue`](../src/view/index/Tos.vue) |
| 未匹配路径 | 客户端 404 页面 | [`404.vue`](../src/view/code/404.vue) |

[`src/main.js`](../src/main.js) 装配 Vue 应用，常规页面注册在 [`routesApp.js`](../src/routes/routesApp.js)，未知路径由 [`routesError.js`](../src/routes/routesError.js) 处理。常规页面的页头与页脚提供导航和语言入口；404 页面使用独立布局，不包含常规页头页脚。

语言状态由 [`src/i18n.js`](../src/i18n.js) 管理。`localStorage` 可用时保存用户选择，刷新后继续使用；存储被禁用或读写失败时，本次访问仍能切换语言，但不能保证刷新后保持选择。

## 样式与可访问性

[`main.css`](../src/assets/css/main.css) 引入 Tailwind 的 `base` 和 `utilities`，[`tailwind.config.js`](../tailwind.config.js) 保持 `preflight: false`。这样保留站点现有排版与浏览器默认样式，同时让 Tailwind 生成毛玻璃、位移和 ring 工具类依赖的默认变量；不要仅为关闭样式重置而删除 `@tailwind base`。

顶栏保留半透明毛玻璃，移动菜单使用同色实底，避免嵌套 `backdrop-filter` 的背景采样限制让正文透出；桌面导航不叠加第二层滤镜。浏览器检查会对比底层正文显示与隐藏时的菜单截图，确认遮挡效果。

首页基础信息、指标、合作伙伴，以及关于页和条款页摘要使用具名 `group`，使区域名称能被辅助技术识别。底栏语言列表以方向键移动焦点，按回车或空格确认语言，Escape 取消并恢复按钮焦点；焦点与当前选中的语言允许不同。

入场指令、地球和顶栏同时支持现代与旧版媒体查询监听接口。缺少 `matchMedia` 或无法监听变化时，入场内容直接显示，地球停止自转和惯性但仍可拖动。顶栏按窗口宽度判断是否折叠，在跨越 1024 像素断点时收起菜单。

## 页面实拍

README 的[首页首屏](images/home-desktop.png)来自当前构建产物在 Chromium 中的真实画面，保留导航、完整副标题、控制台与接入文档按钮。复现时运行 `scripts/smoke_playwright.py`，从 `.codex-run/smoke-playwright/home-desktop.png` 裁取顶部 `1440 × 768` 像素；脚本不会自动覆盖文档图片。全页截图前先真实滚动全部待入场内容，再回到顶部等待导航和打字完成，避免把尚未触发的离屏动画保存为空白。

![1440 像素宽浏览器中的公开项目页面](images/projects-desktop.png)

公开项目页从联机服务、地图与客户端、引擎与开发工具三个方面介绍仓库。项目描述和入口在 `src/view/index/Projects.vue` 维护；站点公共文案在 `src/i18n.js`，服务地址在 `src/data/serviceLinks.js`。

[375 像素宽移动端完整截图](images/projects-mobile.png)采用相同内容顺序，导航折叠后仍可访问语言和服务入口。两张 PNG 是页面截图，不是架构图。`scripts/smoke_projects.mjs` 从构建产物生成截图到 `.codex-run/projects-smoke/`；文档中的图片是从该输出目录选取并复制到 `docs/images/` 的版本，重新运行脚本不会自动更新文档图片。

## 内容维护

首页介绍围绕联机接入、地图和社区工具，首屏入口对应控制台与接入文档。运营指标目前是 `src/i18n.js` 中的静态文案，没有实时统计接口。维护这些数字时需另行核对运营来源、统计区间和口径；浏览器检查只验证显示、标签和布局，不证明统计值本身准确。

## 分享预览

![RELAY-CN 联机服务与社区资源分享卡片，配有浅蓝色网络连接概念插画](../public/social-preview.jpg)

[`public/social-preview.jpg`](../public/social-preview.jpg) 是站点通用分享图，尺寸为 `1200 × 630`，JPEG 约 117 KiB。背景使用 `gpt-image-2.6` 生成品牌概念插画，字标与说明在本地排版；画面不表示实际节点拓扑或游戏运行效果。

[`index.html`](../index.html) 的 Open Graph 与 Twitter Card 元数据引用 `https://www.rw.der.kim/social-preview.jpg`，同时声明尺寸和替代文本。该文件由 Vite 原样复制到 `dist/`，只用于链接分享，页面首屏不请求它。各路由共用这张站点级卡片。

部署后确认图片地址无需登录即可返回 HTTP 200、`Content-Type: image/jpeg` 和实际 JPEG 内容；分享爬虫直接读取 HTML 元数据。迁移站点域名时，同步修改元数据中的绝对地址与图上的域名。更换图片后，分享平台可能需要刷新已有缓存才能显示新版。

## 部署与检查

部署 `npm run build` 生成的 `dist/`。Vue Router 使用浏览器 history，服务器需要将前端路由回退至 `index.html`；JS、CSS、图片等静态资源按原路径提供，缺失时保留服务器的 HTTP 404，不能返回 HTML 冒充资源。

部署后直接打开并刷新 `/Projects`、`/Tos`，再访问一个未知页面路径。SPA 回退后显示的 404 是 Vue Router 渲染的页面，HTTP 状态可能仍为 200；需要真正的页面 HTTP 404 时，由部署服务器另行决定状态。预览脚本中的 [`SpaStaticHandler`](../scripts/smoke_playwright.py) 演示了页面回退与静态文件请求的区分。

`node --test` 覆盖路由竞态、语言输入与存储异常、旋转边界和入场动画资源清理。`scripts/smoke_playwright.py` 覆盖全站布局、导航毛玻璃的实际计算样式、具名分组和语言交互，移动导航截图等待展开动画结束。`scripts/smoke_projects.mjs` 检查七个视口的两种语言、项目链接、菜单可达性与语言持久化。`scripts/smoke_motion.mjs` 检查打字布局、键盘焦点和地球多指拖动、手势取消与切页清理。`scripts/smoke_navigation.mjs` 检查加载失败后的目标页重试、历史导航竞争、成功页的自定义历史状态恢复和等价路径的菜单状态。浏览器测试使用独立本地预览。

## 依赖与构建维护

使用 `npm ci` 复现锁文件中的依赖，使用 `npm audit` 检查当前已知公告。构建工具也可能影响生成产物，不能只根据依赖属于开发工具就忽略告警。更新版本后运行单元测试、生产构建和 README 列出的浏览器检查，并核对桌面、移动端及双语画面。

Vite 使用默认压缩器生成生产 JavaScript。旧的 `rollup-plugin-javascript-obfuscator` 仅提供 Rollup 4 不调用的 `transformBundle` 钩子，已移除；生产构建不提供额外混淆、域名锁定或控制台输出屏蔽。

页面截图等待副标题完整展开且过渡结束，不绑定具体 `max-height` 像素值。调整字体或动画时应保留内容可见性检查，避免用固定延时掩盖内容裁切。
