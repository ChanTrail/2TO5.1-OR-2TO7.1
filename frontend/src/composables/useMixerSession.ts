/**
 * 混音会话状态与 API 行为 / Mixer-session state and API actions
 */
import { computed, onBeforeUnmount, ref, watch } from "vue"

import {
  applyConfigToAll as apiApplyConfigToAll,
  applyConfigToRemaining as apiApplyConfigToRemaining,
  exportCurrentAudio,
  fetchChannelConfig,
  fetchConfigSlots,
  fetchMixerStatus,
  generatePreview as apiGeneratePreview,
  resetToServerDefault,
  saveConfigSlots,
  selectAudioFile,
  switchChannelMode as apiSwitchChannelMode,
} from "@/api/mixer"
import { cloneConfig, getCleanChannelConfig } from "@/lib/channel-config"
import { useToast } from "@/composables/useToast"
import type { AudioFileInfo, ChannelConfigMap, ConfigSlot } from "@/types/mixer"
import type { LevelEnvelope } from "@/api/mixer"

const audioPlayer = ref<HTMLAudioElement | null>(null)
const channelConfig = ref<ChannelConfigMap>({})
const defaultChannelConfig = ref<ChannelConfigMap>({})
const serverDefaultConfig = ref<ChannelConfigMap>({})
const channelCount = ref(5)
const sourceLayout = ref("music")
const sourceNames = ref<string[]>([])
const sourceLayoutLabel = ref("")
const audioFiles = ref<AudioFileInfo[]>([])
const currentAudioIndex = ref(0)
const isReady = ref(false)
const runtimeDevice = ref("尚未记录")
const runtimeDeviceType = ref("unknown")
const isPlaying = ref(false)
const canPlayPreview = ref(false)
const currentTime = ref(0)
const duration = ref(0)
const masterVolume = ref(80)
const channelMuted = ref<Record<string, boolean>>({})
const channelSolo = ref<Record<string, boolean>>({})
const currentConfigSlot = ref<number | null>(null)
const slots = ref<ConfigSlot[]>([])
const isGeneratingPreview = ref(false)
let previewDebounceTimer: number | undefined

// 电平表桥状态：包络由服务端随预览返回，display/peak 由前端 rAF 循环按表桥
// 动力学（瞬时上升、指数衰减、峰值保持）驱动。
// Meter state: the envelope arrives from the server with each preview, while
// display/peak values are driven by a frontend rAF loop following meter
// ballistics (instant attack, exponential release, peak hold).
const levelEnvelope = ref<LevelEnvelope | null>(null)
const channelLevels = ref<Record<string, number>>({})
const channelPeakHolds = ref<Record<string, number>>({})
let meterAnimationFrame: number | undefined

/** 表桥线性释放速率（每秒），全幅回落到零约 0.7 秒 / Linear release rate per second; full scale falls to zero in about 0.7 s */
const METER_RELEASE_PER_SECOND = 1.5
/** 峰值保持时长（毫秒）/ Peak-hold duration in milliseconds */
const METER_PEAK_HOLD_MS = 800

const { pushToast } = useToast()

const currentAudioName = computed(() => audioFiles.value[currentAudioIndex.value]?.name || "--")
const hasMultipleFiles = computed(() => audioFiles.value.length > 1)

/**
 * 获取配置槽 localStorage 前缀。
 * Get the localStorage prefix for configuration slots.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - string：配置槽前缀 / slot prefix.
 */
function getSlotPrefix(): string {
  const channelPrefix = channelCount.value === 5 ? "51" : "71"
  return `${sourceLayout.value}_${channelPrefix}`
}

/**
 * 获取历史版本使用的槽位前缀，用于一次性迁移。
 * Get slot prefixes used by historical versions for one-time migration.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - string[]：旧版前缀列表 / legacy prefix list.
 */
function getLegacySlotPrefixes(): string[] {
  const channelPrefix = channelCount.value === 5 ? "51" : "71"
  // 旧版音乐槽位使用不带布局名的裸声道前缀；影视剧前缀一直包含布局名。
  // Legacy music slots used the bare channel prefix; cinematic prefixes always
  // included the layout name.
  return sourceLayout.value === "music" ? [channelPrefix] : []
}

