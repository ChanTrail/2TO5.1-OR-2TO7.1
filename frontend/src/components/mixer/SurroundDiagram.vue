<!-- 环绕声声道示意图 / Surround-channel speaker diagram -->
<script setup lang="ts">
/**
 * 环绕声声像示意图 / Surround-channel speaker diagram
 */
import { computed } from "vue"
import { Armchair, AudioLines, Speaker } from "@lucide/vue"

import LevelMeter from "@/components/mixer/LevelMeter.vue"
import { Card, CardContent } from "@/components/ui/card"
import { getChannelNames, LISTENER_POSITION } from "@/constants/audio"
import { cn } from "@/lib/utils"

interface Props {
  /** 声道数 / Channel count */
  channelCount: number
  /** 静音状态 / Mute state map */
  muted: Record<string, boolean>
  /** 独奏状态 / Solo state map */
  solo: Record<string, boolean>
  /** 各声道当前电平（0-1 线性） / Per-channel current levels as linear 0-1 values */
  levels?: Record<string, number>
  /** 各声道峰值保持（0-1 线性） / Per-channel peak-hold values as linear 0-1 values */
  peaks?: Record<string, number>
}

const props = withDefaults(defineProps<Props>(), {
  levels: () => ({}),
  peaks: () => ({}),
})

const emit = defineEmits<{
  /** 切换声道独奏 / Toggle channel solo */
  solo: [channelKey: string]
}>()

const speakers = computed(() => Object.entries(getChannelNames(props.channelCount)))
const listenerStyle = { left: `${LISTENER_POSITION.x}%`, top: `${LISTENER_POSITION.y}%` }
</script>

<template>
  <Card class="overflow-hidden bg-card/75">
    <CardContent class="p-4 sm:p-6">
      <div class="relative mx-auto h-[23rem] max-w-3xl rounded-2xl border border-primary/20 bg-background/40 sm:h-[25rem]">
        <span class="absolute left-3 top-3 text-[10px] font-semibold uppercase tracking-[0.3em] text-muted-foreground/70">
          前方
        </span>
        <span class="absolute bottom-3 left-3 text-[10px] font-semibold uppercase tracking-[0.3em] text-muted-foreground/70">
          后方
        </span>

        <div
          class="absolute z-0 flex size-12 -translate-x-1/2 -translate-y-1/2 flex-col items-center justify-center rounded-full border border-primary/30 bg-primary/10 text-primary shadow-inner sm:size-14"
          :style="listenerStyle"
          aria-label="听音位"
        >
          <Armchair class="size-5 sm:size-6" aria-hidden="true" />
          <span class="mt-0.5 hidden text-[9px] font-semibold sm:block">听者</span>
        </div>

        <div
          v-for="[key, speaker] in speakers"
          :key="key"
          class="absolute z-10 flex w-16 -translate-x-1/2 -translate-y-1/2 flex-col items-center gap-1 sm:w-20"
          :style="{ left: speaker.position.x + '%', top: speaker.position.y + '%' }"
        >
          <button
            type="button"
            :title="speaker.name"
            :aria-label="`${speaker.name} 独奏`"
            :class="cn(
              'flex size-11 flex-col items-center justify-center rounded-full border text-[10px] font-bold transition-all duration-200 hover:scale-110 sm:size-14 sm:text-xs',
              solo[key]
                ? 'border-primary bg-primary text-primary-foreground shadow-lg shadow-primary/30'
                : 'border-primary/40 bg-card text-primary hover:bg-accent',
              muted[key] && 'border-muted bg-muted text-muted-foreground opacity-55',
            )"
            @click="emit('solo', key)"
          >
            <component :is="key === 'lfe' ? AudioLines : Speaker" class="size-4 sm:size-5" aria-hidden="true" />
            <span :class="cn('mt-0.5 leading-none', muted[key] && 'line-through')">{{ speaker.abbr }}</span>
          </button>
          <!-- 扬声器输出电平 / Speaker output level -->
          <LevelMeter compact :level="levels[key] || 0" :peak="peaks[key] || 0" :disabled="muted[key]" />
        </div>
      </div>
      <p class="mt-3 text-center text-xs text-muted-foreground">
        上方为前置声道，中间为听音位与侧环绕，下方为后环绕；点击扬声器可切换独奏。
      </p>
    </CardContent>
  </Card>
</template>
