<!-- 混音会话状态与声道模式栏 / Mixer session status and channel-mode bar -->
<script setup lang="ts">
/**
 * 混音器状态与声道模式栏 / Mixer status and channel-mode bar
 */
import { ArrowLeft } from "@lucide/vue"
import type { AcceptableValue } from "reka-ui"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"

interface Props {
  /** 是否就绪 / Whether the session is ready */
  ready: boolean
  /** 布局标签 / Source-layout label */
  layoutLabel?: string
  /** 声道数 / Channel count */
  channelCount: number
}

withDefaults(defineProps<Props>(), {
  layoutLabel: "",
})

const emit = defineEmits<{
  /** 切换声道模式 / Switch channel mode */
  switchMode: [channelCount: number]
  /** 返回设置页 / Go back to the setup page */
  back: []
}>()

/**
 * 处理声道模式更新。
 * Handle a channel-mode update.
 *
 * 处理器签名接受 reka-ui 的完整 AcceptableValue 类型，
 * 内部仅放行 5 或 7 两个有效声道数。
 * The handler signature accepts reka-ui's full AcceptableValue type and
 * only forwards the valid channel counts 5 and 7.
 *
 * Params：
 * - value: AcceptableValue，Select 返回值。
 *   AcceptableValue, value emitted by Select.
 */
function handleModeChange(value: AcceptableValue): void {
  const channelCount = Number(value)
  if (channelCount === 5 || channelCount === 7) emit("switchMode", channelCount)
}
</script>

<template>
  <Card class="bg-card/75">
    <CardContent class="flex flex-col gap-4 p-4 sm:flex-row sm:items-center sm:justify-between">
      <div class="flex min-w-0 flex-wrap items-center gap-3">
        <Button variant="ghost" size="sm" class="-ml-2 gap-1.5 text-muted-foreground hover:text-primary" title="返回设置页" @click="emit('back')">
          <ArrowLeft class="size-4" aria-hidden="true" />
          <span>返回设置</span>
        </Button>
        <span class="relative flex size-3">
          <span :class="['absolute inline-flex size-full rounded-full', ready ? 'animate-ping bg-emerald-400/60' : 'bg-muted-foreground/40']" />
          <span :class="['relative inline-flex size-3 rounded-full', ready ? 'bg-emerald-400' : 'bg-muted-foreground']" />
        </span>
        <span class="text-sm font-medium">{{ ready ? "已就绪" : "正在加载..." }}</span>
        <Transition name="fade-slide">
          <Badge v-if="layoutLabel" variant="secondary" class="max-w-full truncate">
            {{ layoutLabel }}
          </Badge>
        </Transition>
      </div>

      <div class="flex items-center gap-2 text-sm">
        <span class="text-muted-foreground">声道模式</span>
        <Select :model-value="String(channelCount)" @update:model-value="handleModeChange">
          <SelectTrigger class="w-36 bg-background/50">
            <SelectValue placeholder="选择声道" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="5">5.1 声道</SelectItem>
            <SelectItem value="7">7.1 声道</SelectItem>
          </SelectContent>
        </Select>
      </div>
    </CardContent>
  </Card>
</template>