/**
 * 收集 localStorage 中的旧版槽位数据用于迁移。
 * Collect legacy slot data from localStorage for migration.
 *
 * Params：
 * - prefix: string，布局前缀。
 *   string, layout prefix.
 *
 * Returns:
 * - ConfigSlot[]：迁移出的槽位列表 / migrated slot list.
 */
function collectLegacySlots(prefixes: string[]): ConfigSlot[] {
  const legacy: ConfigSlot[] = []

  for (const prefix of prefixes) {
    // 过渡版本可能产生的列表键；读入后统一迁移到服务端。
    // List key possibly produced by an interim version; migrated to the server uniformly.
    const stored = localStorage.getItem(`mixerSlots_${prefix}`)
    if (stored) {
      try {
        const parsed = JSON.parse(stored) as ConfigSlot[]
        if (Array.isArray(parsed)) {
          for (const slot of parsed) {
            if (typeof slot?.id === "number" && typeof slot?.name === "string") {
              legacy.push({ id: slot.id, name: slot.name, config: slot.config ?? null })
            }
          }
        }
      } catch {
        // 损坏数据直接忽略。/ Corrupted data is ignored.
      }
    }

    // 最初固定三槽版本的逐槽键。/ Per-slot keys from the original fixed three-slot version.
    for (let index = 1; index <= 99; index += 1) {
      const saved = localStorage.getItem(`mixerConfigSlot_${prefix}_${index}`)
      const savedName = localStorage.getItem(`mixerSlotName_${prefix}_${index}`)
      if (!saved && !savedName) break

      if (saved) {
        try {
          legacy.push({ id: index, name: savedName || `配置 ${index}`, config: JSON.parse(saved) as ChannelConfigMap })
        } catch {
          // 损坏的旧数据直接跳过。/ Corrupted legacy data is skipped.
        }
      }
    }
  }

  return dedupeSlots(legacy)
}

/**
 * 按 ID 去重槽位列表，先出现的条目优先。
 * Deduplicate slots by id, keeping the first occurrence.
 *
 * Params：
 * - list: ConfigSlot[]，待去重列表。
 *   ConfigSlot[], list to deduplicate.
 *
 * Returns:
 * - ConfigSlot[]：去重后的列表 / deduplicated list.
 */
function dedupeSlots(list: ConfigSlot[]): ConfigSlot[] {
  const seen = new Set<number>()
  return list.filter((slot) => {
    if (seen.has(slot.id)) return false
    seen.add(slot.id)
    return true
  })
}

/**
 * 清理已迁移的 localStorage 旧版键。
 * Remove migrated legacy localStorage keys.
 *
 * Params：
 * - prefixes: string[]，布局前缀列表。
 *   string[], layout prefix list.
 */
function clearLegacyKeys(prefixes: string[]): void {
  for (const prefix of prefixes) {
    localStorage.removeItem(`mixerSlots_${prefix}`)
    for (let index = 1; index <= 99; index += 1) {
      const configKey = `mixerConfigSlot_${prefix}_${index}`
      const nameKey = `mixerSlotName_${prefix}_${index}`
      if (localStorage.getItem(configKey) === null && localStorage.getItem(nameKey) === null) break
      localStorage.removeItem(configKey)
      localStorage.removeItem(nameKey)
    }
  }
}

/**
 * 持久化当前槽位列表到服务端 config/ 目录。
 * Persist the current slot list into the server-side config/ directory.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - Promise<boolean>：是否写入成功 / whether the write succeeded.
 */
async function persistSlots(): Promise<boolean> {
  try {
    await saveConfigSlots(getSlotPrefix(), slots.value)
    return true
  } catch (error) {
    pushToast(`配置槽保存失败：${error instanceof Error ? error.message : "无法写入服务端 config 目录"}`, "error")
    return false
  }
}

/**
 * 初始化当前布局与声道模式下的配置槽状态。
 * Initialize slot state for the active layout and channel mode.
 *
 * Params：
 *   无 / None
 */
