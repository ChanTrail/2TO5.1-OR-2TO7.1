<!-- Number Field Decrement shadcn-vue 组件 / Number Field Decrement shadcn-vue component -->
<script setup lang="ts">
import type { NumberFieldDecrementProps } from "reka-ui"
import type { HTMLAttributes } from "vue"
import { Minus } from "@lucide/vue"
import { reactiveOmit } from "@vueuse/core"
import { cn } from "cn"
import { NumberFieldDecrement } from "reka-ui"

const props = defineProps<NumberFieldDecrementProps & { class?: HTMLAttributes["class"] }>()
const delegatedProps = reactiveOmit(props, "class")
</script>

<template>
  <NumberFieldDecrement
    data-slot="number-field-decrement"
    :class="cn(
      'text-muted-foreground hover:bg-accent hover:text-foreground flex h-full w-8 shrink-0 items-center justify-center border-r transition-colors disabled:pointer-events-none disabled:opacity-50',
      props.class,
    )"
    v-bind="delegatedProps"
  >
    <slot>
      <Minus class="size-3.5" aria-hidden="true" />
    </slot>
  </NumberFieldDecrement>
</template>
