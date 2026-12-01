<!-- 预览播放控制组件 / Preview playback controls component -->
<script setup lang="ts">
/**
 * 实时预览播放控制 / Real-time preview playback controls
 */
import { computed } from "vue"
import { Headphones, Pause, Play, Square, Volume2 } from "@lucide/vue"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Label } from "@/components/ui/label"
import { NumberField, NumberFieldContent, NumberFieldDecrement, NumberFieldIncrement, NumberFieldInput } from "@/components/ui/number-field"
import { Progress } from "@/components/ui/progress"
import { Slider } from "@/components/ui/slider"
import { formatPlaybackTime } from "@/lib/channel-config"

interface Props {
  /** 是否可播放 / Whether playback is available */
  canPlay: boolean
  /** 是否正在播放 / Whether currently playing */
  isPlaying: boolean
  /** 当前时间 / Current time in seconds */
  currentTime: number
  /** 总时长 / Duration in seconds */
  duration: number
  /** 主音量 0-100 / Master volume from 0 to 100 */
  masterVolume: number
}

const props = defineProps<Props>()

const emit = defineEmits<{
  /** 播放 / Play */
  play: []
  /** 暂停 / Pause */
  pause: []
  /** 停止 / Stop */
  stop: []
  /** 跳转比例 / Seek to a normalized position */
  seek: [position: number]
  /** 主音量更新 / Master-volume update */
  updateMasterVolume: [volume: number]
}>()

const progressPercent = computed(() => (props.duration > 0 ? (props.currentTime / props.duration) * 100 : 0))

/**
 * 处理播放进度条点击。
 * Handle playback progress-bar clicks.
 *
 * Params：
 * - event: MouseEvent，点击事件。
 *   MouseEvent, click event.
 */
function handleSeek(event: MouseEvent): void {
  const target = event.currentTarget as HTMLElement
  const rect = target.getBoundingClientRect()
  const position = Math.min(1, Math.max(0, (event.clientX - rect.left) / rect.width))
  emit("seek", position)
}

/**
 * 处理滑杆音量更新。
 * Handle slider volume updates.
 *
 * Params：
 * - value: number[] | undefined，Slider 数组值。
 *   number[] | undefined, Slider array value.
 */
function handleSlider(value: number[] | undefined): void {
  emit("updateMasterVolume", value?.[0] ?? 0)
}

/**
 * 处理数字输入音量更新。
 * Handle numeric volume updates.
 *
 * Params：
 * - value: number | undefined，NumberField 返回值。
 *   number | undefined, value emitted by NumberField.
 */
function handleInput(value: number | undefined): void {
  const volume = Math.max(0, Math.min(100, Number(value) || 0))
  emit("updateMasterVolume", volume)
}
</script>

<template>
  <Card class="bg-card/75">
    <CardHeader class="flex flex-row items-center justify-between gap-3 space-y-0">
      <CardTitle class="flex items-center gap-2 text-lg"><Headphones class="size-5 text-primary" />实时预览播放器</CardTitle>
      <span class="text-sm tabular-nums text-muted-foreground">
        {{ formatPlaybackTime(currentTime) }} / {{ formatPlaybackTime(duration) }}
      </span>
    </CardHeader>
    <CardContent class="space-y-5">
      <button
        type="button"
        class="block w-full cursor-pointer rounded-full p-1 disabled:cursor-not-allowed"
        :disabled="!canPlay"
        aria-label="调整播放进度"
        @click="handleSeek"
      >
        <Progress :model-value="progressPercent" class="h-2.5" />
      </button>

      <div class="grid gap-4 lg:grid-cols-[auto_1fr] lg:items-center">
        <div class="flex flex-wrap gap-2">
          <Button :disabled="!canPlay" @click="emit('play')">
            <Play class="size-4" /> {{ isPlaying ? "播放中" : "播放" }}
          </Button>
          <Button variant="secondary" :disabled="!canPlay" @click="emit('pause')">
            <Pause class="size-4" /> 暂停
          </Button>
          <Button variant="destructive" :disabled="!canPlay" @click="emit('stop')">
            <Square class="size-4" /> 停止
          </Button>
        </div>

        <div class="grid gap-2 sm:grid-cols-[auto_minmax(0,1fr)_auto] sm:items-center">
          <Label class="flex items-center gap-1.5 text-sm"><Volume2 class="size-4 text-primary" />主音量</Label>
          <Slider :model-value="[masterVolume]" :max="100" :step="1" @update:model-value="handleSlider" />
          <div class="flex items-center gap-1">
            <NumberField class="w-28 shrink-0" :model-value="masterVolume" :min="0" :max="100" :step="1" :disable-wheel-change="true" @update:model-value="handleInput">
              <NumberFieldContent class="h-8">
                <NumberFieldDecrement class="w-7" />
                <NumberFieldInput class="px-1" />
                <NumberFieldIncrement class="w-7" />
              </NumberFieldContent>
            </NumberField>
            <span class="text-sm text-muted-foreground">%</span>
          </div>
        </div>
      </div>
    </CardContent>
  </Card>
</template>