async function initializeSlots(): Promise<void> {
  const prefix = getSlotPrefix()
  const legacyPrefixes = getLegacySlotPrefixes()
  const migrationPrefixes = [prefix, ...legacyPrefixes]
  const legacyLocal = collectLegacySlots(migrationPrefixes)
  let serverSlots: ConfigSlot[] | null = null

  try {
    serverSlots = (await fetchConfigSlots(prefix)).slots ?? []
  } catch {
    // 服务端不可达时退回本地缓存展示，避免阻塞混音界面。
    // Fall back to the local cache when the server is unreachable so the mixer is not blocked.
    serverSlots = null
  }

  if (serverSlots === null) {
    slots.value = legacyLocal
    return
  }

  // 服务端为空时，依次从旧版服务端文件与 localStorage 收集可迁移数据。
  // When the server has no slots, collect migratable data from legacy server
  // files first and then from localStorage.
  if (!serverSlots.length) {
    let legacyServer: ConfigSlot[] = []
    for (const legacyPrefix of legacyPrefixes) {
      try {
        legacyServer = (await fetchConfigSlots(legacyPrefix)).slots ?? []
      } catch {
        legacyServer = []
      }
      if (legacyServer.length) break
    }

    const migration = dedupeSlots([...legacyServer, ...legacyLocal])
    if (migration.length) {
      slots.value = migration
      if (await persistSlots()) {
        clearLegacyKeys(migrationPrefixes)
        // 迁移成功后清空旧版服务端文件，避免下次重复迁移。
        // Clear legacy server files after a successful migration so they are not migrated again.
        for (const legacyPrefix of legacyPrefixes) {
          saveConfigSlots(legacyPrefix, []).catch(() => undefined)
        }
      }
      return
    }
  }

  slots.value = serverSlots
  clearLegacyKeys(migrationPrefixes)
}

/**
 * 根据槽位 ID 获取槽位。
 * Get a slot by id.
 *
 * Params：
 * - slotId: number，槽位 ID。
 *   number, slot id.
 *
 * Returns:
 * - ConfigSlot | undefined：槽位对象 / slot object.
 */
function getSlot(slotId: number): ConfigSlot | undefined {
  return slots.value.find((slot) => slot.id === slotId)
}

/**
 * 获取槽位展示名称。
 * Get a slot's display name.
 *
 * Params：
 * - slotId: number，槽位 ID。
 *   number, slot id.
 *
 * Returns:
 * - string：槽位名称 / slot name.
 */
function getSlotName(slotId: number): string {
  return getSlot(slotId)?.name || `配置 ${slotId}`
}

/**
 * 添加新配置槽并保存当前配置。
 * Add a new slot storing the current configuration.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - number：新槽位 ID / new slot id.
 */
function addSlot(): number {
  const nextId = slots.value.reduce((max, slot) => Math.max(max, slot.id), 0) + 1
  const cleanConfig = getCleanChannelConfig(channelConfig.value)

  slots.value.push({
    id: nextId,
    name: `配置 ${nextId}`,
    config: cleanConfig,
  })
  void persistSlots()
  currentConfigSlot.value = nextId
  defaultChannelConfig.value = cloneConfig(cleanConfig)
  pushToast(`已添加并保存「配置 ${nextId}」(${channelCount.value}.1)`, "success")
  return nextId
}

/**
 * 删除配置槽。
 * Delete a configuration slot.
 *
 * Params：
 * - slotId: number，槽位 ID。
 *   number, slot id.
 */
function deleteSlot(slotId: number): void {
  const slotName = getSlotName(slotId)
  slots.value = slots.value.filter((slot) => slot.id !== slotId)
  if (currentConfigSlot.value === slotId) currentConfigSlot.value = null
  void persistSlots()
  pushToast(`已删除「${slotName}」`, "success")
}

/**
 * 更新槽位名称。
 * Update a slot name.
 *
 * Params：
 * - slotId: number，槽位 ID。
 *   number, slot id.
 * - name: string，新名称。
 *   string, new name.
 */
function updateSlotName(slotId: number, name: string): void {
  const slot = getSlot(slotId)
  if (!slot) return
  slot.name = name.trim() || `配置 ${slotId}`
  void persistSlots()
}

/**
 * 保存当前配置到槽位。
 * Save the current configuration to a slot.
 *
 * Params：
 * - slotId: number，槽位 ID。
 *   number, slot id.
 */
