<!-- 处理设置页面视图 / Processing setup page view -->
<script setup lang="ts">
/**
 * 设置页面 / Setup view
 *
 * 负责选择硬件、模型、声道模式与输入输出目录，然后启动分离处理。
 * Handles hardware, model, channel-mode, and input/output directory selection
 * before starting separation.
 */
import { computed, onBeforeUnmount, onMounted, reactive, ref } from "vue"
import type { Component } from "vue"
import { AudioWaveform, CircleAlert, CircleCheck, Clapperboard, Cpu, FolderOpen, Gauge, Gpu, Info, Music, RefreshCw, Rocket, Waypoints } from "@lucide/vue"
import { useRouter } from "vue-router"

import { browseDirectory, fetchComputeDevices, fetchModels, fetchProcessingStatus, scanInputAudio, startProcessing } from "@/api/mixer"
import AppFooter from "@/components/layout/AppFooter.vue"
import AppHeader from "@/components/layout/AppHeader.vue"
import LoadingOverlay from "@/components/layout/LoadingOverlay.vue"
import DirectoryField from "@/components/setup/DirectoryField.vue"
import OptionCard from "@/components/setup/OptionCard.vue"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { useToast } from "@/composables/useToast"
import type { AudioInputScan, ComputeBackendStatus, ComputeDevicesResponse, ModelInfo, ProcessingConfig } from "@/types/mixer"

const router = useRouter()
const { pushToast } = useToast()

const config = reactive<ProcessingConfig>({
  hardware: "1",
  model: "0",
  channel: "1",
  inputDir: "",
  outputDir: "",
})

const models = ref<ModelInfo[]>([])
const loadingModels = ref(true)
const devices = ref<ComputeDevicesResponse | null>(null)
const loadingDevices = ref(false)
const deviceError = ref("")
const audioScan = ref<AudioInputScan | null>(null)
const scanningInput = ref(false)
const actualInferenceDevice = ref("尚未开始推理")
const actualInferenceDeviceType = ref("unknown")
const processing = ref(false)
const processingText = ref("正在处理...")
const processingProgress = ref<number | null>(null)
const processingDetail = ref("")
const statusMessage = ref("请选择输入和输出目录")
const statusVariant = ref<"muted" | "success" | "error">("muted")
const browsing = reactive({ input: false, output: false })
let pollTimer: number | undefined

const isReady = computed(() => Boolean(config.inputDir.trim() && config.outputDir.trim()))
const musicModels = computed(() => models.value.filter((model) => model.source_layout === "music"))
const cinematicModels = computed(() => models.value.filter((model) => model.source_layout === "cinematic"))
const modelFamilies = computed(() => [
  { key: "music", icon: Music, title: "音乐分离模型", empty: "未检测到可用的音乐分离模型", models: musicModels.value },
  { key: "cinematic", icon: Clapperboard, title: "影视剧分离模型", empty: "未检测到可用的影视剧分离模型", models: cinematicModels.value },
])
const statusIcon = computed<Component>(() => {
  if (statusVariant.value === "success") return CircleCheck
  if (statusVariant.value === "error") return CircleAlert
  return Info
})

const selectedDeviceTitle = computed(() => {
  switch (devices.value?.selected_device.type) {
    case "cuda":
      return "NVIDIA CUDA"
    case "xpu":
      return "Intel XPU"
    case "mps":
      return "Apple MPS"
    case "cpu":
      return "CPU 回退"
    default:
      return "等待检测"
  }
})

function describeBackend(backend: ComputeBackendStatus, label: string): string {
  if (backend.available) {
    const count = backend.device_count > 1 ? ` · ${backend.device_count} 台设备` : ""
    return `${backend.device_name || label}${count}`
  }
  if (backend.error) return `检测提示：${backend.error}`
  return "未检测到可用设备"
}

const hardwareOptions = [
  { value: "1", icon: Gpu, title: "GPU（自动）", description: "优先 CUDA，其次 Intel XPU" },
  { value: "2", icon: Cpu, title: "CPU", description: "强制使用 CPU，不调用显卡" },
]

