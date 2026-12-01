/**
 * 轻量 Toast 状态管理 / Lightweight toast state management
 */
import { readonly, ref } from "vue"

/** Toast 类型 / Toast variant */
export type ToastType = "info" | "success" | "warning" | "error"

/** Toast 条目 / Toast item */
export interface ToastItem {
  /** 唯一 ID / Unique identifier */
  id: number
  /** 展示文本 / Display text */
  message: string
  /** 类型 / Variant */
  type: ToastType
}

const toasts = ref<ToastItem[]>([])
let nextToastId = 1

/**
 * 新增 Toast 并在指定时间后移除。
 * Add a toast and remove it after a timeout.
 *
 * Params：
 * - message: string，展示文本。
 *   string, display text.
 * - type: ToastType，Toast 类型。
 *   ToastType, toast variant.
 * - duration: number，展示毫秒数。
 *   number, display duration in milliseconds.
 */
function pushToast(message: string, type: ToastType = "info", duration = 3200): void {
  const item = { id: nextToastId++, message, type }
  toasts.value.push(item)
  window.setTimeout(() => {
    toasts.value = toasts.value.filter((toast) => toast.id !== item.id)
  }, duration)
}

/**
 * 获取 Toast 状态与操作方法。
 * Get toast state and actions.
 *
 * Params：
 *   无 / None
 *
 * Returns:
 * - object：只读 Toast 列表与 pushToast 方法 / read-only toast list and pushToast action.
 */
export function useToast() {
  return {
    toasts: readonly(toasts),
    pushToast,
  }
}
