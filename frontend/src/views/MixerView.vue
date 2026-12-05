<!-- 混音器页面视图 / Mixer page view -->
<script setup lang="ts">
/**
 * 混音器页面 / Mixer view
 *
 * 负责组装声道编辑、预览播放、批处理导出和本地配置槽。
 * Assembles channel editing, preview playback, batch export, and local
 * configuration slots.
 */
import { computed, onMounted, ref } from "vue"
import { useRouter } from "vue-router"
import { RefreshCcw, RotateCcw, Save } from "@lucide/vue"

import { backToSetup, fetchExportProgress, startExportAll } from "@/api/mixer"
import AppFooter from "@/components/layout/AppFooter.vue"
import AppHeader from "@/components/layout/AppHeader.vue"
import LoadingOverlay from "@/components/layout/LoadingOverlay.vue"
import AudioFilesPanel from "@/components/mixer/AudioFilesPanel.vue"
import ChannelCard from "@/components/mixer/ChannelCard.vue"
import ConfigSlots from "@/components/mixer/ConfigSlots.vue"
import CurrentAudioBar from "@/components/mixer/CurrentAudioBar.vue"
import MixerStatusBar from "@/components/mixer/MixerStatusBar.vue"
import MixingHint from "@/components/mixer/MixingHint.vue"
import PlaybackControls from "@/components/mixer/PlaybackControls.vue"
import SurroundDiagram from "@/components/mixer/SurroundDiagram.vue"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { getChannelNames, getChannelOrder } from "@/constants/audio"
import { useMixerSession } from "@/composables/useMixerSession"
import { useToast } from "@/composables/useToast"
import type { OutputChannelConfig } from "@/types/mixer"

const mixer = useMixerSession()
const { pushToast } = useToast()
const router = useRouter()
const audioElement = ref<HTMLAudioElement | null>(null)
const loadingVisible = ref(false)
const loadingText = ref("正在处理...")
const loadingProgress = ref<number | null>(null)
const loadingTotal = ref<number | null>(null)
const loadingDetail = ref("")

/** 有序声道条目：键与配置成对携带，避免模板中重复索引产生 undefined / Ordered channel entry carrying key and config together so the template never indexes into a possibly undefined value */
interface OrderedChannelEntry {
  /** 声道键 / Channel key */
  key: string
  /** 声道配置 / Channel configuration */
  config: OutputChannelConfig
}

// 在计算属性内完成键过滤与配置提取，类型守卫保证 config 一定存在。
// Key filtering and config extraction happen inside the computed property;
// the type guard guarantees that config is always present.
const orderedChannels = computed<OrderedChannelEntry[]>(() =>
  getChannelOrder(mixer.channelCount.value)
    .map((key) => ({ key, config: mixer.channelConfig.value[key] }))
    .filter((entry): entry is OrderedChannelEntry => Boolean(entry.config)),
)
const channelNames = computed(() => getChannelNames(mixer.channelCount.value))

/**
 * 显示加载遮罩。
 * Show the loading overlay.
 *
 * Params：
 * - text: string，提示文本。
 *   string, message text.
 * - progress: number | null，当前进度。
 *   number | null, current progress.
 * - total: number | null，总数。
 *   number | null, total count.
 */
function showLoading(text: string, progress: number | null = null, total: number | null = null): void {
  loadingText.value = text
  loadingProgress.value = progress
  loadingTotal.value = total
  loadingVisible.value = true
}

/**
 * 隐藏加载遮罩。
 * Hide the loading overlay.
 *
 * Params：
 *   无 / None
 */
function hideLoading(): void {
  loadingVisible.value = false
  loadingProgress.value = null
  loadingTotal.value = null
  loadingDetail.value = ""
}

/**
 * 全部导出完成后的提示。
 * Notify the user that every file has been exported.
 *
 * 不再自动关闭程序，而是引导用户点击页眉右上角的手动退出按钮。
 * The application no longer closes automatically; the user is guided to the
 * manual exit button in the top-right corner of the header instead.
 *
 * Params：
 *   无 / None
 */
function notifyAllExported(): void {
  pushToast("所有音频已导出完成！如需结束程序，请点击页面右上角的退出按钮。", "success", 6000)
}

/**
 * 选择音频文件。
 * Select an audio file.
 *
 * Params：
 * - index: number，文件序号。
 *   number, file index.
 */