const channelOptions = [
  { value: "1", icon: AudioWaveform, title: "5.1 声道", description: "6 声道环绕" },
  { value: "2", icon: Waypoints, title: "7.1 声道", description: "8 声道环绕" },
]

/**
 * 更新准备状态提示。
 * Update readiness status text.
 *
 * Params：
 *   无 / None
 */
function refreshStatus(): void {
  if (statusVariant.value === "error") return
  if (isReady.value) {
    statusMessage.value = "准备就绪，点击开始处理"
    statusVariant.value = "success"
  } else {
    statusMessage.value = "请选择输入和输出目录"
    statusVariant.value = "muted"
  }
}

/**
 * 获取模型卡片图标。
 * Get the icon for a model card.
 *
 * Params：
 * - model: ModelInfo，模型信息。
 *   ModelInfo, model information.
 *
 * Returns:
 * - string：图标 / icon.
 */
function getModelIcon(model: ModelInfo): Component {
  return model.source_layout === "cinematic" ? Clapperboard : Music
}

/**
 * 加载模型列表。
 * Load available models.
 *
 * Params：
 *   无 / None
 */
async function loadModels(): Promise<void> {
  loadingModels.value = true
  try {
    const data = await fetchModels()
    models.value = data.models
    config.model = data.current || data.models[0]?.id || "0"
  } catch (error) {
    statusMessage.value = `模型列表加载失败：${error instanceof Error ? error.message : "未知错误"}`
    statusVariant.value = "error"
  } finally {
    loadingModels.value = false
  }
}

/**
 * 检测 WebUI 当前 Python/PyTorch 环境中的计算设备。
 * Inspect compute devices from the same Python/PyTorch runtime that processes audio.
 */
async function loadComputeDevices(): Promise<void> {
  loadingDevices.value = true
  deviceError.value = ""
  try {
    devices.value = await fetchComputeDevices()
  } catch (error) {
    devices.value = null
    deviceError.value = error instanceof Error ? error.message : "计算设备检测失败"
  } finally {
    loadingDevices.value = false
  }
}

/**
 * 打开目录选择器。
 * Open the directory picker.
 *
 * Params：
 * - type: "input" | "output"，目录类型。
 *   "input" | "output", directory type.
 */
async function handleBrowse(type: "input" | "output"): Promise<void> {
  browsing[type] = true
  try {
    const data = await browseDirectory(type)
    if (data.path) {
      if (type === "input") config.inputDir = data.path
      else config.outputDir = data.path
      refreshStatus()
    }
  } catch (error) {
    pushToast(`目录选择失败：${error instanceof Error ? error.message : "未知错误"}`, "error")
  } finally {
    browsing[type] = false
  }
}

/**
 * Clear stale scan results after the input folder changes.
 */
function onInputDirectoryChange(): void {
  audioScan.value = null
  refreshStatus()
}

/** Read audio-channel metadata without decoding whole files. */
async function handleScanInput(): Promise<void> {
  if (!config.inputDir.trim() || scanningInput.value) return
  scanningInput.value = true
  try {
    audioScan.value = await scanInputAudio(config.inputDir)
    const multi = audioScan.value.multichannel_files.length
    const unknown = audioScan.value.unknown_files.length
    statusVariant.value = multi || unknown ? "muted" : "success"
    statusMessage.value = multi || unknown
      ? `扫描完成：${audioScan.value.total_files} 个文件，${multi} 个多声道，${unknown} 个声道数未知；启动时需要确认。`
      : `扫描完成：${audioScan.value.total_files} 个文件，全部为单/双声道。`
  } catch (error) {
    audioScan.value = null
    statusVariant.value = "error"
    statusMessage.value = error instanceof Error ? error.message : "输入音轨扫描失败"
  } finally {
    scanningInput.value = false
  }
}

/**
 * 轮询分离处理状态。
 * Poll separation processing status.
 *
 * Params：
 *   无 / None
 */
