<!-- 混音操作提示组件 / Mixing operation hint component -->
<script setup lang="ts">
/**
 * 混音说明提示 / Mixing explanation hint
 */
import { Lightbulb } from "@lucide/vue"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
</script>

<template>
  <Alert class="border-primary/30 bg-primary/10">
    <AlertTitle class="flex items-center gap-2"><Lightbulb class="size-4 text-primary" />混音设置说明</AlertTitle>
    <AlertDescription class="mt-2 text-sm leading-6 text-muted-foreground">
      下方百分比表示各音源在该声道中的<strong class="text-foreground">混合比例</strong>，而非绝对音量。
      导出时系统会自动归一化混音结果，避免爆音或音量过弱。例如 100% 与 50% 的效果等同于 200% 与 100%，比例均为 2:1。
    </AlertDescription>
  </Alert>
</template>
