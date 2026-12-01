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
import { AudioWaveform, CircleAlert, CircleCheck, Clapperboard, Cpu, FolderOpen, Gauge, Gpu, Info, Music, Rocket, Waypoints } from "@lucide/vue"
import { useRouter } from "vue-router"

import { browseDirectory, fetchModels, fetchProcessingStatus, startProcessing } from "@/api/mixer"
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
import type { ModelInfo, ProcessingConfig } from "@/types/mixer"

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

const hardwareOptions = [
  { value: "1", icon: Gpu, title: "GPU", description: "3G 以上显存推荐" },
  { value: "2", icon: Cpu, title: "CPU", description: "无显卡时使用" },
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

    if (typeof data.progress === "number") {
      processingProgress.value = data.progress
      processingDetail.value = ""
    } else {
      processingProgress.value = null
      processingDetail.value = data.progress || ""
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

  try {
    await startProcessing({ ...config })
    await pollProcessing()
  } catch (error) {
    processing.value = false
    statusVariant.value = "error"
    statusMessage.value = error instanceof Error ? error.message : "处理启动失败"
  }
}

onMounted(loadModels)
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
              @update:model-value="refreshStatus"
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