function saveToSlot(slotId: number): void {
  const slot = getSlot(slotId)
  if (!slot) {
    pushToast("槽位不存在", "error")
    return
  }

  const cleanConfig = getCleanChannelConfig(channelConfig.value)
  slot.config = cleanConfig
  void persistSlots()
  currentConfigSlot.value = slotId
  defaultChannelConfig.value = cloneConfig(cleanConfig)
  pushToast(`配置已保存到「${slot.name}」(${channelCount.value}.1)`, "success")
}

/**
 * 从槽位加载配置。
 * Load configuration from a slot.
 *
 * Params：
 * - slotId: number，槽位 ID。
 *   number, slot id.
 *
 * Returns:
 * - Promise<boolean>：是否加载成功 / whether loading succeeded.
 */
async function loadFromSlot(slotId: number): Promise<boolean> {
  const slot = getSlot(slotId)
  if (!slot?.config) {
    pushToast("该槽位没有保存的配置", "error")
    return false
  }

  try {
    const parsed = cloneConfig(slot.config)
    channelConfig.value = parsed
    defaultChannelConfig.value = cloneConfig(parsed)
    currentConfigSlot.value = slotId
    channelMuted.value = {}
    channelSolo.value = {}
    await generatePreview(false)
    pushToast(`已加载「${slot.name}」的配置`, "success")
    return true
  } catch {
    pushToast("加载配置失败：配置数据损坏", "error")
    return false
  }
}

/**
 * 绑定音频播放器元素。
 * Attach the audio player element.
 *
 * Params：
 * - element: HTMLAudioElement | null，播放器元素。
 *   HTMLAudioElement | null, player element.
 */
function attachAudioPlayer(element: HTMLAudioElement | null): void {
  audioPlayer.value = element
  if (!element) return

  element.loop = true
  element.volume = masterVolume.value / 100
  element.addEventListener("timeupdate", () => {
    currentTime.value = element.currentTime
    duration.value = element.duration || 0
  })
  element.addEventListener("loadedmetadata", () => {
    duration.value = element.duration || 0
  })
  element.addEventListener("play", () => {
    isPlaying.value = true
  })
  element.addEventListener("pause", () => {
    isPlaying.value = false
  })
}

/**
 * 更新主音量并持久化。
 * Update and persist the master volume.
 *
 * Params：
 * - volume: number，0-100 音量。
 *   number, volume from 0 to 100.
 */
function updateMasterVolume(volume: number): void {
  masterVolume.value = Math.max(0, Math.min(100, Math.round(volume)))
  if (audioPlayer.value) audioPlayer.value.volume = masterVolume.value / 100
  localStorage.setItem("mixerMasterVolume", String(masterVolume.value))
}

/**
 * 生成预览并刷新播放器 URL。
 * Generate a preview and refresh the player URL.
 *
 * Params：
 * - silent: boolean，是否静默更新。
 *   boolean, whether to update silently.
 *
 * Returns:
 * - Promise<boolean>：是否成功 / whether generation succeeded.
 */
async function generatePreview(silent = true): Promise<boolean> {
  if (isGeneratingPreview.value) return false
  isGeneratingPreview.value = true

  const wasPlaying = isPlaying.value
  const previousTime = audioPlayer.value?.currentTime || 0

  try {
    const data = await apiGeneratePreview(channelConfig.value)
    levelEnvelope.value = data.level_envelope ?? null
    if (!audioPlayer.value) return true

    audioPlayer.value.src = `${data.preview_url}?t=${Date.now()}`
    audioPlayer.value.volume = masterVolume.value / 100
    audioPlayer.value.load()
    canPlayPreview.value = true

    if (silent) {
      const restore = () => {
        if (!audioPlayer.value) return
        audioPlayer.value.currentTime = Math.min(previousTime, audioPlayer.value.duration || 0)
        if (wasPlaying) void audioPlayer.value.play()
        audioPlayer.value.removeEventListener("loadedmetadata", restore)
      }
      audioPlayer.value.addEventListener("loadedmetadata", restore)
    }

    if (!silent) pushToast("预览音频已生成", "success")
    return true
  } catch (error) {
    if (!silent) pushToast(`生成预览失败：${error instanceof Error ? error.message : "未知错误"}`, "error")
    return false
  } finally {
    isGeneratingPreview.value = false
  }
}

/**
 * 延迟触发静默预览更新。
 * Schedule a debounced silent preview update.
 *
 * Params：
 *   无 / None
 */
