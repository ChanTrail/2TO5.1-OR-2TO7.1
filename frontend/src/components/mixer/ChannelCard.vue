<!-- 单声道混音控制卡片 / Single-channel mixing control card -->
<script setup lang="ts">
/**
 * 单声道混音卡片 / Single-channel mixing card
 */
import { Headphones, RotateCcw, Volume2, VolumeX } from "@lucide/vue"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { NumberField, NumberFieldContent, NumberFieldDecrement, NumberFieldIncrement, NumberFieldInput } from "@/components/ui/number-field"
import { Slider } from "@/components/ui/slider"
import LevelMeter from "@/components/mixer/LevelMeter.vue"
import { CHANNEL_TYPE_NAMES, SOURCE_NAMES } from "@/constants/audio"
import { cn } from "@/lib/utils"
import type { ChannelSource, OutputChannelConfig } from "@/types/mixer"

interface Props {
  /** 声道键 / Channel key */
  channelKey: string
  /** 声道标题 / Channel title */
  title: string
  /** 声道配置 / Channel configuration */
  config: OutputChannelConfig
  /** 是否静音 / Whether muted */
  muted?: boolean
  /** 是否独奏 / Whether soloed */
  solo?: boolean
  /** 当前电平（0-1 线性） / Current level as a linear 0-1 value */
  level?: number
  /** 峰值保持（0-1 线性） / Peak-hold value as a linear 0-1 value */
  peak?: number
}

const props = withDefaults(defineProps<Props>(), {
  muted: false,
  solo: false,
  level: 0,
  peak: 0,
})

const emit = defineEmits<{
  /** 更新源音量 / Update source volume */
  updateVolume: [channelKey: string, sourceIndex: number, volume: number]
  /** 重置声道 / Reset channel */
  reset: [channelKey: string]
  /** 切换静音 / Toggle mute */
  toggleMute: [channelKey: string]
  /** 切换独奏 / Toggle solo */
  toggleSolo: [channelKey: string]
}>()

/**
 * 获取源 stem 的中文名。
 * Get the Chinese name for a source stem.
 *
 * Params：
 * - source: ChannelSource，声道路由。
 *   ChannelSource, channel route.
 *
 * Returns:
 * - string：源名称 / source name.
 */
function getSourceName(source: ChannelSource): string {
  return SOURCE_NAMES[source.source] || source.source
}

/**
 * 获取源声道与滤波说明。
 * Get source-channel and filter labels.
 *
 * Params：
 * - source: ChannelSource，声道路由。
 *   ChannelSource, channel route.
 *
 * Returns:
 * - string：说明文本 / label text.
 */
function getSourceMeta(source: ChannelSource): string {
  const channel = CHANNEL_TYPE_NAMES[source.channel] || source.channel
  const parts = [channel]
  if (source.lowpass_hz) parts.push(`${source.lowpass_hz}Hz 低通`)
  if (source.decorrelate) parts.push("去相关")
  return parts.join(" · ")
}

/**
 * 获取界面上应展示的音量。
 * Get the volume shown in the UI, preserving the pre-mute value.
 *
 * Params：
 * - source: ChannelSource，声道路由。
 *   ChannelSource, channel route.
 *
 * Returns:
 * - number：0-200 的百分比 / percentage from 0 to 200.
 */
function getDisplayVolume(source: ChannelSource): number {
  const volume = props.muted && source._originalVolume !== undefined ? source._originalVolume : source.volume
  return Math.round(volume * 100)
}

/**
 * 将滑杆数组值转换为百分比。
 * Convert a slider array value to a percentage.
 *
 * Params：
 * - value: number[] | undefined，Slider 值。
 *   number[] | undefined, Slider value.
 *
 * Returns:
 * - number：百分比 / percentage.
 */
function normalizeSliderValue(value: number[] | undefined): number {
  return Math.max(0, Math.min(200, Math.round(value?.[0] ?? 0)))
}