async function pollProcessing(): Promise<void> {
  try {
    const data = await fetchProcessingStatus()
    processingText.value = data.message || "正在处理..."
    if (data.runtime_device) actualInferenceDevice.value = data.runtime_device
    if (data.runtime_device_type) actualInferenceDeviceType.value = data.runtime_device_type

    if (typeof data.progress === "number") {
      processingProgress.value = data.progress
      processingDetail.value = ""
    } else {
      processingProgress.value = null
      processingDetail.value = data.progress || ""
    }
    if (data.performance_summary) {
      processingDetail.value = data.performance_summary
    }

    if (data.status === "ready") {
      processing.value = false
      pushToast("音频处理完成，进入混音器", "success")
      await router.push("/mixer")
      return
    }

    if (data.status === "error") {
      processing.value = false
      statusVariant.value = "error"
      statusMessage.value = `${data.message || "处理失败"}${data.error ? `\n${data.error}` : ""}`
      return
    }
  } catch (error) {
    processingDetail.value = error instanceof Error ? error.message : "状态查询失败"
  }

  pollTimer = window.setTimeout(pollProcessing, 600)
}

/**
 * 启动音频处理。
 * Start audio processing.
 *
 * Params：
 *   无 / None
 */
async function handleStart(): Promise<void> {
  if (!isReady.value || processing.value) return

  processing.value = true
  processingText.value = "正在扫描音频文件..."
  processingProgress.value = null
  processingDetail.value = ""
  actualInferenceDevice.value = "等待推理器确认…"
  actualInferenceDeviceType.value = "unknown"

  try {
    let result = await startProcessing({ ...config, confirm_multichannel: false })
    if (result.status === "confirmation_required") {
      const scan = result.scan
      const multi = scan?.multichannel_files ?? []
      const unknown = scan?.unknown_files ?? []
      const examples = [
        ...multi.slice(0, 6).map((track) => `• ${track.name}: ${track.channel_layout || `${track.channels} 声道`}`),
        ...unknown.slice(0, 3).map((track) => `• ${track.name}: 声道数未知`),
      ].join("\n")
      const prompt = [
        "检测到多声道或无法识别声道数的输入音轨。",
        `多声道文件：${multi.length}；声道数未知：${unknown.length}`,
        "",
        examples,
        "",
        "继续后会保留并处理原始音轨的全部声道，不会自动下混。",
        "6 声道约有双声道 3 倍、8 声道约 4 倍的声道处理量。",
        "确定继续吗？",
      ].join("\n")
      if (!window.confirm(prompt)) {
        processing.value = false
        statusVariant.value = "muted"
        statusMessage.value = "已取消；没有启动分离任务。"
        return
      }
      result = await startProcessing({ ...config, confirm_multichannel: true })
    }
    if (result.status !== "ok") throw new Error(result.error || "处理任务启动失败")
    await pollProcessing()
  } catch (error) {
    processing.value = false
    statusVariant.value = "error"
    statusMessage.value = error instanceof Error ? error.message : "处理启动失败"
  }
}

onMounted(() => {
  void loadModels()
  void loadComputeDevices()
})
onBeforeUnmount(() => {
  if (pollTimer !== undefined) window.clearTimeout(pollTimer)
})
</script>

