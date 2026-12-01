<!-- 全局页脚组件 / Global footer component -->
<script setup lang="ts">
/**
 * 应用页脚组件 / Application footer component
 */
import { PROJECT_GITHUB_URL } from "@/constants/audio"

const currentYear = new Date().getFullYear()
</script>

<template>
  <footer class="mx-auto flex w-full max-w-7xl flex-col items-center justify-between gap-3 px-4 pb-8 pt-4 text-xs text-muted-foreground sm:flex-row sm:px-6 lg:px-8">
    <p>© {{ currentYear }} ChanTrail · 立体声转5.1&amp;7.1声道混音工具</p>
    <div class="flex items-center gap-3">
      <a class="transition-colors hover:text-primary" :href="PROJECT_GITHUB_URL" target="_blank" rel="noreferrer">
        GitHub
      </a>
      <span aria-hidden="true">|</span>
      <a class="transition-colors hover:text-primary" :href="`${PROJECT_GITHUB_URL}/issues`" target="_blank" rel="noreferrer">
        问题反馈
      </a>
    </div>
  </footer>
</template>
