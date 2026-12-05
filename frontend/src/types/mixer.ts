/**
 * Web 混音器前端共享类型 / Shared frontend types for the Web mixer
 */

/** 分离模型信息 / Separation model information */
export interface ModelInfo {
  /** 模型 ID / Model identifier */
  id: string
  /** 主权重文件名 / Primary weight-file name */
  model_file: string
  /** 可选权重候选 / Equivalent weight candidates */
  model_file_candidates?: string[]
  /** YAML 配置文件 / YAML configuration file */
  config_file: string
  /** 展示名称 / Display name */
  display_name: string
  /** 推理后端类型 / Inference backend type */
  model_type: string
  /** 音源布局 / Source layout identifier */
  source_layout: string
  /** 中文布局标签 / Chinese layout label */
  layout_label: string
  /** 英文布局标签 / English layout label */
  layout_label_en: string
  /** 输出 stem 列表 / Output stem list */
  stems: string[]
  /** 是否生成 instrumental / Whether an instrumental residual is generated */
  extract_instrumental: boolean
  /** 权重许可标识 / Weight license identifier */
  license?: string
  /** 是否非商业许可 / Whether the license is non-commercial */
  noncommercial?: boolean
  /** 是否推荐模型 / Whether the model is recommended */
  recommended?: boolean
  /** 特点标签文本 / Feature tag text */
  feature_tag?: string
  /** 模型介绍 / Model description */
  description?: string
}

/** 设置页提交配置 / Setup-page submission configuration */
export interface ProcessingConfig {
  /** 硬件选择 / Hardware choice */
  hardware: string
  /** 模型 ID / Model identifier */
  model: string
  /** 声道选择 / Channel choice */
  channel: string
  /** 输入目录 / Input directory */
  inputDir: string
  /** 输出目录 / Output directory */
  outputDir: string
  /** Explicit consent for 3+ channel or unknown-channel audio tracks. */
  confirm_multichannel?: boolean
}

/** 单个 PyTorch 计算后端的检测结果 / Status for one PyTorch compute backend *//** Input audio metadata returned by the preflight scan. */
export interface AudioTrackMetadata {
  name: string
  channels: number | null
  sample_rate: number | null
  duration_seconds: number | null
  channel_layout: string | null
  error?: string | null
}

export interface AudioInputScan {
  status: string
  directory: string
  total_files: number
  mono_or_stereo_files: number
  multichannel_files: AudioTrackMetadata[]
  unknown_files: AudioTrackMetadata[]
  tracks: AudioTrackMetadata[]
}


export interface ComputeBackendStatus {
  /** 后端是否有可用设备 / Whether the backend has an available device */
  available: boolean
  /** 检测到的设备数量 / Number of detected devices */
  device_count: number
  /** 首个设备名称 / Name of the first device */
  device_name: string | null
  /** 初始化或检测错误 / Initialization or detection error */
  error: string | null
}

/** 当前 Python/PyTorch 运行环境的计算设备 / Compute devices in the active Python/PyTorch runtime */
export interface ComputeDevicesResponse {
  /** PyTorch 版本 / PyTorch version */
  pytorch_version: string
  /** PyTorch 编译时 CUDA 版本 / CUDA build version */
  cuda_build_version: string | null
  /** 当前 PyTorch 是否包含 torch.xpu 接口 / Whether this PyTorch build exposes torch.xpu */
  has_xpu_api: boolean
  /** NVIDIA CUDA 状态 / NVIDIA CUDA status */
  cuda: ComputeBackendStatus
  /** Intel XPU 状态 / Intel XPU status */
  xpu: ComputeBackendStatus
  /** Apple MPS 状态 / Apple MPS status */
  mps: ComputeBackendStatus
  /** 与推理器相同优先级选出的设备 / Device selected using the inference backend priority */
  selected_device: {
    type: "cuda" | "xpu" | "mps" | "cpu" | string
    name: string
  }
  /** 首选加速设备的轻量张量自检结果；CPU 回退时为 null / Minimal tensor smoke-test result; null for CPU fallback */
  device_test: {
    passed: boolean | null
    error: string | null
  }
  /** 自动选择顺序 / Automatic device-selection order */
  selection_order: string[]
}

/** 处理状态响应 / Processing-status response */
export interface ProcessingStatusResponse {
  /** 状态标识 / Status identifier */
  status: "idle" | "processing" | "ready" | "error" | string
  /** 状态消息 / Status message */
  message: string
  /** 进度值或文本 / Numeric or textual progress */
  progress: number | string
  /** 错误详情 / Error details */
  error: string
  /** 失败文件列表 / Failed file list */
  failed_files: string[]
  /** 推理子进程实际报告的设备 / Device reported by the inference subprocess */
  runtime_device?: string
  runtime_device_type?: string
  performance_summary?: string
}