<template>
  <div class="flex min-h-screen flex-col">
    <AppHeader />

    <main class="mx-auto grid w-full max-w-7xl flex-1 gap-6 px-4 py-8 sm:px-6 lg:grid-cols-2 lg:px-8">
      <section class="space-y-6">
        <Card class="bg-card/75">
          <CardHeader>
            <CardTitle class="flex items-center gap-2"><Gauge class="size-5 text-primary" />处理模式</CardTitle>
          </CardHeader>
          <CardContent class="grid gap-3 sm:grid-cols-2">
            <OptionCard
              v-for="option in hardwareOptions"
              :key="option.value"
              v-bind="option"
              :selected="config.hardware === option.value"
              @select="config.hardware = option.value"
            />
          </CardContent>
        </Card>

        <Card class="bg-card/75">
          <CardHeader class="pb-3">
            <div class="flex items-center justify-between gap-3">
              <div class="space-y-1">
                <CardTitle class="flex items-center gap-2"><Gpu class="size-5 text-primary" />运行环境检测</CardTitle>
                <p class="text-xs text-muted-foreground">直接读取当前 WebUI 使用的 Python / PyTorch 环境</p>
              </div>
              <Button variant="ghost" size="sm" :disabled="loadingDevices" @click="loadComputeDevices">
                <RefreshCw class="size-4" :class="{ 'animate-spin': loadingDevices }" />
                重新检测
              </Button>
            </div>
          </CardHeader>
          <CardContent class="space-y-3">
            <Skeleton v-if="loadingDevices && !devices" class="h-28 rounded-xl" />
            <Alert v-else-if="deviceError" class="border-destructive/50 bg-destructive/10">
              <CircleAlert class="mt-0.5" />
              <AlertDescription>设备状态读取失败：{{ deviceError }}</AlertDescription>
            </Alert>
            <template v-else-if="devices">
              <div
                class="rounded-xl border p-4"
                :class="config.hardware === '1' && devices.selected_device.type === 'cpu'
                  ? 'border-amber-500/40 bg-amber-950/25'
                  : 'border-primary/30 bg-primary/5'"
              >
                <div class="flex flex-wrap items-center justify-between gap-2">
                  <span class="text-sm text-muted-foreground">GPU 自动模式的首选设备</span>
                  <span class="text-base font-semibold">{{ selectedDeviceTitle }}</span>
                </div>
                <p class="mt-1 break-words text-sm">{{ devices.selected_device.name }}</p>
                <p class="mt-2 text-xs text-muted-foreground">PyTorch {{ devices.pytorch_version }}</p>
              </div>

              <div class="rounded-lg border border-border/70 bg-background/30 p-3">
                <div class="flex flex-wrap items-center justify-between gap-2">
                  <p class="text-xs font-medium text-muted-foreground">首选加速设备张量自检</p>
                  <span
                    class="text-xs font-semibold"
                    :class="devices.device_test.passed === true
                      ? 'text-emerald-300'
                      : devices.device_test.passed === false
                        ? 'text-destructive'
                        : 'text-muted-foreground'"
                  >
                    {{ devices.device_test.passed === true ? "通过" : devices.device_test.passed === false ? "失败" : "未执行（CPU）" }}
                  </span>
                </div>
                <p v-if="devices.device_test.error" class="mt-1 break-words text-xs text-destructive">{{ devices.device_test.error }}</p>
                <p v-else-if="devices.device_test.passed === true" class="mt-1 text-xs text-muted-foreground">
                  已在首选加速设备上完成最小张量运算并同步。
                </p>
                <p v-else class="mt-1 text-xs text-muted-foreground">
                  当前没有可用加速设备，因此未执行 GPU 张量测试。
                </p>
              </div>

              <div class="mt-3 rounded-lg border border-primary/20 bg-background/40 p-3">
                <p class="text-xs font-medium text-muted-foreground">推理子进程实际使用的设备</p>
                <p class="mt-1 break-words text-sm font-semibold" :class="actualInferenceDeviceType === 'xpu' ? 'text-emerald-500' : ''">{{ actualInferenceDevice }}</p>
                <p class="mt-1 text-xs text-muted-foreground">该字段来自 separator/inference.py 输出的 Using device 日志，而不是仅根据驱动或设备可用性推测。</p>
              </div>

              <div class="grid gap-2 sm:grid-cols-2">
                <div class="rounded-lg border border-border/70 bg-background/30 p-3">
                  <p class="text-xs font-medium text-muted-foreground">NVIDIA CUDA</p>
                  <p class="mt-1 break-words text-sm">{{ describeBackend(devices.cuda, "CUDA") }}</p>
                </div>
                <div class="rounded-lg border border-border/70 bg-background/30 p-3">
                  <p class="text-xs font-medium text-muted-foreground">Intel XPU</p>
                  <p class="mt-1 break-words text-sm">{{ describeBackend(devices.xpu, "Intel XPU") }}</p>
                </div>
              </div>

              <Alert v-if="config.hardware === '2'" class="border-amber-500/40 bg-amber-950/25 text-amber-100">
                <Info class="mt-0.5" />
                <AlertDescription>当前选择了 CPU 模式，即使检测到显卡，分离任务也会被强制交给 CPU。</AlertDescription>
              </Alert>
              <Alert v-else-if="devices.selected_device.type === 'cpu'" class="border-amber-500/40 bg-amber-950/25 text-amber-100">
                <CircleAlert class="mt-0.5" />
                <AlertDescription>GPU 自动模式没有找到可用的 CUDA、Intel XPU 或 MPS 设备，推理器将回退到 CPU。请检查显卡驱动及 PyTorch 运行环境。</AlertDescription>
              </Alert>
              <Alert v-else-if="devices.device_test.passed === false" class="border-destructive/50 bg-destructive/10">
                <CircleAlert class="mt-0.5" />
                <AlertDescription>检测到了 {{ selectedDeviceTitle }}，但最小张量运算失败。此时不能确认加速推理可正常工作；请检查显卡驱动，或暂时切换到 CPU 模式。实际分离仍可能失败。</AlertDescription>
              </Alert>
              <Alert v-else-if="devices.selected_device.type === 'xpu'" class="border-emerald-500/40 bg-emerald-950/25 text-emerald-100">
                <CircleCheck class="mt-0.5" />
                <AlertDescription>已检测到 Intel XPU：{{ devices.selected_device.name }}。GPU 自动模式会使用该设备进行分离。</AlertDescription>
              </Alert>
              <Alert v-else class="border-emerald-500/40 bg-emerald-950/25 text-emerald-100">
                <CircleCheck class="mt-0.5" />
                <AlertDescription>已检测到可用加速设备：{{ devices.selected_device.name }}。GPU 自动模式将优先使用此设备。</AlertDescription>
              </Alert>

              <p class="text-xs leading-relaxed text-muted-foreground">
                自动选择顺序与推理器一致：CUDA → Intel XPU → Apple MPS → CPU。此处会执行一次极小张量自检；它不等于完整模型测试，最终推理设备与模型运行结果仍以分离日志为准。
              </p>
            </template>
          </CardContent>
        </Card>

        <Card v-for="family in modelFamilies" :key="family.key" class="bg-card/75">
          <CardHeader>
            <CardTitle class="flex items-center gap-2"><component :is="family.icon" class="size-5 text-primary" />{{ family.title }}</CardTitle>
          </CardHeader>
          <CardContent class="grid gap-3 sm:grid-cols-2">
            <template v-if="loadingModels">
              <Skeleton v-for="item in 2" :key="`${family.key}-skeleton-${item}`" class="h-36 rounded-xl" />
            </template>
            <TransitionGroup v-else-if="family.models.length" name="fade-slide">
              <OptionCard
                v-for="model in family.models"
                :key="model.id"
                :icon="getModelIcon(model)"
                :title="model.display_name"
                :description="model.description || model.layout_label"
                :license="model.license"
                :noncommercial="model.noncommercial"
                :recommended="model.recommended"
                :feature-tag="model.feature_tag"
                :selected="config.model === model.id"
                @select="config.model = model.id"
              />
            </TransitionGroup>
            <p v-else class="col-span-full rounded-xl border border-dashed py-5 text-center text-sm text-muted-foreground">
              {{ family.empty }}
            </p>
          </CardContent>
        </Card>
      </section>

      <section class="space-y-6">
        <Card class="bg-card/75">
          <CardHeader>
            <CardTitle class="flex items-center gap-2"><AudioWaveform class="size-5 text-primary" />声道模式</CardTitle>
          </CardHeader>
          <CardContent class="grid gap-3 sm:grid-cols-2">
            <OptionCard
              v-for="option in channelOptions"
              :key="option.value"
              v-bind="option"
              :selected="config.channel === option.value"
              @select="config.channel = option.value"
            />
          </CardContent>
        </Card>

        <Card class="bg-card/75">
          <CardHeader>
            <CardTitle class="flex flex-col gap-1">
              <span class="flex items-center gap-2"><FolderOpen class="size-5 text-primary" />目录设置</span>
              <span class="text-xs font-normal text-muted-foreground">可直接输入路径或点击浏览</span>
            </CardTitle>
          </CardHeader>
          <CardContent class="space-y-4">
            <DirectoryField
              id="inputDir"
              v-model="config.inputDir"
              label="输入目录（音频文件所在目录）"
              :browsing="browsing.input"
              @browse="handleBrowse('input')"
              @update:model-value="onInputDirectoryChange"
            />
            <DirectoryField
              id="outputDir"
              v-model="config.outputDir"
              label="输出目录（混音文件保存位置）"
              :browsing="browsing.output"
              @browse="handleBrowse('output')"
              @update:model-value="refreshStatus"
            />
          </CardContent>
        </Card>

        <Card class="bg-card/75">
          <CardHeader class="pb-3">
            <div class="flex items-center justify-between gap-3">
              <div>
                <CardTitle class="flex items-center gap-2"><AudioWaveform class="size-5 text-primary" />输入音轨预检</CardTitle>
                <p class="mt-1 text-xs text-muted-foreground">只读取声道数/采样率/时长元数据，不解码完整音频</p>
              </div>
              <Button variant="outline" size="sm" :disabled="scanningInput || !config.inputDir.trim()" @click="handleScanInput">
                <RefreshCw class="size-4" :class="{ 'animate-spin': scanningInput }" />
                {{ scanningInput ? "扫描中" : "扫描输入音轨" }}
              </Button>
            </div>
          </CardHeader>
          <CardContent v-if="audioScan" class="space-y-2">
            <p class="text-sm">共 {{ audioScan.total_files }} 个文件；单/双声道 {{ audioScan.mono_or_stereo_files }} 个；多声道 {{ audioScan.multichannel_files.length }} 个；未知 {{ audioScan.unknown_files.length }} 个。</p>
            <Alert v-if="audioScan.multichannel_files.length || audioScan.unknown_files.length" class="border-amber-500/40 bg-amber-950/20">
              <CircleAlert class="mt-0.5" />
              <AlertDescription>多声道输入会逐声道送入模型，不会自动下混；开始任务时还会再次要求确认。</AlertDescription>
            </Alert>
            <div v-for="track in [...audioScan.multichannel_files, ...audioScan.unknown_files].slice(0, 8)" :key="track.name" class="flex flex-wrap justify-between gap-2 rounded-lg border border-border/70 px-3 py-2 text-xs">
              <span class="break-all">{{ track.name }}</span>
              <span class="text-muted-foreground">{{ track.channels ? (track.channel_layout || `${track.channels} 声道`) : "声道数未知" }}</span>
            </div>
          </CardContent>
          <CardContent v-else class="pt-0 text-xs text-muted-foreground">
            选择输入目录后可以先扫描；点击开始处理时也会自动检查。
          </CardContent>
        </Card>

        <Button size="lg" class="h-14 w-full text-lg font-bold" :disabled="!isReady || processing" @click="handleStart">
          <Rocket class="size-5" />开始处理
        </Button>

        <Alert
          :class="{
            'border-emerald-500/40 bg-emerald-950/40 text-emerald-100': statusVariant === 'success',
            'border-destructive/50 bg-destructive/15 text-destructive-foreground': statusVariant === 'error',
            'bg-card/60 text-muted-foreground': statusVariant === 'muted',
          }"
        >
          <component :is="statusIcon" class="mt-0.5" />
          <AlertDescription class="whitespace-pre-wrap text-center">{{ statusMessage }}</AlertDescription>
        </Alert>
      </section>
    </main>

    <AppFooter />
    <LoadingOverlay
      :visible="processing"
      :text="processingText"
      :progress="processingProgress"
      :detail="processingDetail"
    />
  </div>
</template>