/**
 * 将数字输入转换为百分比。
 * Convert a numeric input value to a percentage.
 *
 * Params：
 * - value: number | undefined，NumberField 返回值。
 *   number | undefined, value emitted by NumberField.
 *
 * Returns:
 * - number：百分比 / percentage.
 */
function normalizeInputValue(value: number | undefined): number {
  return Math.max(0, Math.min(200, Math.round(Number(value) || 0)))
}

/**
 * 发送音量更新。
 * Emit a volume update.
 *
 * Params：
 * - sourceIndex: number，源序号。
 *   number, source index.
 * - volume: number，0-200 百分比。
 *   number, percentage from 0 to 200.
 */
function updateVolume(sourceIndex: number, volume: number): void {
  emit("updateVolume", props.channelKey, sourceIndex, volume / 100)
}
</script>

<template>
  <Card :class="cn('bg-card/75 transition-colors', muted && 'border-muted bg-muted/30 opacity-80', solo && 'border-primary')">
    <CardHeader class="flex flex-row flex-wrap items-start justify-between gap-3 space-y-0">
      <div class="min-w-0">
        <CardTitle class="text-base">{{ title }}</CardTitle>
        <p class="mt-1 text-xs text-muted-foreground">{{ channelKey }}</p>
      </div>
      <div class="flex shrink-0 gap-1">
        <Button variant="ghost" size="icon" title="重置此声道" aria-label="重置此声道" @click="emit('reset', channelKey)">
          <RotateCcw class="size-4" />
        </Button>
        <Button :variant="solo ? 'default' : 'outline'" size="icon" title="独奏" aria-label="独奏" @click="emit('toggleSolo', channelKey)">
          <Headphones class="size-4" />
        </Button>
        <Button :variant="muted ? 'destructive' : 'outline'" size="icon" :title="muted ? '取消静音' : '静音'" :aria-label="muted ? '取消静音' : '静音'" @click="emit('toggleMute', channelKey)">
          <VolumeX v-if="muted" class="size-4" />
          <Volume2 v-else class="size-4" />
        </Button>
      </div>
      <!-- 声道输出电平（post-fader）：随播放实时跳动 / Channel output level (post-fader), live during playback -->
      <LevelMeter class="mt-1 basis-full" :level="level" :peak="peak" :disabled="muted" />
    </CardHeader>
    <CardContent class="space-y-4">
      <div
        v-for="(source, sourceIndex) in config.sources"
        :key="`${source.source}-${source.channel}-${sourceIndex}`"
        class="space-y-2 rounded-lg border bg-background/35 p-3"
      >
        <div class="flex items-start justify-between gap-2">
          <span class="text-sm font-semibold">{{ getSourceName(source) }}</span>
          <Badge variant="secondary" class="shrink-0 text-[11px]">{{ getSourceMeta(source) }}</Badge>
        </div>
        <div class="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3">
          <Slider
            :model-value="[getDisplayVolume(source)]"
            :max="200"
            :step="1"
            :disabled="muted"
            @update:model-value="(value) => updateVolume(sourceIndex, normalizeSliderValue(value))"
          />
          <div class="flex items-center gap-1">
            <NumberField
              class="w-28 shrink-0"
              :model-value="getDisplayVolume(source)"
              :min="0"
              :max="200"
              :step="1"
              :disabled="muted"
              :disable-wheel-change="true"
              @update:model-value="(value) => updateVolume(sourceIndex, normalizeInputValue(value))"
            >
              <NumberFieldContent class="h-8">
                <NumberFieldDecrement class="w-7" />
                <NumberFieldInput class="px-1" />
                <NumberFieldIncrement class="w-7" />
              </NumberFieldContent>
            </NumberField>
            <span class="text-xs text-muted-foreground">%</span>
          </div>
        </div>
      </div>
    </CardContent>
  </Card>
</template>