/** 声道路由源 / Channel routing source */
export interface ChannelSource {
  /** stem 名称 / Stem name */
  source: string
  /** 源声道选择 / Source channel selector */
  channel: "left" | "right" | "mono" | string
  /** 相对音量 / Relative volume */
  volume: number
  /** 可选低通频率 / Optional low-pass frequency */
  lowpass_hz?: number
  /** 可选去相关种子 / Optional decorrelation seed */
  decorrelate?: number
  /** 静音前音量 / Volume before muting */
  _originalVolume?: number
  /** 独奏前音量 / Volume before solo */
  _soloOriginalVolume?: number
}

/** 单个输出声道配置 / Single output-channel configuration */
export interface OutputChannelConfig {
  /** 声道展示名 / Display channel name */
  name: string
  /** 声道路由 / Channel routing sources */
  sources: ChannelSource[]
  /** 是否因独奏被静音 / Whether muted by solo */
  _soloMuted?: boolean
}

/** 完整声道配置 / Complete channel configuration */
export type ChannelConfigMap = Record<string, OutputChannelConfig>

/** 本地配置槽 / Local configuration slot */
export interface ConfigSlot {
  /** 槽位 ID / Slot identifier */
  id: number
  /** 槽位名称 / Slot name */
  name: string
  /** 已保存配置；空槽为 null / Saved configuration; null for empty slots */
  config: ChannelConfigMap | null
}

/** 批处理音频文件 / Batch audio-file information */
export interface AudioFileInfo {
  /** 文件序号 / File index */
  index: number
  /** 文件名 / File name */
  name: string
  /** 是否已加载 / Whether stems are loaded */
  is_loaded: boolean
  /** 是否已导出 / Whether export completed */
  export_completed: boolean
  /** 可选输出路径 / Optional output path */
  output_file?: string
}

/** 混音会话状态 / Mixer session status */
export interface MixerStatusResponse {
  /** 会话是否就绪 / Whether the session is ready */
  is_ready: boolean
  /** 声道数 / Channel count */
  channel_count: number
  /** 文件列表 / Audio-file list */
  audio_files: AudioFileInfo[]
  /** 当前文件索引 / Current file index */
  current_audio_index: number
  /** 当前文件名 / Current file name */
  current_audio_name: string | null
  /** 输入目录 / Input directory */
  input_dir: string
  /** 输出路径 / Output file */
  output_file: string
  /** 可用 stem / Available stems */
  available_sources: string[]
  /** 音源布局 / Source layout */
  source_layout: string
  /** 中文布局标签 / Chinese layout label */
  source_layout_label: string
  /** 英文布局标签 / English layout label */
  source_layout_label_en: string
  /** stem 列表 / Stem list */
  source_names: string[]
  /** 模型类型 / Model type */
  model_type: string
  /** 推理子进程实际报告的设备 / Device reported by the inference subprocess */
  runtime_device?: string
  runtime_device_type?: string
  performance_summary?: string
  audio_input_scan?: AudioInputScan | null
  /** 是否全部导出 / Whether all files exported */
  all_exported: boolean
}

/** 当前声道配置响应 / Current channel-config response */
export interface ChannelConfigResponse {
  /** 当前配置 / Current channel configuration */
  channel_config: ChannelConfigMap
  /** 声道数 / Channel count */
  channel_count: number
  /** 服务端默认配置 / Server-side default configuration */
  default_config: ChannelConfigMap
  /** 当前音频名 / Current audio name */
  current_audio_name: string | null
  /** 音源布局 / Source layout */
  source_layout: string
  /** stem 列表 / Stem list */
  source_names: string[]
}

/** 通用状态响应 / Generic status response */
export interface ApiStatusResponse {
  /** 状态 / Response status */
  status?: string
  scan?: AudioInputScan
  /** 错误 / Error message */
  error?: string
  /** 应用数量 / Number of files updated */
  applied_to?: number
  /** 输出文件 / Output file */
  output_file?: string
  /** 是否全部导出 / Whether all files exported */
  all_exported?: boolean
}

/** 导出进度响应 / Export-progress response */
export interface ExportProgressResponse {
  /** 是否正在导出 / Whether export is running */
  is_exporting: boolean
  /** 当前进度 / Current progress */
  progress: number
  /** 总数 / Total count */
  total: number
  /** 导出结果 / Export results */
  results: Array<{ name: string; status: string; output_file?: string; error?: string }> | null
  /** 是否全部导出 / Whether all files exported */
  all_exported: boolean
}
