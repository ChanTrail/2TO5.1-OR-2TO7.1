<!-- Number Field Increment shadcn-vue 组件 / Number Field Increment shadcn-vue component -->
<script setup lang="ts">
import type { NumberFieldIncrementProps } from "reka-ui"
import type { HTMLAttributes } from "vue"
import { Plus } from "@lucide/vue"
import { reactiveOmit } from "@vueuse/core"
import { cn } from "cn"
import { NumberFieldIncrement } from "reka-ui"

const props = defineProps<NumberFieldIncrementProps & { class?: HTMLAttributes["class"] }>()
const delegatedProps = reactiveOmit(props, "class")
</script>

<template>
  <NumberFieldIncrement
    data-slot="number-field-increment"
    :class="cn(
      'text-muted-foreground hover:bg-accent hover:text-foreground flex h-full w-8 shrink-0 items-center justify-center border-l transition-colors disabled:pointer-events-none disabled:opacity-50',
      props.class,
    )"
    v-bind="delegatedProps"
  >
    <slot>
      <Plus class="size-3.5" aria-hidden="true" />
    </slot>
  </NumberFieldIncrement>
</template>
