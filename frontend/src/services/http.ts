import type { ApiResponse } from "@/types/api";

const DEFAULT_BASE_URL = "http://127.0.0.1:8010/api/v1";
const TOKEN_EXPIRED_CODE = 2002;
const INTERNAL_ERROR_CODE = 5000;

interface AuthLoginData {
  token: string;
  expiresIn: number;
  isNewUser: boolean;
}

let refreshTask: Promise<boolean> | null = null;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isApiResponse<T>(value: unknown): value is ApiResponse<T> {
  if (!isRecord(value)) return false;
  return (
    typeof value.code === "number" &&
    typeof value.message === "string" &&
    "data" in value &&
    typeof value.timestamp === "number"
  );
}

function errorResponse<T>(message: string, code = INTERNAL_ERROR_CODE): ApiResponse<T> {
  return {
    code,
    message,
    data: null,
    timestamp: Date.now(),
  };
}

export function isTokenExpiredResponse<T>(response: ApiResponse<T>): boolean {
  return response.code === TOKEN_EXPIRED_CODE;
}

export function getBaseUrl(): string {
  const configured = uni.getStorageSync("apiBaseUrl");
  return typeof configured === "string" && configured.length > 0 ? configured : DEFAULT_BASE_URL;
}

export function getToken(): string {
  const token = uni.getStorageSync("token");
  return typeof token === "string" ? token : "";
}

export function setToken(token: string): void {
  uni.setStorageSync("token", token);
}

export function clearToken(): void {
  uni.removeStorageSync("token");
}

function authHeader(): Record<string, string> {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

function uniLoginCode(): Promise<string> {
  return new Promise((resolve) => {
    uni.login({
      success(result) {
        resolve(result.code || `dev-${Date.now()}`);
      },
      fail() {
        resolve(`dev-${Date.now()}`);
      },
    });
  });
}

function loginWithCode(code: string): Promise<boolean> {
  return new Promise((resolve) => {
    uni.request({
      url: `${getBaseUrl()}/auth/login`,
      method: "POST",
      data: { code },
      timeout: 30000,
      header: {
        "Content-Type": "application/json",
      },
      success(response) {
        if (response.statusCode < 200 || response.statusCode >= 300) {
          resolve(false);
          return;
        }
        const body = response.data;
        if (!isApiResponse<AuthLoginData>(body) || body.code !== 0 || !body.data) {
          resolve(false);
          return;
        }
        setToken(body.data.token);
        resolve(true);
      },
      fail() {
        resolve(false);
      },
    });
  });
}

export async function refreshToken(): Promise<boolean> {
  if (refreshTask) return refreshTask;
  refreshTask = (async () => {
    clearToken();
    const code = await uniLoginCode();
    return loginWithCode(code);
  })();
  try {
    return await refreshTask;
  } finally {
    refreshTask = null;
  }
}

function sendRequest<T>(
  method: "GET" | "POST",
  path: string,
  data: Record<string, unknown> | undefined,
  retryOnExpired: boolean,
): Promise<ApiResponse<T>> {
  return new Promise((resolve, reject) => {
    uni.request({
      url: `${getBaseUrl()}${path}`,
      method,
      data,
      timeout: 30000,
      header: {
        "Content-Type": "application/json",
        ...authHeader(),
      },
      async success(response) {
        if (response.statusCode < 200 || response.statusCode >= 300) {
          resolve(errorResponse<T>("服务暂时不可用，请稍后重试", response.statusCode));
          return;
        }
        const body = isApiResponse<T>(response.data)
          ? response.data
          : errorResponse<T>("接口响应格式异常");
        if (retryOnExpired && isTokenExpiredResponse(body) && (await refreshToken())) {
          resolve(await sendRequest<T>(method, path, data, false));
          return;
        }
        resolve(body);
      },
      fail(error) {
        reject(error);
      },
    });
  });
}

export function request<T>(
  method: "GET" | "POST",
  path: string,
  data?: Record<string, unknown>,
): Promise<ApiResponse<T>> {
  return sendRequest<T>(method, path, data, true);
}
