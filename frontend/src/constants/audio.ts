/**
 * 音频与声道布局常量 / Audio and channel-layout constants
 */

/** 项目 GitHub 地址 / Project GitHub URL */
export const PROJECT_GITHUB_URL = "https://github.com/ChanTrail/2TO5.1-OR-2TO7.1"

/** 声场图中的百分比坐标 / Percentage position in the sound-stage diagram */
export interface ChannelPosition {
  /** 水平位置百分比（从左到右） / Horizontal percentage from left to right */
  x: number
  /** 垂直位置百分比（从前到后） / Vertical percentage from front to back */
  y: number
}

/** 声道显示信息 / Channel display information */
export interface ChannelDisplayInfo {
  /** 中文名称 / Chinese display name */
  name: string
  /** 缩写 / Abbreviation */
  abbr: string
  /** 声场图位置 / Sound-stage diagram position */
  position: ChannelPosition
}

/** 听者位置 / Listener position */
export const LISTENER_POSITION: ChannelPosition = { x: 50, y: 58 }

/** 5.1 声道显示映射 / 5.1 channel display map */
export const CHANNEL_NAMES_51: Record<string, ChannelDisplayInfo> = {
  left_front: { name: "左前 (L)", abbr: "L", position: { x: 18, y: 15 } },
  right_front: { name: "右前 (R)", abbr: "R", position: { x: 82, y: 15 } },
  center: { name: "中置 (C)", abbr: "C", position: { x: 50, y: 15 } },
  lfe: { name: "低音 (LFE)", abbr: "LFE", position: { x: 50, y: 31 } },
  left_surround: { name: "左环绕 (LS)", abbr: "LS", position: { x: 10, y: 66 } },
  right_surround: { name: "右环绕 (RS)", abbr: "RS", position: { x: 90, y: 66 } },
}

/** 7.1 声道显示映射 / 7.1 channel display map */
export const CHANNEL_NAMES_71: Record<string, ChannelDisplayInfo> = {
  ...CHANNEL_NAMES_51,
  left_surround: { name: "左环绕 (LS)", abbr: "LS", position: { x: 8, y: 58 } },
  right_surround: { name: "右环绕 (RS)", abbr: "RS", position: { x: 92, y: 58 } },
  rear_left_surround: { name: "左后环绕 (LB)", abbr: "LB", position: { x: 20, y: 86 } },
  rear_right_surround: { name: "右后环绕 (RB)", abbr: "RB", position: { x: 80, y: 86 } },
}

/** 5.1 编辑卡片顺序 / 5.1 editor-card order */
export const CHANNEL_ORDER_51 = [
  "center",
  "left_front",
  "left_surround",
  "lfe",
  "right_front",
  "right_surround",
]

/** 7.1 编辑卡片顺序 / 7.1 editor-card order */
export const CHANNEL_ORDER_71 = [
  "center",
  "left_front",
  "left_surround",
  "rear_left_surround",
  "lfe",
  "right_front",
  "right_surround",
  "rear_right_surround",
]

/** stem 中文名称 / Chinese stem names */
export const SOURCE_NAMES: Record<string, string> = {
  vocals: "人声",
  bass: "低音",
  drums: "鼓",
  guitar: "吉他",
  instrumental: "伴奏",
  piano: "钢琴",
  other: "其他",
  speech: "对白",
  music: "音乐",
  sfx: "音效",
}

/** 源声道中文名称 / Chinese source-channel names */
export const CHANNEL_TYPE_NAMES: Record<string, string> = {
  left: "左声道",
  right: "右声道",
  mono: "单声道",
}

/**
 * 根据声道数获取声道显示映射。
 * Get the channel display map for a channel count.
 *
 * Params：
 * - channelCount: number，全带宽声道数。
 *   number, full-bandwidth channel count.
 *
 * Returns:
 * - Record<string, ChannelDisplayInfo>：显示映射 / display map.
 */
export function getChannelNames(channelCount: number): Record<string, ChannelDisplayInfo> {
  return channelCount === 7 ? CHANNEL_NAMES_71 : CHANNEL_NAMES_51
}

/**
 * 根据声道数获取编辑卡片顺序。
 * Get editor-card order for a channel count.
 *
 * Params：
 * - channelCount: number，全带宽声道数。
 *   number, full-bandwidth channel count.
 *
 * Returns:
 * - string[]：声道键列表 / channel-key list.
 */
export function getChannelOrder(channelCount: number): string[] {
  return channelCount === 7 ? CHANNEL_ORDER_71 : CHANNEL_ORDER_51
}
