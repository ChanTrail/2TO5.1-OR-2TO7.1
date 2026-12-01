<!-- 声道电平表桥 / Channel level meter -->
<script setup lang="ts">
/**
 * 水平电平表桥组件 / Horizontal level-meter component
 *
 * 以 dB 刻度渲染线性峰值：-60 dB 到 0 dB 映射为 0-100% 宽度，
 * -12 dB 以上进入黄色区、-3 dB 以上进入红色区，峰值保持以竖线标记。
 * Renders linear peaks on a dB scale: -60 dB to 0 dB maps to 0-100% width,
 * the zone above -12 dB is amber and above -3 dB is red, with the peak hold
 * drawn as a vertical tick.
 */
import { computed } from "vue"

import { cn } from "@/lib/utils"

interface Props {
  /** 当前电平（0-1 线性） / Current level as a linear 0-1 value */
  level?: number
  /** 峰值保持（0-1 线性） / Peak-hold value as a linear 0-1 value */
  peak?: number
  /** 是否禁用（静音等） / Whether disabled (e.g. muted) */
  disabled?: boolean
  /** 紧凑模式（更矮的条） / Compact mode with a shorter bar */
  compact?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  level: 0,
  peak: 0,
  disabled: false,
  compact: false,
})

/** 表桥下限（dB）/ Meter floor in decibels */
const METER_FLOOR_DB = -60

/**
 * 把线性电平转换为 dB 刻度百分比。
 * Convert a linear level into a dB-scaled percentage.
 *
 * Params：
 * - linear: number，0-1 线性电平。
 *   number, linear 0-1 level.
 *
 * Returns:
 * - number：0-100 的宽度百分比 / width percentage from 0 to 100.
 */
function toDbPercent(linear: number): number {
  if (linear <= 0) return 0
  const db = 20 * Math.log10(linear)
  return Math.max(0, Math.min(100, ((db - METER_FLOOR_DB) / -METER_FLOOR_DB) * 100))
}

const fillWidth = computed(() => toDbPercent(props.level))
const peakPosition = computed(() => toDbPercent(props.peak))
/** 黄色区起点（-12 dB 对应的百分比）/ Amber-zone start as the percentage of -12 dB */
const amberStart = computed(() => toDbPercent(10 ** (-12 / 20)))
/** 红色区起点（-3 dB 对应的百分比）/ Red-zone start as the percentage of -3 dB */
const redStart = computed(() => toDbPercent(10 ** (-3 / 20)))
/** 电平进入的色区 / Zone the current level falls into */
const zoneClass = computed(() => {
  if (fillWidth.value >= redStart.value) return "bg-red-500 dark:bg-red-400"
  if (fillWidth.value >= amberStart.value) return "bg-amber-400 dark:bg-amber-300"
  return "bg-emerald-500 dark:bg-emerald-400"
})
</script>

<template>
  <div
    :class="cn('relative w-full overflow-hidden rounded-full bg-muted/60', compact ? 'h-1' : 'h-1.5', disabled && 'opacity-40')"
    role="meter"
    :aria-valuenow="Math.round(fillWidth)"
    aria-valuemin="0"
    aria-valuemax="100"
    aria-label="声道电平"
  >
    <!-- 色区参考背景：黄色区与红色区的位置提示 / Zone reference background marking the amber and red zones -->
    <div class="absolute inset-y-0 bg-amber-400/15" :style="{ left: `${amberStart}%`, width: `${redStart - amberStart}%` }" aria-hidden="true" />
    <div class="absolute inset-y-0 bg-red-500/15" :style="{ left: `${redStart}%`, width: `${100 - redStart}%` }" aria-hidden="true" />
    <!-- 电平填充 / Level fill -->
    <div :class="cn('absolute inset-y-0 left-0 transition-none', zoneClass)" :style="{ width: `${fillWidth}%` }" aria-hidden="true" />
    <!-- 峰值保持标记 / Peak-hold tick -->
    <div
      v-if="peakPosition > 0.5"
      class="absolute inset-y-0 w-0.5 bg-foreground/70"
      :style="{ left: `calc(${peakPosition}% - 1px)` }"
      aria-hidden="true"
    />
  </div>
</template>