function schedulePreviewUpdate(): void {
  if (previewDebounceTimer !== undefined) window.clearTimeout(previewDebounceTimer)
  previewDebounceTimer = window.setTimeout(() => {
    void generatePreview(true)
  }, 500)
}

/**
 * 更新某个声道路由的相对音量。
 * Update the relative volume for one channel route.
 *
 * Params：
 * - channelKey: string，声道键。
 *   string, channel key.
 * - sourceIndex: number，源序号。
 *   number, source index.
 * - volume: number，相对音量。
 *   number, relative volume.
 */
function updateSourceVolume(channelKey: string, sourceIndex: number, volume: number): void {
  const source = channelConfig.value[channelKey]?.sources[sourceIndex]
  if (!source) return
  source.volume = Math.max(0, Math.min(2, volume))
  schedulePreviewUpdate()
}

/**
 * 重置单个声道为当前基准配置。
 * Reset one channel to the current baseline configuration.
 *
 * Params：
 * - channelKey: string，声道键。
 *   string, channel key.
 */
function resetChannel(channelKey: string): void {
  const baseline = defaultChannelConfig.value[channelKey]
  if (!baseline) return
  channelConfig.value[channelKey] = cloneConfig(baseline)
  if (channelMuted.value[channelKey]) {
    for (const source of channelConfig.value[channelKey].sources) {
      source._originalVolume = source.volume
      source.volume = 0
    }
  }
  schedulePreviewUpdate()
}

/**
 * 切换声道静音。
 * Toggle channel mute.
 *
 * Params：
 * - channelKey: string，声道键。
 *   string, channel key.
 */
function toggleChannelMute(channelKey: string): void {
  const channel = channelConfig.value[channelKey]
  if (!channel) return
  channelMuted.value[channelKey] = !channelMuted.value[channelKey]

  for (const source of channel.sources) {
    if (channelMuted.value[channelKey]) {
      source._originalVolume = source.volume
      source.volume = 0
    } else if (source._originalVolume !== undefined) {
      source.volume = source._originalVolume
      delete source._originalVolume
    }
  }

  schedulePreviewUpdate()
}

/**
 * 恢复被独奏静音的声道音量。
 * Restore volumes for channels muted by solo.
 *
 * Params：
 *   无 / None
 */
function restoreSoloMutedVolumes(): void {
  for (const channel of Object.values(channelConfig.value)) {
    if (!channel._soloMuted) continue
    for (const source of channel.sources) {
      if (source._soloOriginalVolume !== undefined) {
        source.volume = source._soloOriginalVolume
        delete source._soloOriginalVolume
      }
    }
    delete channel._soloMuted
  }
}

/**
 * 切换声道独奏。
 * Toggle channel solo.
 *
 * Params：
 * - channelKey: string，声道键。
 *   string, channel key.
 */
function toggleChannelSolo(channelKey: string): void {
  const wasActive = Boolean(channelSolo.value[channelKey])
  restoreSoloMutedVolumes()
  channelSolo.value = {}

  if (!wasActive) {
    channelSolo.value[channelKey] = true
    for (const [key, channel] of Object.entries(channelConfig.value)) {
      if (key === channelKey) continue
      channel._soloMuted = true
      for (const source of channel.sources) {
        source._soloOriginalVolume = source.volume
        source.volume = 0
      }
    }
  }

  schedulePreviewUpdate()
}

/**
 * 播放预览音频。
 * Play preview audio.
 *
 * Params：
 *   无 / None
 */
function playAudio(): void {
  if (audioPlayer.value) void audioPlayer.value.play()
}

/**
 * 暂停预览音频。
 * Pause preview audio.
 *
 * Params：
 *   无 / None
 */
function pauseAudio(): void {
  audioPlayer.value?.pause()
}

/**
 * 停止预览音频。
 * Stop preview audio.
 *
 * Params：
 *   无 / None
 */
function stopAudio(): void {
  if (!audioPlayer.value) return
  audioPlayer.value.pause()
  audioPlayer.value.currentTime = 0
}

/**
 * 按比例跳转播放位置。
 * Seek playback to a normalized position.
 *
 * Params：
 * - position: number，0-1 的播放位置。
 *   number, playback position from 0 to 1.
 */
