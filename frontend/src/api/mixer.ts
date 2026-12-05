/**
 * 混音器 API 封装 / Mixer API wrappers
 */
import { apiPost, apiRequest } from "@/api/client"
import type {
  ApiStatusResponse,
  AudioInputScan,
  ChannelConfigMap,
  ChannelConfigResponse,
  ConfigSlot,
  ComputeDevicesResponse,
  ExportProgressResponse,
  MixerStatusResponse,
  ModelInfo,
  ProcessingConfig,
  ProcessingStatusResponse,
} from "@/types/mixer"

/** 模型列表响应 / Model-list response */
export interface ModelsResponse {
  /** 可用模型 / Available models */
  models: ModelInfo[]
  /** 当前模型 ID / Current model ID */
  current: string
}

/** 目录选择响应 / Directory-picker response */
export interface BrowseDirectoryResponse {
  /** 选择的目录；取消时为 null / Selected path, or null when cancelled */
  path: string | null
}

/** 配置槽列表响应 / Config-slot list response */
export interface ConfigSlotsResponse {
  /** 槽位列表 / Slot list */
  slots: ConfigSlot[]
}

/** 逐声道电平包络 / Per-channel level envelope */
export interface LevelEnvelope {
  /** 包络窗长（秒） / Envelope window length in seconds */
  window_seconds: number
  /** 声道键顺序（与 WAV 写入顺序一致） / Channel-key order matching the WAV write order */
  order: string[]
  /** 各声道逐窗线性峰值（0-1） / Per-window linear peak values (0-1) keyed by channel */
  peaks: Record<string, number[]>
}

/** 预览响应 / Preview-generation response */
export interface PreviewResponse {
  /** 状态 / Status */
  status: string
  /** 预览 URL / Preview URL */
  preview_url: string
  /** 声道数 / Channel count */
  channels: number
  /** 逐声道电平包络 / Per-channel level envelope */
  level_envelope?: LevelEnvelope
}

/**
 * 获取可用分离模型。
 * Fetch available separation models.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - Promise<ModelsResponse>：模型列表 / model list.
 */
export function fetchModels(): Promise<ModelsResponse> {
  return apiRequest<ModelsResponse>("/api/models")
}

/**
 * 获取当前 Python/PyTorch 运行环境的计算设备状态。
 * Fetch compute-device status from the active Python/PyTorch runtime.
 */
export function fetchComputeDevices(): Promise<ComputeDevicesResponse> {
  return apiRequest<ComputeDevicesResponse>("/api/compute_devices")
}

/** Scan source audio metadata before starting inference. */
export function scanInputAudio(inputDir: string): Promise<AudioInputScan> {
  return apiPost<AudioInputScan>("/api/scan_input_audio", { inputDir })
}


/**
 * 请求系统目录选择器。
 * Request the system directory picker.
 *
 * Params：
 * - type: "input" | "output"，目录类型。
 *   "input" | "output", directory type.
 *
 * Returns:
 * - Promise<BrowseDirectoryResponse>：选择结果 / selection result.
 */
export function browseDirectory(type: "input" | "output"): Promise<BrowseDirectoryResponse> {
  return apiPost<BrowseDirectoryResponse>("/api/browse_dir", { type })
}

/**
 * 启动音频扫描与分离。
 * Start audio scanning and separation.
 *
 * Params：
 * - config: ProcessingConfig，设置页配置。
 *   ProcessingConfig, setup-page configuration.
 *
 * Returns:
 * - Promise<ApiStatusResponse>：启动结果 / startup result.
 */
export function startProcessing(config: ProcessingConfig): Promise<ApiStatusResponse> {
  return apiPost<ApiStatusResponse>("/api/start_processing", config)
}

/**
 * 查询分离处理进度。
 * Query separation processing progress.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - Promise<ProcessingStatusResponse>：处理状态 / processing status.
 */
export function fetchProcessingStatus(): Promise<ProcessingStatusResponse> {
  return apiRequest<ProcessingStatusResponse>("/api/processing_status")
}

/**
 * 获取混音会话状态。
 * Fetch mixer-session status.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - Promise<MixerStatusResponse>：会话状态 / session status.
 */
export function fetchMixerStatus(): Promise<MixerStatusResponse> {
  return apiRequest<MixerStatusResponse>("/api/status")
}

/**
 * 获取当前声道配置。
 * Fetch the current channel configuration.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - Promise<ChannelConfigResponse>：声道配置 / channel configuration.
 */
export function fetchChannelConfig(): Promise<ChannelConfigResponse> {
  return apiRequest<ChannelConfigResponse>("/api/config")
}

/**
 * 切换当前编辑文件。
 * Select another audio file for editing.
 *
 * Params：
 * - index: number，文件序号。
 *   number, file index.
 *
 * Returns:
 * - Promise<ApiStatusResponse & { name?: string; channel_config?: ChannelConfigMap }>：选择结果 / selection result.
 */
export function selectAudioFile(index: number): Promise<ApiStatusResponse & { name?: string; channel_config?: ChannelConfigMap }> {
  return apiPost<ApiStatusResponse & { name?: string; channel_config?: ChannelConfigMap }>(`/api/select_audio/${index}`)
}

/**
 * 切换 5.1 / 7.1 声道模式。
 * Switch between 5.1 and 7.1 channel modes.
 *
 * Params：
 * - channelCount: number，全带宽声道数。
 *   number, full-bandwidth channel count.
 *
 * Returns:
 * - Promise<ApiStatusResponse & { channel_count?: number; channel_config?: ChannelConfigMap; default_config?: ChannelConfigMap }>：切换结果 / switch result.
 */
