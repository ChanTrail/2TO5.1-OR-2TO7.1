<!-- Number Field Content shadcn-vue 组件 / Number Field Content shadcn-vue component -->
<script setup lang="ts">
import type { HTMLAttributes } from "vue"
import { cn } from "cn"

const props = defineProps<{
  class?: HTMLAttributes["class"]
}>()
</script>

<template>
  <div
    data-slot="number-field-content"
    :class="cn(
      'border-input bg-transparent flex h-9 w-full items-center overflow-hidden rounded-md border shadow-xs transition-[color,box-shadow] focus-within:border-ring focus-within:ring-ring/50 focus-within:ring-3 has-[:disabled]:cursor-not-allowed has-[:disabled]:opacity-50',
      props.class,
    )"
  >
    <slot />
  </div>
</template>
