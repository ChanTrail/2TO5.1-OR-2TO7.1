<!-- 应用根组件，组装路由与全局提示 / Application root component for routing and global feedback -->
<script setup lang="ts">
/**
 * 根应用组件 / Root application component
 */
import { RouterView } from "vue-router"

import ToastHost from "@/components/layout/ToastHost.vue"
</script>

<template>
  <RouterView v-slot="{ Component }">
    <Transition name="fade" mode="out-in">
      <component :is="Component" />
    </Transition>
  </RouterView>
  <ToastHost />
</template>
