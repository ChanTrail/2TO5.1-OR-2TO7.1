<!-- 设置选项卡片组件 / Setup option card component -->
<script setup lang="ts">
/**
 * 设置页选项卡片 / Setup-page option card
 */
import type { Component } from "vue"

import { Badge } from "@/components/ui/badge"
import { Card, CardContent } from "@/components/ui/card"
import { cn } from "@/lib/utils"
import { Star } from "@lucide/vue"

interface Props {
  /** Lucide 图标组件 / Lucide icon component */
  icon: Component
  /** 标题 / Title */
  title: string
  /** 描述 / Description */
  description: string
  /** 是否选中 / Whether selected */
  selected?: boolean
  /** 许可标识文本 / License badge text */
  license?: string
  /** 是否非商业许可（警示样式）/ Whether the license is non-commercial (warning style) */
  noncommercial?: boolean
  /** 是否推荐模型（高亮徽章）/ Whether the model is recommended (highlighted badge) */
  recommended?: boolean
  /** 特点标签文本 / Feature tag text */
  featureTag?: string
}

withDefaults(defineProps<Props>(), {
  selected: false,
  license: "",
  noncommercial: false,
  recommended: false,
  featureTag: "",
})

defineEmits<{
  /** 选择事件 / Select event */
  select: []
}>()
</script>

<template>
  <button type="button" class="group w-full text-left" @click="$emit('select')">
    <Card
      :class="cn(
        'h-full border-border/70 bg-card/70 py-0 transition-all duration-200 group-hover:-translate-y-0.5 group-hover:border-primary/50 group-hover:bg-accent/40',
        selected && 'border-primary bg-primary/10 shadow-lg shadow-primary/20',
      )"
    >
      <CardContent class="flex h-full min-h-36 flex-col items-center justify-center gap-2 p-5 text-center">
        <span class="flex size-11 items-center justify-center rounded-full border border-primary/25 bg-primary/10 text-primary" aria-hidden="true">
          <component :is="icon" class="size-6" />
        </span>
        <span class="text-base font-semibold">{{ title }}</span>
        <span class="text-sm text-muted-foreground">{{ description }}</span>
        <span v-if="recommended || license || featureTag" class="flex flex-wrap items-center justify-center gap-1.5">
          <Badge v-if="recommended" variant="default" class="text-xs">
            <Star class="fill-current" aria-hidden="true" />
            推荐
          </Badge>
          <Badge v-if="featureTag" variant="outline" class="text-xs">{{ featureTag }}</Badge>
          <Badge v-if="license" :variant="noncommercial ? 'destructive' : 'secondary'" class="text-xs">{{ license }}</Badge>
        </span>
      </CardContent>
    </Card>
  </button>
</template>