async function handleSelectAudio(index: number): Promise<void> {
  showLoading("正在切换音频文件...")
  await mixer.selectAudio(index)
  hideLoading()
}

/**
 * 返回设置页。
 * Go back to the setup page.
 *
 * 确认后停止播放、请求服务端释放混音会话并跳转；
 * 已导出的文件与分离缓存都会保留。
 * After confirmation the playback stops, the server releases the mixing
 * session, and the router navigates away; exported files and the separation
 * cache are preserved.
 *
 * Params：
 *   无 / None
 */
async function handleBackToSetup(): Promise<void> {
  if (!window.confirm("确定要返回设置页吗？\n当前混音会话将被释放，未保存的配置修改会丢失。\n（已导出的文件和分离缓存会保留）")) return

  mixer.stopAudio()
  showLoading("正在返回设置页...")
  try {
    await backToSetup()
    await router.push("/setup")
  } catch (error) {
    pushToast(`返回设置页失败：${error instanceof Error ? error.message : "未知错误"}`, "error")
  } finally {
    hideLoading()
  }
}

/**
 * 切换声道模式。
 * Switch channel mode.
 *
 * Params：
 * - nextChannelCount: number，新声道数。
 *   number, new channel count.
 */
async function handleSwitchMode(nextChannelCount: number): Promise<void> {
  if (nextChannelCount === mixer.channelCount.value) return
  if (!window.confirm(`确定要切换到 ${nextChannelCount}.1 声道模式吗？\n当前的配置将被重置为新模式的默认配置。`)) return
  showLoading("正在切换声道模式...")
  await mixer.switchMode(nextChannelCount)
  hideLoading()
}

/**
 * 应用当前配置到所有文件。
 * Apply the current configuration to all files.
 *
 * Params：
 *   无 / None
 */
async function handleApplyAll(): Promise<void> {
  if (!window.confirm("确定要将当前配置应用到所有音频文件吗？")) return
  showLoading("正在应用配置到所有文件...")
  await mixer.applyToAll()
  hideLoading()
}

/**
 * 应用当前配置到未导出文件。
 * Apply the current configuration to unexported files.
 *
 * Params：
 *   无 / None
 */
async function handleApplyRemaining(): Promise<void> {
  if (!window.confirm("确定要将当前配置应用到所有未导出的音频文件吗？")) return
  showLoading("正在应用配置...")
  await mixer.applyToRemaining()
  hideLoading()
}

/**
 * 重置到当前基准配置。
 * Reset to the current baseline configuration.
 *
 * Params：
 *   无 / None
 */
function handleResetBaseline(): void {
  if (!window.confirm("确定要将所有声道重置为当前配置吗？")) return
  mixer.stopAudio()
  mixer.resetToBaseline()
  pushToast("已重置为当前配置", "success")
}

/**
 * 重置到服务端默认配置。
 * Reset to the server default configuration.
 *
 * Params：
 *   无 / None
 */
async function handleResetDefault(): Promise<void> {
  if (!window.confirm("确定要重置为服务器端默认配置吗？\n当前的修改将会丢失。")) return
  showLoading("正在重置...")
  await mixer.resetToDefault()
  hideLoading()
}

/**
 * 添加配置槽。
 * Add a configuration slot.
 *
 * Params：
 *   无 / None
 */
function handleAddSlot(): void {
  mixer.addSlot()
}

/**
 * 删除配置槽。
 * Delete a configuration slot.
 *
 * Params：
 * - slotId: number，槽位 ID。
 *   number, slot id.
 */
function handleDeleteSlot(slotId: number): void {
  const name = mixer.getSlotName(slotId)
  if (window.confirm(`确定要删除配置槽「${name}」吗？\n该槽位保存的配置将被移除，且无法恢复。`)) {
    mixer.deleteSlot(slotId)
  }
}

/**
 * 保存到配置槽。
 * Save to a configuration slot.
 *
 * Params：
 * - slotId: number，槽位 ID。
 *   number, slot id.
 */
function handleSaveSlot(slotId: number): void {
  const name = mixer.getSlotName(slotId)
  if (window.confirm(`确定要将当前配置保存到「${name}」吗？\n（注意：静音和独奏状态不会被保存）`)) {
    mixer.saveToSlot(slotId)
  }
}

