<!-- 当前音频导航栏 / Current audio navigation bar -->
<script setup lang="ts">
/**
 * 当前编辑音频导航栏 / Current-audio navigation bar
 */
import { computed } from "vue"
import { ArrowLeft, ArrowRight } from "@lucide/vue"

import { Button } from "@/components/ui/button"
import type { AudioFileInfo } from "@/types/mixer"

interface Props {
  /** 文件列表 / Audio-file list */
  files: AudioFileInfo[]
  /** 当前索引 / Current index */
  currentIndex: number
}

const props = defineProps<Props>()

const emit = defineEmits<{
  /** 切换文件 / Navigate to a file */
  navigate: [direction: -1 | 1]
}>()

const currentFile = computed(() => props.files[props.currentIndex])
const label = computed(() => {
  if (!currentFile.value) return "--"
  if (props.files.length > 1) {
    return `${currentFile.value.name} (${props.currentIndex + 1}/${props.files.length})`
  }
  return currentFile.value.name
})
</script>

<template>
  <div class="flex flex-col gap-3 rounded-xl border border-amber-400/30 bg-amber-400/10 p-4 sm:flex-row sm:items-center sm:justify-between">
    <p class="min-w-0 text-sm">
      <span class="text-muted-foreground">当前编辑：</span>
      <span class="font-semibold text-amber-300">{{ label }}</span>
    </p>
    <div class="flex gap-2">
      <Button
        variant="outline"
        size="sm"
        :disabled="currentIndex <= 0"
        @click="emit('navigate', -1)"
      >
        <ArrowLeft class="size-4" /> 上一个
      </Button>
      <Button
        variant="outline"
        size="sm"
        :disabled="currentIndex >= files.length - 1"
        @click="emit('navigate', 1)"
      >
        下一个 <ArrowRight class="size-4" />
      </Button>
    </div>
  </div>
</template>
