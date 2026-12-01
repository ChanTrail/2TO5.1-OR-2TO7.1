<!-- 目录输入与浏览组件 / Directory input and browse component -->
<script setup lang="ts">
/**
 * 目录输入与浏览组件 / Directory input and browse component
 */
import { FolderOpen } from "@lucide/vue"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"

interface Props {
  /** 字段 ID / Field identifier */
  id: string
  /** 标签 / Label */
  label: string
  /** 当前值 / Current model value */
  modelValue: string
  /** 输入提示 / Placeholder */
  placeholder?: string
  /** 是否正在浏览 / Whether browsing */
  browsing?: boolean
}

withDefaults(defineProps<Props>(), {
  placeholder: "输入路径或点击浏览选择目录...",
  browsing: false,
})

const emit = defineEmits<{
  /** 输入值更新 / Input value update */
  "update:modelValue": [value: string]
  /** 打开目录选择器 / Open directory picker */
  browse: []
}>()

/**
 * 向父组件同步输入值。
 * Synchronize input value to the parent.
 *
 * Params：
 * - event: Event，原生输入事件。
 *   Event, native input event.
 */
function handleInput(event: Event): void {
  emit("update:modelValue", (event.target as HTMLInputElement).value)
}
</script>

<template>
  <div class="space-y-2 rounded-xl border bg-card/60 p-4">
    <Label :for="id" class="text-sm text-muted-foreground">{{ label }}</Label>
    <div class="flex flex-col gap-2 sm:flex-row">
      <Input
        :id="id"
        :model-value="modelValue"
        :placeholder="placeholder"
        class="min-w-0 flex-1 bg-background/50"
        @input="handleInput"
      />
      <Button type="button" variant="secondary" :disabled="browsing" class="sm:w-28" @click="$emit('browse')">
        <FolderOpen class="size-4" />{{ browsing ? "选择中..." : "浏览" }}
      </Button>
    </div>
  </div>
</template>
