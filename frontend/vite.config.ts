/**
 * Vite 前端构建配置 / Vite frontend build configuration
 *
 * 构建产物由 Flask 的 ``/app`` 静态路径托管；开发服务器把 ``/api`` 代理到 Flask。
 * Build output is served by Flask under ``/app``; the dev server proxies ``/api``
 * requests to Flask.
 */
import path from "node:path"

import tailwindcss from "@tailwindcss/vite"
import vue from "@vitejs/plugin-vue"
import { defineConfig } from "vite"

export default defineConfig({
  base: "/app/",
  plugins: [vue(), tailwindcss()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    proxy: {
      "/api": {
        target: "http://127.0.0.1:5000",
        changeOrigin: true,
      },
    },
  },
})