function seekAudio(position: number): void {
  if (!audioPlayer.value?.duration) return
  audioPlayer.value.currentTime = audioPlayer.value.duration * position
}

/**
 * 加载会话状态并初始化配置。
 * Load session status and initialize configuration.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - Promise<boolean>：是否成功 / whether loading succeeded.
 */
async function loadStatus(): Promise<boolean> {
  const data = await fetchMixerStatus()
  isReady.value = data.is_ready
  runtimeDevice.value = data.runtime_device || "本次没有记录到推理设备"
  runtimeDeviceType.value = data.runtime_device_type || "unknown"
  channelCount.value = data.channel_count
  sourceLayout.value = data.source_layout || sourceLayout.value
  sourceLayoutLabel.value = data.source_layout_label || ""
  sourceNames.value = data.source_names || []
  audioFiles.value = data.audio_files || []
  currentAudioIndex.value = data.current_audio_index || 0

  if (!data.is_ready) {
    pushToast("会话未就绪，请检查音频文件", "error")
    return false
  }

  await loadConfig()
  return true
}

/**
 * 刷新音频文件列表。
 * Refresh the audio-file list.
 *
 * Params：
 *   无 / None
 */
async function refreshAudioFiles(): Promise<void> {
  const data = await fetchMixerStatus()
  audioFiles.value = data.audio_files || []
  currentAudioIndex.value = data.current_audio_index || 0
}

/**
 * 加载当前声道配置。
 * Load the current channel configuration.
 *
 * Params：
 * - preserveBaseline: boolean，是否保留已有基准配置。
 *   boolean, whether to preserve an existing baseline.
 */
async function loadConfig(preserveBaseline = false): Promise<void> {
  const data = await fetchChannelConfig()
  channelConfig.value = data.channel_config || {}
  serverDefaultConfig.value = cloneConfig(data.default_config || {})
  sourceLayout.value = data.source_layout || sourceLayout.value
  sourceNames.value = data.source_names || []
  channelCount.value = data.channel_count

  if (!preserveBaseline || Object.keys(defaultChannelConfig.value).length === 0) {
    defaultChannelConfig.value = cloneConfig(channelConfig.value)
  }

  channelMuted.value = {}
  channelSolo.value = {}
  currentConfigSlot.value = null
  await initializeSlots()
  await generatePreview(true)
}

/**
 * 选择另一个音频文件。
 * Select another audio file.
 *
 * Params：
 * - index: number，文件索引。
 *   number, file index.
 *
 * Returns:
 * - Promise<boolean>：是否成功 / whether selection succeeded.
 */
async function selectAudio(index: number): Promise<boolean> {
  if (index === currentAudioIndex.value) return true
  stopAudio()

  try {
    const data = await selectAudioFile(index)
    currentAudioIndex.value = index
    channelConfig.value = data.channel_config || {}
    defaultChannelConfig.value = cloneConfig(channelConfig.value)
    channelMuted.value = {}
    channelSolo.value = {}
    currentConfigSlot.value = null
    await generatePreview(true)
    pushToast(`已切换到：${data.name || "音频"}`, "success")
    return true
  } catch (error) {
    pushToast(`切换失败：${error instanceof Error ? error.message : "未知错误"}`, "error")
    return false
  }
}

/**
 * 切换声道模式。
 * Switch channel mode.
 *
 * Params：
 * - nextChannelCount: number，新声道数。
 *   number, new channel count.
 *
 * Returns:
 * - Promise<boolean>：是否成功 / whether switching succeeded.
 */
async function switchMode(nextChannelCount: number): Promise<boolean> {
  if (nextChannelCount === channelCount.value) return true
  stopAudio()

  try {
    const data = await apiSwitchChannelMode(nextChannelCount)
    channelCount.value = data.channel_count || nextChannelCount
    channelConfig.value = data.channel_config || {}
    serverDefaultConfig.value = cloneConfig(data.default_config || {})
    defaultChannelConfig.value = cloneConfig(channelConfig.value)
    channelMuted.value = {}
    channelSolo.value = {}
    currentConfigSlot.value = null
    await initializeSlots()
    await generatePreview(true)
    pushToast(`已切换到 ${channelCount.value}.1 声道模式`, "success")
    return true
  } catch (error) {
    pushToast(`切换失败：${error instanceof Error ? error.message : "未知错误"}`, "error")
    return false
  }
}