/**
 * 从配置槽加载。
 * Load from a configuration slot.
 *
 * Params：
 * - slotId: number，槽位 ID。
 *   number, slot id.
 */
async function handleLoadSlot(slotId: number): Promise<void> {
  const name = mixer.getSlotName(slotId)
  if (!window.confirm(`确定要加载「${name}」的配置吗？\n当前未保存的更改将会丢失。`)) return
  showLoading("正在加载配置...")
  mixer.stopAudio()
  await mixer.loadFromSlot(slotId)
  hideLoading()
}

/**
 * 导出当前音频。
 * Export the current audio file.
 *
 * Params：
 *   无 / None
 */
async function handleExportCurrent(): Promise<void> {
  const fileName = mixer.currentAudioName.value
  if (!window.confirm(`确定要导出「${fileName}」的混音吗？\n（注意：独奏和静音状态仅用于预览，导出时将使用设置的实际音量）`)) return

  showLoading("正在导出混音文件...")
  const result = await mixer.exportCurrent()
  hideLoading()

  if (result.success && result.allExported) {
    notifyAllExported()
  } else if (result.success && mixer.hasMultipleFiles.value && mixer.currentAudioIndex.value < mixer.audioFiles.value.length - 1) {
    window.setTimeout(async () => {
      if (window.confirm("是否继续编辑下一个音频文件？")) {
        await handleSelectAudio(mixer.currentAudioIndex.value + 1)
      }
    }, 500)
  }
}

/**
 * 轮询批量导出进度。
 * Poll batch-export progress until it finishes.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - Promise<void>：导出完成 / resolves when export finishes.
 */
async function pollExportProgress(): Promise<void> {
  const data = await fetchExportProgress()
  showLoading("正在导出所有音频文件...", data.progress, data.total)
  if (data.is_exporting) {
    await new Promise((resolve) => window.setTimeout(resolve, 400))
    return pollExportProgress()
  }

  await mixer.refreshAudioFiles()
  const results = data.results || []
  const successCount = results.filter((item) => item.status === "ok").length
  const skipCount = results.filter((item) => item.status === "already_exported").length
  const errors = results.filter((item) => item.status === "error")

  hideLoading()
  pushToast(`导出完成：${successCount} 成功，${skipCount} 已跳过，${errors.length} 失败`, errors.length ? "warning" : "success")
  if (errors.length) {
    window.alert(`以下文件导出失败：\n\n${errors.map((item) => `${item.name}: ${item.error || "未知错误"}`).join("\n")}`)
  }
  if (data.all_exported) notifyAllExported()
}

/**
 * 导出所有未导出音频。
 * Export all unexported audio files.
 *
 * Params：
 *   无 / None
 */
async function handleExportAll(): Promise<void> {
  if (!window.confirm("确定要导出所有音频文件吗？\n这可能需要一些时间。")) return
  showLoading("正在导出所有音频文件...", 0, 0)
  try {
    await startExportAll()
    await pollExportProgress()
  } catch (error) {
    hideLoading()
    pushToast(`导出失败：${error instanceof Error ? error.message : "未知错误"}`, "error")
  }
}

onMounted(async () => {
  mixer.attachAudioPlayer(audioElement.value)
  showLoading("正在加载混音会话...")
  try {
    await mixer.loadStatus()
  } catch (error) {
    pushToast(`加载混音会话失败：${error instanceof Error ? error.message : "未知错误"}`, "error")
  } finally {
    hideLoading()
  }
})
</script>

