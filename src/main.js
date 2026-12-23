import App from './view/App.vue'

import {createApp} from "vue";

import router from './routes'
import reveal from './directives/reveal'
import countUp from './directives/countUp'

import './assets/css/main.css'

const app = createApp(App)
// Core
app.use(router)
// 滚动入场动效指令：v-reveal / v-reveal="{ delay: 80 }"
app.directive('reveal', reveal)
// 核心数字滚动递增指令：v-count-up / v-count-up.scroll
app.directive('count-up', countUp)

app.mount('#app')