/**
 * 重置为当前基准配置。
 * Reset to the current baseline configuration.
 *
 * Params：
 *   无 / None
 */
function resetToBaseline(): void {
  channelConfig.value = cloneConfig(defaultChannelConfig.value)
  channelMuted.value = {}
  channelSolo.value = {}
  schedulePreviewUpdate()
}

/**
 * 重置为服务端默认配置。
 * Reset to the server-side default configuration.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - Promise<boolean>：是否成功 / whether reset succeeded.
 */
async function resetToDefault(): Promise<boolean> {
  stopAudio()
  try {
    const data = await resetToServerDefault()
    channelConfig.value = data.channel_config || {}
    defaultChannelConfig.value = cloneConfig(channelConfig.value)
    channelMuted.value = {}
    channelSolo.value = {}
    currentConfigSlot.value = null
    await generatePreview(true)
    pushToast("已重置为默认配置", "success")
    return true
  } catch (error) {
    pushToast(`重置失败：${error instanceof Error ? error.message : "未知错误"}`, "error")
    return false
  }
}

/**
 * 应用当前配置到所有文件。
 * Apply the current configuration to all files.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - Promise<boolean>：是否成功 / whether applying succeeded.
 */
async function applyToAll(): Promise<boolean> {
  try {
    const data = await apiApplyConfigToAll(channelConfig.value)
    pushToast(`配置已应用到 ${data.applied_to ?? 0} 个文件`, "success")
    return true
  } catch (error) {
    pushToast(`应用失败：${error instanceof Error ? error.message : "未知错误"}`, "error")
    return false
  }
}

/**
 * 应用当前配置到未导出文件。
 * Apply the current configuration to unexported files.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - Promise<boolean>：是否成功 / whether applying succeeded.
 */
async function applyToRemaining(): Promise<boolean> {
  try {
    const data = await apiApplyConfigToRemaining(channelConfig.value)
    pushToast(`配置已应用到 ${data.applied_to ?? 0} 个未导出文件`, "success")
    return true
  } catch (error) {
    pushToast(`应用失败：${error instanceof Error ? error.message : "未知错误"}`, "error")
    return false
  }
}

/**
 * 导出当前音频并刷新文件状态。
 * Export the current audio and refresh file status.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - Promise<{ success: boolean; allExported: boolean; outputFile: string }>：导出结果 / export result.
 */
async function exportCurrent(): Promise<{ success: boolean; allExported: boolean; outputFile: string }> {
  try {
    const cleanConfig = getCleanChannelConfig(channelConfig.value)
    const data = await exportCurrentAudio(cleanConfig)
    await refreshAudioFiles()
    pushToast(`导出成功：${data.output_file || "输出文件"}`, "success")
    return {
      success: true,
      allExported: Boolean(data.all_exported),
      outputFile: data.output_file || "",
    }
  } catch (error) {
    pushToast(`导出失败：${error instanceof Error ? error.message : "未知错误"}`, "error")
    return { success: false, allExported: false, outputFile: "" }
  }
}

/**
 * 按表桥动力学逐帧更新电平显示值。
 * Update meter display values frame by frame following meter ballistics.
 *
 * 读取播放头位置对应的包络窗峰值作为瞬时输入：上升瞬时响应，回落按固定
 * 线性速率衰减；峰值保持在指定时长后同样线性衰减。暂停或停止时输入为
 * 零，表桥自然归零。
 * The instantaneous input is the envelope-window peak at the playhead
 * position: attack is instant while release decays at a fixed linear rate;
 * peak holds for its configured duration before decaying the same way.
 * When paused or stopped the input is zero and the meters fall naturally.
 *
 * Params：
 * - previousFrameTime: number，上一帧的时间戳（毫秒）。
 *   number, timestamp of the previous frame in milliseconds.
 * - peakHoldTimers: Record<string, number>，各声道峰值保持剩余时间（毫秒）。
 *   Record<string, number>, remaining peak-hold time per channel in milliseconds.
 */
