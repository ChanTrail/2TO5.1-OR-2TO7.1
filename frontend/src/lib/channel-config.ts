/**
 * 声道配置工具函数 / Channel-configuration utility functions
 */
import type { ChannelConfigMap } from "@/types/mixer"

/**
 * 深拷贝声道配置。
 * Deep-copy a channel configuration.
 *
 * Params：
 * - config: T，任意可 JSON 序列化配置。
 *   T, any JSON-serializable configuration.
 *
 * Returns:
 * - T：深拷贝结果 / deep-copied result.
 */
export function cloneConfig<T>(config: T): T {
  return JSON.parse(JSON.stringify(config)) as T
}

/**
 * 移除静音/独奏等预览态字段，得到可保存和导出的干净配置。
 * Remove preview-only mute/solo fields and return a clean config that can be
 * saved or exported.
 *
 * Params：
 * - config: ChannelConfigMap，当前声道配置。
 *   ChannelConfigMap, current channel configuration.
 *
 * Returns:
 * - ChannelConfigMap：清理后的配置 / cleaned configuration.
 */
export function getCleanChannelConfig(config: ChannelConfigMap): ChannelConfigMap {
  const cleanConfig = cloneConfig(config)

  for (const channel of Object.values(cleanConfig)) {
    delete channel._soloMuted
    for (const source of channel.sources) {
      if (source._originalVolume !== undefined) {
        source.volume = source._originalVolume
        delete source._originalVolume
      }
      if (source._soloOriginalVolume !== undefined) {
        source.volume = source._soloOriginalVolume
        delete source._soloOriginalVolume
      }
    }
  }

  return cleanConfig
}

/**
 * 将秒格式化为 mm:ss。
 * Format seconds as mm:ss.
 *
 * Params：
 * - seconds: number，时间秒数。
 *   number, time in seconds.
 *
 * Returns:
 * - string：格式化时间 / formatted time.
 */
export function formatPlaybackTime(seconds: number): string {
  const safeSeconds = Number.isFinite(seconds) ? Math.max(0, seconds) : 0
  const minutes = Math.floor(safeSeconds / 60)
  const remainder = Math.floor(safeSeconds % 60)
  return `${minutes.toString().padStart(2, "0")}:${remainder.toString().padStart(2, "0")}`
}
