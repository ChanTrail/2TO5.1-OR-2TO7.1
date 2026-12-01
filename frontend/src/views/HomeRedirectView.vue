<!-- 首页重定向视图 / Home redirect view -->
<script setup lang="ts">
/**
 * 首页重定向视图 / Home redirect view
 */
import { onMounted } from "vue"
import { useRouter } from "vue-router"

import { fetchMixerStatus } from "@/api/mixer"
import LoadingOverlay from "@/components/layout/LoadingOverlay.vue"
import { useToast } from "@/composables/useToast"

const router = useRouter()
const { pushToast } = useToast()

onMounted(async () => {
  try {
    const status = await fetchMixerStatus()
    await router.replace(status.is_ready ? "/mixer" : "/setup")
  } catch {
    pushToast("无法读取会话状态，已进入设置页", "warning")
    await router.replace("/setup")
  }
})
</script>

<template>
  <LoadingOverlay :visible="true" text="正在加载混音会话..." />
</template>
