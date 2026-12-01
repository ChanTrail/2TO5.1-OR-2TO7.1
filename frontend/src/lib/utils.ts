/**
 * shadcn-vue 样式工具 / shadcn-vue style utilities
 */
import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"

/**
 * 合并 Tailwind 类名并处理冲突。
 * Merge Tailwind class names while resolving conflicting utilities.
 *
 * Params：
 * - inputs: ClassValue[]，待合并的类名输入。
 *   ClassValue[] class-name inputs to merge.
 *
 * Returns:
 * - string：合并后的类名 / merged class names.
 */
export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs))
}