<template>
  <div class="flex min-h-screen flex-col">
    <AppHeader :badge="mixer.sourceLayoutLabel.value" subtitle="调整每个声道的音源音量，实时预览混音效果" />

    <main class="mx-auto flex w-full max-w-7xl flex-1 flex-col gap-5 px-4 py-6 sm:px-6 lg:px-8">
      <MixerStatusBar
        :ready="mixer.isReady.value"
        :layout-label="mixer.sourceLayoutLabel.value"
        :channel-count="mixer.channelCount.value"
        @switch-mode="handleSwitchMode"
        @back="handleBackToSetup"
      />

      <Card class="bg-card/75">
        <CardContent class="flex flex-wrap items-center justify-between gap-2 p-3">
          <div>
            <p class="text-xs text-muted-foreground">音频分离阶段实际使用的计算设备</p>
            <p class="text-sm font-semibold" :class="mixer.runtimeDeviceType.value === 'xpu' ? 'text-emerald-500' : ''">{{ mixer.runtimeDevice.value }}</p>
          </div>
          <span v-if="mixer.runtimeDeviceType.value === 'xpu'" class="rounded-full bg-emerald-500/15 px-2.5 py-1 text-xs font-semibold text-emerald-600">Intel XPU 已确认</span>
        </CardContent>
      </Card>

      <Transition name="fade-slide">
        <AudioFilesPanel
          v-if="mixer.hasMultipleFiles.value"
          :files="mixer.audioFiles.value"
          :current-index="mixer.currentAudioIndex.value"
          @select="handleSelectAudio"
          @apply-all="handleApplyAll"
          @apply-remaining="handleApplyRemaining"
          @export-all="handleExportAll"
        />
      </Transition>

      <Transition name="fade-slide">
        <CurrentAudioBar
          v-if="mixer.audioFiles.value.length"
          :files="mixer.audioFiles.value"
          :current-index="mixer.currentAudioIndex.value"
          @navigate="(direction) => handleSelectAudio(mixer.currentAudioIndex.value + direction)"
        />
      </Transition>

      <SurroundDiagram
        :channel-count="mixer.channelCount.value"
        :muted="mixer.channelMuted.value"
        :solo="mixer.channelSolo.value"
        :levels="mixer.channelLevels.value"
        :peaks="mixer.channelPeakHolds.value"
        @solo="mixer.toggleChannelSolo"
      />

      <PlaybackControls
        :can-play="mixer.canPlayPreview.value"
        :is-playing="mixer.isPlaying.value"
        :current-time="mixer.currentTime.value"
        :duration="mixer.duration.value"
        :master-volume="mixer.masterVolume.value"
        @play="mixer.playAudio"
        @pause="mixer.pauseAudio"
        @stop="mixer.stopAudio"
        @seek="mixer.seekAudio"
        @update-master-volume="mixer.updateMasterVolume"
      />

      <Card class="bg-card/75">
        <CardContent class="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
          <p class="text-sm text-muted-foreground">
            当前：<span class="font-medium text-primary">{{ mixer.currentConfigSlot.value ? mixer.getSlotName(mixer.currentConfigSlot.value) : "未保存的配置" }}</span>
          </p>
          <div class="flex flex-wrap gap-2">
            <Button variant="secondary" @click="handleResetBaseline"><RefreshCcw class="size-4" /> 重置为当前配置</Button>
            <Button variant="destructive" @click="handleResetDefault"><RotateCcw class="size-4" /> 重置为默认配置</Button>
          </div>
        </CardContent>
      </Card>

      <ConfigSlots
        :slots="mixer.slots.value"
        :current-slot="mixer.currentConfigSlot.value"
        :channel-count="mixer.channelCount.value"
        @add="handleAddSlot"
        @update-name="mixer.updateSlotName"
        @save="handleSaveSlot"
        @load="handleLoadSlot"
        @remove="handleDeleteSlot"
      />

      <MixingHint />

      <section class="grid gap-4 md:grid-cols-2 2xl:grid-cols-3">
        <TransitionGroup name="fade-slide">
          <ChannelCard
            v-for="entry in orderedChannels"
            :key="entry.key"
            :channel-key="entry.key"
            :title="channelNames[entry.key]?.name || entry.key"
            :config="entry.config"
            :muted="mixer.channelMuted.value[entry.key]"
            :solo="mixer.channelSolo.value[entry.key]"
            :level="mixer.channelLevels.value[entry.key] || 0"
            :peak="mixer.channelPeakHolds.value[entry.key] || 0"
            @update-volume="mixer.updateSourceVolume"
            @reset="mixer.resetChannel"
            @toggle-mute="mixer.toggleChannelMute"
            @toggle-solo="mixer.toggleChannelSolo"
          />
        </TransitionGroup>
      </section>

      <div class="flex justify-center">
        <Button size="lg" class="min-w-56" @click="handleExportCurrent"><Save class="size-4" /> 导出混音</Button>
      </div>
    </main>

    <AppFooter />
    <audio ref="audioElement" crossorigin="anonymous" class="hidden" />
    <LoadingOverlay
      :visible="loadingVisible"
      :text="loadingText"
      :progress="loadingProgress"
      :total="loadingTotal"
      :detail="loadingDetail"
    />
  </div>
</template>
