<!-- 全局 Toast 通知容器 / Global toast notification host -->
<script setup lang="ts">
/**
 * Toast 宿主组件 / Toast host component
 */
import { Alert, AlertDescription } from "@/components/ui/alert"
import { useToast } from "@/composables/useToast"
import { cn } from "@/lib/utils"

const { toasts } = useToast()

const toastClasses = {
  info: "border-primary/40 bg-card/95",
  success: "border-emerald-400/50 bg-emerald-950/80 text-emerald-50",
  warning: "border-amber-400/50 bg-amber-950/80 text-amber-50",
  error: "border-destructive/60 bg-destructive/20 text-destructive-foreground",
} as const
</script>

<template>
  <div class="pointer-events-none fixed right-4 top-4 z-[60] flex w-[min(24rem,calc(100vw-2rem))] flex-col gap-2">
    <TransitionGroup name="fade-slide">
      <Alert
        v-for="toast in toasts"
        :key="toast.id"
        :class="cn('pointer-events-auto shadow-xl backdrop-blur', toastClasses[toast.type])"
      >
        <AlertDescription class="text-sm font-medium">
          {{ toast.message }}
        </AlertDescription>
      </Alert>
    </TransitionGroup>
  </div>
</template>
