<!-- 批量音频文件列表面板 / Batch audio-file list panel -->
<script setup lang="ts">
/**
 * 批处理音频文件面板 / Batch audio-file panel
 */
import { computed } from "vue"
import { CheckCircle2, ClipboardList, FolderOpen, Save } from "@lucide/vue"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { ScrollArea } from "@/components/ui/scroll-area"
import { cn } from "@/lib/utils"
import type { AudioFileInfo } from "@/types/mixer"

interface Props {
  /** 文件列表 / Audio-file list */
  files: AudioFileInfo[]
  /** 当前索引 / Current index */
  currentIndex: number
}

const props = defineProps<Props>()

const emit = defineEmits<{
  /** 选择文件 / Select file */
  select: [index: number]
  /** 应用到所有文件 / Apply to all files */
  applyAll: []
  /** 应用到未导出文件 / Apply to unexported files */
  applyRemaining: []
  /** 导出所有文件 / Export all files */
  exportAll: []
}>()

const exportedCount = computed(() => props.files.filter((file) => file.export_completed).length)
</script>

<template>
  <Card class="bg-card/75">
    <CardHeader class="flex flex-row items-center justify-between gap-3 space-y-0">
      <CardTitle class="flex items-center gap-2 text-lg"><FolderOpen class="size-5 text-primary" />音频文件列表</CardTitle>
      <Badge variant="secondary">{{ exportedCount }}/{{ files.length }} 已导出</Badge>
    </CardHeader>
    <CardContent class="space-y-4">
      <ScrollArea class="max-h-56 pr-3">
        <div class="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
          <TransitionGroup name="fade-slide">
            <button
              v-for="file in files"
              :key="file.index"
              type="button"
              :class="cn(
                'flex min-w-0 items-center gap-2 rounded-lg border bg-background/40 p-3 text-left transition-all hover:border-primary/50 hover:bg-accent/40',
                file.index === currentIndex && 'border-primary bg-primary/10',
                file.export_completed && 'border-emerald-500/50',
              )"
              @click="emit('select', file.index)"
            >
              <Badge variant="outline" class="shrink-0">#{{ file.index + 1 }}</Badge>
              <span class="min-w-0 flex-1 truncate text-sm font-medium">{{ file.name }}</span>
              <CheckCircle2 v-if="file.export_completed" class="size-4 shrink-0 text-emerald-400" aria-label="已导出" />
            </button>
          </TransitionGroup>
        </div>
      </ScrollArea>

      <div class="flex flex-col gap-2 border-t pt-4 sm:flex-row sm:flex-wrap sm:justify-center">
        <Button variant="secondary" size="sm" @click="emit('applyAll')"><ClipboardList class="size-4" /> 应用到所有文件</Button>
        <Button variant="secondary" size="sm" @click="emit('applyRemaining')"><ClipboardList class="size-4" /> 应用到未导出文件</Button>
        <Button size="sm" @click="emit('exportAll')"><Save class="size-4" /> 导出所有文件</Button>
      </div>
    </CardContent>
  </Card>
</template>
