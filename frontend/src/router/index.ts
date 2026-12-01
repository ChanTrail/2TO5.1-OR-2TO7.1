/**
 * Vue Router 路由定义 / Vue Router route definitions
 */
import { createRouter, createWebHistory } from "vue-router"

import HomeRedirectView from "@/views/HomeRedirectView.vue"
import MixerView from "@/views/MixerView.vue"
import SetupView from "@/views/SetupView.vue"

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "home", component: HomeRedirectView },
    { path: "/setup", name: "setup", component: SetupView },
    { path: "/mixer", name: "mixer", component: MixerView },
    { path: "/:pathMatch(.*)*", redirect: "/" },
  ],
})
