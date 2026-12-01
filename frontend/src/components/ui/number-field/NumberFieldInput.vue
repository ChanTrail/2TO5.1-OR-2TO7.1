<!-- Number Field Input shadcn-vue 组件 / Number Field Input shadcn-vue component -->
<script setup lang="ts">
import type { NumberFieldInputProps } from "reka-ui"
import type { HTMLAttributes } from "vue"
import { reactiveOmit } from "@vueuse/core"
import { cn } from "cn"
import { NumberFieldInput } from "reka-ui"

const props = defineProps<NumberFieldInputProps & { class?: HTMLAttributes["class"] }>()
const delegatedProps = reactiveOmit(props, "class")
</script>

<template>
  <NumberFieldInput
    data-slot="number-field-input"
    :class="cn(
      'placeholder:text-muted-foreground selection:bg-primary selection:text-primary-foreground min-w-0 flex-1 bg-transparent px-2 py-1 text-center text-base outline-none disabled:cursor-not-allowed disabled:opacity-50 md:text-sm',
      props.class,
    )"
    v-bind="delegatedProps"
  />
</template>
