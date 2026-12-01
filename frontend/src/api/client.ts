/**
 * Flask API 请求客户端 / Flask API request client
 */

/** API 请求错误 / API request error */
export class ApiError extends Error {
  /** HTTP 状态码 / HTTP status code */
  status: number

  /**
   * 创建 API 错误对象。
   * Create an API error object.
   *
   * Params：
   * - message: string，错误信息。
   *   string, error message.
   * - status: number，HTTP 状态码。
   *   number, HTTP status code.
   */
  constructor(message: string, status: number) {
    super(message)
    this.name = "ApiError"
    this.status = status
  }
}

/**
 * 解析响应 JSON，空响应返回空对象。
 * Parse a JSON response and return an empty object for empty bodies.
 *
 * Params：
 * - response: Response，Fetch 响应对象。
 *   Response, Fetch response object.
 *
 * Returns:
 * - Promise<T>：解析后的 JSON / parsed JSON.
 */
async function parseJson<T>(response: Response): Promise<T> {
  const text = await response.text()
  if (!text) {
    return {} as T
  }
  try {
    return JSON.parse(text) as T
  } catch {
    throw new ApiError("服务器返回了无效的 JSON / The server returned invalid JSON", response.status)
  }
}

/**
 * 发送 JSON API 请求并统一处理错误。
 * Send a JSON API request with centralized error handling.
 *
 * Params：
 * - path: string，API 路径。
 *   string, API path.
 * - options: RequestInit，Fetch 请求选项。
 *   RequestInit, Fetch request options.
 *
 * Returns:
 * - Promise<T>：响应数据 / response data.
 */
export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json")
  }

  const response = await fetch(path, { ...options, headers })
  const payload = await parseJson<T & { error?: string }>(response)

  if (!response.ok) {
    throw new ApiError(payload.error || `HTTP ${response.status}`, response.status)
  }
  if (payload.error) {
    throw new ApiError(payload.error, response.status)
  }

  return payload
}

/**
 * 以 JSON POST 调用 API。
 * Call an API endpoint with a JSON POST body.
 *
 * Params：
 * - path: string，API 路径。
 *   string, API path.
 * - body: unknown，请求 JSON。
 *   unknown, request JSON.
 *
 * Returns:
 * - Promise<T>：响应数据 / response data.
 */
export function apiPost<T>(path: string, body: unknown = {}): Promise<T> {
  return apiRequest<T>(path, { method: "POST", body: JSON.stringify(body) })
}