function updateMeters(previousFrameTime: number, peakHoldTimers: Record<string, number>): void {
  const now = performance.now()
  const frameSeconds = Math.min(0.1, (now - previousFrameTime) / 1000)
  const envelope = levelEnvelope.value
  const playing = isPlaying.value && envelope !== null
  const windowSeconds = envelope?.window_seconds || 0.04
  const windowIndex = playing ? Math.floor((audioPlayer.value?.currentTime || 0) / windowSeconds) : 0

  for (const key of envelope?.order || []) {
    const series = envelope?.peaks[key] || []
    const input = playing ? series[Math.min(windowIndex, series.length - 1)] || 0 : 0
    const displayed = channelLevels.value[key] || 0
    // 瞬时上升、线性回落；就地更新保证只有数值变化的声道触发组件重渲染。
    // Instant attack, linear release; in-place writes ensure only channels
    // whose value changed trigger component re-renders.
    channelLevels.value[key] = input >= displayed ? input : Math.max(input, displayed - METER_RELEASE_PER_SECOND * frameSeconds)

    const held = channelPeakHolds.value[key] || 0
    const remaining = peakHoldTimers[key] || 0
    if (input >= held) {
      channelPeakHolds.value[key] = input
      peakHoldTimers[key] = METER_PEAK_HOLD_MS
    } else if (remaining > 0) {
      channelPeakHolds.value[key] = held
      peakHoldTimers[key] = remaining - frameSeconds * 1000
    } else {
      channelPeakHolds.value[key] = Math.max(input, held - METER_RELEASE_PER_SECOND * frameSeconds)
    }
  }

  meterAnimationFrame = requestAnimationFrame(() => updateMeters(now, peakHoldTimers))
}

/**
 * 初始化主音量并清理定时器。
 * Initialize master volume and clean up timers.
 *
 * Params：
 *   无 / None
 */
function initializeMixerSession(): void {
  const savedVolume = localStorage.getItem("mixerMasterVolume")
  if (savedVolume !== null) updateMasterVolume(Number(savedVolume) || 80)

  // 表桥循环只需启动一次；输入由响应式状态驱动，无需随播放状态启停。
  // The meter loop only needs to start once; its input is driven by reactive
  // state, so it does not follow playback state.
  if (meterAnimationFrame === undefined) {
    meterAnimationFrame = requestAnimationFrame(() => updateMeters(performance.now(), {}))
  }

  watch([channelCount, sourceLayout], () => {
    void initializeSlots()
  })
  onBeforeUnmount(() => {
    if (previewDebounceTimer !== undefined) window.clearTimeout(previewDebounceTimer)
    // 取消表桥循环并重置句柄，保证重新挂载时能干净重启。
    // Cancel the meter loop and reset its handle so a remount restarts cleanly.
    if (meterAnimationFrame !== undefined) {
      cancelAnimationFrame(meterAnimationFrame)
      meterAnimationFrame = undefined
    }
  })
}

/**
 * 获取混音会话组合式 API。
 * Get the mixer-session composable API.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - object：状态与方法 / state and actions.
 */
export function useMixerSession() {
  initializeMixerSession()

  return {
    audioPlayer,
    channelConfig,
    defaultChannelConfig,
    serverDefaultConfig,
    channelCount,
    sourceLayout,
    sourceNames,
    sourceLayoutLabel,
    audioFiles,
    currentAudioIndex,
    currentAudioName,
    hasMultipleFiles,
    isReady,
    runtimeDevice,
    runtimeDeviceType,
    isPlaying,
    canPlayPreview,
    currentTime,
    duration,
    masterVolume,
    channelMuted,
    channelSolo,
    currentConfigSlot,
    slots,
    isGeneratingPreview,
    channelLevels,
    channelPeakHolds,
    levelEnvelope,
    attachAudioPlayer,
    updateMasterVolume,
    generatePreview,
    schedulePreviewUpdate,
    updateSourceVolume,
    resetChannel,
    toggleChannelMute,
    toggleChannelSolo,
    playAudio,
    pauseAudio,
    stopAudio,
    seekAudio,
    loadStatus,
    refreshAudioFiles,
    selectAudio,
    switchMode,
    resetToBaseline,
    resetToDefault,
    applyToAll,
    applyToRemaining,
    exportCurrent,
    getCleanChannelConfig: () => getCleanChannelConfig(channelConfig.value),
    getSlotName,
    addSlot,
    deleteSlot,
    updateSlotName,
    saveToSlot,
    loadFromSlot,
  }
}
