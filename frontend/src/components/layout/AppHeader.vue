<!-- 全局页眉组件 / Global header component -->
<script setup lang="ts">
/**
 * 应用页头组件 / Application header component
 *
 * 右上角提供手动退出按钮；退出成功后显示全屏遮罩提示用户关闭页面。
 * Provides a manual exit button in the top-right corner; after a successful
 * shutdown a full-screen overlay asks the user to close the page.
 */
import { ref } from "vue"
import { AudioLines, Power } from "@lucide/vue"

import { shutdownServer } from "@/api/mixer"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { useToast } from "@/composables/useToast"

interface Props {
  /** 副标题 / Subtitle */
  subtitle?: string
  /** 布局徽标 / Optional layout badge */
  badge?: string
}

withDefaults(defineProps<Props>(), {
  subtitle: "立体声转 5.1 / 7.1 声道 v4.1.0 by ChanTrail",
  badge: "",
})

const { pushToast } = useToast()

/** 是否正在请求退出 / Whether a shutdown request is in flight */
const exiting = ref(false)
/** 服务端是否已确认退出 / Whether the server has confirmed shutdown */
const exited = ref(false)

/**
 * 手动退出程序。
 * Exit the application manually.
 *
 * 依次确认退出与临时文件清理，然后请求服务端关闭；
 * 成功后显示全屏遮罩，因为浏览器通常不允许脚本关闭非脚本打开的标签页。
 * Confirms the exit and temporary-file cleanup in sequence, then asks the
 * server to shut down; on success a full-screen overlay is shown because
 * browsers usually block scripts from closing tabs they did not open.
 *
 * Params：
 *   无 / None
 */
async function handleExit(): Promise<void> {
  if (exiting.value || exited.value) return
  if (!window.confirm("确定要退出程序吗？")) return

  const deleteTemp = window.confirm("是否删除分离的临时音频文件？\n选择[确定]删除，选择[取消]保留。")
  exiting.value = true
  try {
    await shutdownServer(deleteTemp)
    exited.value = true
    // 尽力关闭标签页；被浏览器拦截时由遮罩提示用户手动关闭。
    // Best-effort tab close; the overlay prompts the user when the browser blocks it.
    window.close()
  } catch (error) {
    pushToast(`退出请求失败：${error instanceof Error ? error.message : "未知错误"}`, "error")
  } finally {
    exiting.value = false
  }
}
</script>

<template>
  <header class="relative mx-auto flex w-full max-w-7xl flex-col items-center gap-3 px-4 pt-8 text-center sm:px-6 lg:px-8">
    <Button
      variant="ghost"
      size="sm"
      class="absolute right-4 top-2 gap-1.5 text-muted-foreground hover:text-destructive sm:right-6 lg:right-8"
      :disabled="exiting || exited"
      title="退出程序"
      @click="handleExit"
    >
      <Power class="size-4" aria-hidden="true" />
      <span class="hidden sm:inline">退出</span>
    </Button>

    <div class="flex flex-wrap items-center justify-center gap-3">
      <h1 class="flex items-center justify-center gap-3 text-balance text-3xl font-bold tracking-tight text-primary drop-shadow-sm sm:text-4xl">
        <AudioLines class="size-9 shrink-0 sm:size-10" aria-hidden="true" />
        <span>立体声转5.1&amp;7.1声道混音工具</span>
      </h1>
      <Transition name="fade-slide">
        <Badge v-if="badge" variant="secondary" class="text-sm">
          {{ badge }}
        </Badge>
      </Transition>
    </div>
    <p class="text-sm text-muted-foreground sm:text-base">{{ subtitle }}</p>

    <Transition name="fade">
      <div
        v-if="exited"
        class="fixed inset-0 z-[60] flex items-center justify-center bg-background/90 p-4 backdrop-blur-sm"
        role="status"
        aria-live="polite"
      >
        <div class="flex w-full max-w-sm flex-col items-center gap-4 rounded-2xl border bg-card/90 p-6 shadow-2xl">
          <Power class="size-12 text-primary" aria-hidden="true" />
          <p class="text-center text-base font-semibold">程序已退出</p>
          <p class="text-center text-sm text-muted-foreground">本地服务已关闭，可以安全关闭此页面。</p>
        </div>
      </div>
    </Transition>
  </header>
</template>
