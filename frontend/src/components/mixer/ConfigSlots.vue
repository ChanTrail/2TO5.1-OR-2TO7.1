<!-- 本地混音配置槽组件 / Local mixing configuration slot component -->
<script setup lang="ts">
/**
 * 本地配置槽组件 / Local configuration-slot component
 */
import { Download, Plus, Save, SlidersHorizontal, Trash2 } from "@lucide/vue"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { cn } from "@/lib/utils"
import type { ConfigSlot } from "@/types/mixer"

interface Props {
  /** 槽位列表 / Slot list */
  slots: ConfigSlot[]
  /** 当前槽位 / Current slot id */
  currentSlot: number | null
  /** 声道数 / Channel count */
  channelCount: number
}

const props = defineProps<Props>()

const emit = defineEmits<{
  /** 添加配置槽 / Add a slot */
  add: []
  /** 更新槽位名称 / Update slot name */
  updateName: [slotId: number, name: string]
  /** 保存到槽位 / Save to slot */
  save: [slotId: number]
  /** 从槽位加载 / Load from slot */
  load: [slotId: number]
  /** 删除槽位 / Delete slot */
  remove: [slotId: number]
}>()

/**
 * 获取当前槽位名称。
 * Get the current slot name.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - string：当前槽位名称 / current slot name.
 */
function getCurrentSlotName(): string {
  return props.slots.find((slot) => slot.id === props.currentSlot)?.name || "未保存的配置"
}

/**
 * 同步槽位名称。
 * Synchronize a slot name.
 *
 * Params：
 * - slotId: number，槽位 ID。
 *   number, slot id.
 * - value: string | number，输入值。
 *   string | number, input value.
 */
function updateSlotName(slotId: number, value: string | number): void {
  emit("updateName", slotId, String(value))
}
</script>

<template>
  <Card class="bg-card/75">
    <CardHeader class="flex flex-col gap-3 space-y-0 sm:flex-row sm:items-center sm:justify-between">
      <div class="space-y-1">
        <CardTitle class="flex items-center gap-2 text-lg"><SlidersHorizontal class="size-5 text-primary" />配置槽</CardTitle>
        <p class="text-sm text-muted-foreground">
          {{ channelCount }}.1 声道 ·
          <span :class="currentSlot ? 'text-primary' : 'text-muted-foreground'">
            当前：{{ getCurrentSlotName() }}
          </span>
        </p>
      </div>
      <Button size="sm" class="shrink-0" @click="emit('add')">
        <Plus class="size-4" /> 添加配置槽
      </Button>
    </CardHeader>
    <CardContent>
      <TransitionGroup v-if="slots.length" name="fade-slide" tag="div" class="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
        <div
          v-for="slot in slots"
          :key="slot.id"
          :class="cn(
            'space-y-3 rounded-xl border bg-background/40 p-3 transition-colors',
            slot.config && 'border-primary/40',
            slot.id === currentSlot && 'border-primary',
          )"
        >
          <div class="flex items-center gap-2">
            <Input
              :model-value="slot.name"
              maxlength="30"
              class="bg-background/50"
              @update:model-value="(value) => updateSlotName(slot.id, value)"
            />
            <Button
              variant="ghost"
              size="icon"
              class="shrink-0 text-muted-foreground hover:text-destructive"
              title="删除此配置槽"
              aria-label="删除此配置槽"
              @click="emit('remove', slot.id)"
            >
              <Trash2 class="size-4" />
            </Button>
          </div>
          <div class="grid grid-cols-2 gap-2">
            <Button size="sm" variant="secondary" @click="emit('save', slot.id)"><Save class="size-4" /> 保存</Button>
            <Button size="sm" :disabled="!slot.config" @click="emit('load', slot.id)"><Download class="size-4" /> 加载</Button>
          </div>
        </div>
      </TransitionGroup>
      <p v-else class="rounded-xl border border-dashed py-6 text-center text-sm text-muted-foreground">
        暂无配置槽，点击「添加配置槽」将当前混音保存为预设。
      </p>
    </CardContent>
  </Card>
</template>