export function switchChannelMode(channelCount: number): Promise<ApiStatusResponse & { channel_count?: number; channel_config?: ChannelConfigMap; default_config?: ChannelConfigMap }> {
  return apiPost<ApiStatusResponse & { channel_count?: number; channel_config?: ChannelConfigMap; default_config?: ChannelConfigMap }>(
    "/api/switch_channel_mode",
    { channel_count: channelCount },
  )
}

/**
 * 应用当前配置到所有文件。
 * Apply the current config to all files.
 *
 * Params：
 * - config: ChannelConfigMap，声道配置。
 *   ChannelConfigMap, channel configuration.
 *
 * Returns:
 * - Promise<ApiStatusResponse>：应用结果 / apply result.
 */
export function applyConfigToAll(config: ChannelConfigMap): Promise<ApiStatusResponse> {
  return apiPost<ApiStatusResponse>("/api/apply_config_to_all", { channel_config: config })
}

/**
 * 应用当前配置到未导出文件。
 * Apply the current config to unexported files.
 *
 * Params：
 * - config: ChannelConfigMap，声道配置。
 *   ChannelConfigMap, channel configuration.
 *
 * Returns:
 * - Promise<ApiStatusResponse>：应用结果 / apply result.
 */
export function applyConfigToRemaining(config: ChannelConfigMap): Promise<ApiStatusResponse> {
  return apiPost<ApiStatusResponse>("/api/apply_config_to_remaining", { channel_config: config })
}

/**
 * 读取本地配置槽。
 * Fetch local configuration slots.
 *
 * Params：
 * - prefix: string，布局前缀，例如 "51" 或 "cinematic_71"。
 *   string, layout prefix such as "51" or "cinematic_71".
 *
 * Returns:
 * - Promise<ConfigSlotsResponse>：槽位列表 / slot list.
 */
export function fetchConfigSlots(prefix: string): Promise<ConfigSlotsResponse> {
  return apiRequest<ConfigSlotsResponse>(`/api/config_slots?prefix=${encodeURIComponent(prefix)}`)
}

/**
 * 保存本地配置槽到服务端 config/ 目录。
 * Persist configuration slots into the server-side config/ directory.
 *
 * Params：
 * - prefix: string，布局前缀。
 *   string, layout prefix.
 * - slots: ConfigSlot[]，槽位列表。
 *   ConfigSlot[], slot list.
 *
 * Returns:
 * - Promise<ApiStatusResponse>：保存结果 / save result.
 */
export function saveConfigSlots(prefix: string, slots: ConfigSlot[]): Promise<ApiStatusResponse> {
  return apiPost<ApiStatusResponse>("/api/config_slots", { prefix, slots })
}

/**
 * 重置为服务端默认配置。
 * Reset to the server-side default configuration.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - Promise<ApiStatusResponse & { channel_config?: ChannelConfigMap }>：重置结果 / reset result.
 */
export function resetToServerDefault(): Promise<ApiStatusResponse & { channel_config?: ChannelConfigMap }> {
  return apiPost<ApiStatusResponse & { channel_config?: ChannelConfigMap }>("/api/reset_to_default")
}

/**
 * 生成多声道预览。
 * Generate a multichannel preview.
 *
 * Params：
 * - config: ChannelConfigMap，声道配置。
 *   ChannelConfigMap, channel configuration.
 *
 * Returns:
 * - Promise<PreviewResponse>：预览信息 / preview information.
 */
export function generatePreview(config: ChannelConfigMap): Promise<PreviewResponse> {
  return apiPost<PreviewResponse>("/api/preview", { channel_config: config })
}

/**
 * 导出当前文件。
 * Export the current file.
 *
 * Params：
 * - config: ChannelConfigMap，声道配置。
 *   ChannelConfigMap, channel configuration.
 *
 * Returns:
 * - Promise<ApiStatusResponse>：导出结果 / export result.
 */
export function exportCurrentAudio(config: ChannelConfigMap): Promise<ApiStatusResponse> {
  return apiPost<ApiStatusResponse>("/api/export", { channel_config: config })
}

/**
 * 启动全部文件导出。
 * Start exporting all files.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - Promise<ApiStatusResponse>：启动结果 / startup result.
 */
export function startExportAll(): Promise<ApiStatusResponse> {
  return apiPost<ApiStatusResponse>("/api/export_all")
}

/**
 * 查询批量导出进度。
 * Query batch export progress.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - Promise<ExportProgressResponse>：导出进度 / export progress.
 */
export function fetchExportProgress(): Promise<ExportProgressResponse> {
  return apiRequest<ExportProgressResponse>("/api/export_progress")
}

/**
 * 请求关闭本地 Web 服务。
 * Request shutdown of the local Web server.
 *
 * Params：
 * - deleteTemp: boolean，是否删除分离缓存。
 *   boolean, whether to delete separation cache files.
 *
 * Returns:
 * - Promise<ApiStatusResponse>：关闭结果 / shutdown result.
 */
export function shutdownServer(deleteTemp: boolean): Promise<ApiStatusResponse> {
  return apiPost<ApiStatusResponse>("/api/shutdown", { delete_temp: deleteTemp })
}

/**
 * 释放混音会话并返回设置页。
 * Release the mixing session and return to the setup page.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - Promise<ApiStatusResponse>：重置结果 / reset result.
 */
export function backToSetup(): Promise<ApiStatusResponse> {
  return apiPost<ApiStatusResponse>("/api/back_to_setup")
}
