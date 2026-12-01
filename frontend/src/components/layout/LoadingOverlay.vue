<!-- 处理与导出加载遮罩组件 / Processing and export loading overlay component -->
<script setup lang="ts">
/**
 * 全屏加载遮罩 / Full-screen loading overlay
 */
import { computed } from "vue"
import { LoaderCircle } from "@lucide/vue"

import { Progress } from "@/components/ui/progress"

interface Props {
  /** 是否显示 / Whether visible */
  visible: boolean
  /** 加载文案 / Loading text */
  text?: string
  /** 当前进度 / Current progress */
  progress?: number | null
  /** 总数 / Total count */
  total?: number | null
  /** 附加信息 / Additional progress text */
  detail?: string
}

const props = withDefaults(defineProps<Props>(), {
  text: "正在处理...",
  progress: null,
  total: null,
  detail: "",
})

const progressPercent = computed(() => {
  if (props.progress === null || props.progress === undefined) return null
  if (props.total && props.total > 0) {
    return Math.round((Number(props.progress) / props.total) * 100)
  }
  const value = Number(props.progress)
  return Number.isFinite(value) ? Math.round(value) : null
})
</script>

<template>
  <Transition name="fade">
    <div
      v-if="visible"
      class="fixed inset-0 z-50 flex items-center justify-center bg-background/85 p-4 backdrop-blur-sm"
      role="status"
      aria-live="polite"
    >
      <div class="flex w-full max-w-sm flex-col items-center gap-4 rounded-2xl border bg-card/90 p-6 shadow-2xl">
        <LoaderCircle class="loading-spinner size-12 text-primary" aria-hidden="true" />
        <p class="text-center text-sm font-medium sm:text-base">{{ text }}</p>
        <template v-if="progressPercent !== null">
          <Progress :model-value="progressPercent" class="w-full" />
          <p class="text-sm font-semibold text-primary">
            <template v-if="total && total > 0">{{ progress }} / {{ total }} · </template>{{ progressPercent }}%
          </p>
        </template>
        <p v-if="detail" class="whitespace-pre-wrap text-center text-xs text-muted-foreground">{{ detail }}</p>
      </div>
    </div>
  </Transition>
</template>
