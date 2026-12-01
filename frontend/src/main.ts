/**
 * Vue 应用入口 / Vue application entry point
 */
import { createApp } from "vue"

import App from "@/App.vue"
import { router } from "@/router"
import "@/styles/globals.css"

createApp(App).use(router).mount("#app")
