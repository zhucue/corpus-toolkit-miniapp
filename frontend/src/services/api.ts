import type {
  ApiResponse,
  AnalysisConfig,
  CleanData,
  FileExtractData,
  LexicalDiversityData,
  LoginData,
  LogLikelihoodItem,
  NgramData,
  ProfileItem,
  ResourceItem,
  SentenceListData,
  UserInfo,
  WordFrequencyData,
} from "@/types/api";
import {
  getBaseUrl,
  getToken,
  isTokenExpiredResponse,
  refreshToken,
  request,
  setToken,
} from "./http";

export interface LocalTextFile {
  name: string;
  size: number;
  path?: string;
  file?: File;
}

const UPLOAD_ERROR_CODE = 5000;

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

function uploadError<T>(message: string, code = UPLOAD_ERROR_CODE): ApiResponse<T> {
  return {
    code,
    message,
    data: null,
    timestamp: Date.now(),
  };
}

function parseUploadResponseFromString<T>(raw: string): ApiResponse<T> {
  try {
    const parsed: unknown = JSON.parse(raw);
    if (isApiResponse<T>(parsed)) return parsed;
  } catch {
    return uploadError<T>("文件解析响应格式异常");
  }
  return uploadError<T>("文件解析响应格式异常");
}

function parseUploadResponse<T>(raw: unknown): ApiResponse<T> {
  if (isApiResponse<T>(raw)) return raw;
  if (typeof raw === "string") return parseUploadResponseFromString<T>(raw);
  return uploadError<T>("文件解析响应格式异常");
}

function messageFromUnknown(value: unknown): string | null {
  if (!isRecord(value)) return null;
  return typeof value.message === "string" && value.message.length > 0 ? value.message : null;
}

function uploadFailMessage(error: unknown): string {
  if (isRecord(error) && typeof error.errMsg === "string" && error.errMsg.length > 0) {
    return "文件上传失败：" + error.errMsg;
  }
  return "文件上传失败，请检查本地服务是否运行";
}

function authHeader(): Record<string, string> {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function parseFetchUploadResponse<T>(response: Response): Promise<ApiResponse<T>> {
  let raw: unknown = null;
  try {
    raw = await response.json();
  } catch {
    try {
      raw = await response.text();
    } catch {
      raw = null;
    }
  }
  if (!response.ok) {
    return {
      code: response.status,
      message: messageFromUnknown(raw) ?? "文件上传失败，请稍后重试",
      data: null,
      timestamp: Date.now(),
    };
  }
  return parseUploadResponse<T>(raw);
}

export function defaultConfig(language: "zh" | "en"): AnalysisConfig {
  return {
    language,
    profile: { id: language === "en" ? "profile-en-academic" : "profile-zh-academic" },
    resources: {},
    options: {},
  };
}

export async function login(code: string) {
  const response = await request<LoginData>("POST", "/auth/login", { code });
  if (response.code === 0 && response.data) {
    setToken(response.data.token);
  }
  return response;
}

export function getMe() {
  return request<UserInfo>("GET", "/auth/me");
}

export function getProfiles(language?: string) {
  const query = language ? `?language=${encodeURIComponent(language)}` : "";
  return request<{ items: ProfileItem[]; total: number }>("GET", `/analysis-profiles${query}`);
}

export function getResources(category?: string) {
  const query = category ? `?category=${encodeURIComponent(category)}` : "";
  return request<{ items: ResourceItem[]; total: number }>("GET", `/resources${query}`);
}

export function analyzeWordFrequency(text: string, config: AnalysisConfig, topN = 50) {
  return request<WordFrequencyData>("POST", "/analyses/word-frequency", {
    apiVersion: "v1",
    text,
    config,
    topN,
  });
}

export function analyzeNgram(text: string, config: AnalysisConfig, n = 2, topN = 50) {
  return request<NgramData>("POST", "/analyses/ngram", {
    apiVersion: "v1",
    text,
    config,
    n,
    topN,
  });
}

export function analyzeLexicalDiversity(text: string, config: AnalysisConfig) {
  return request<LexicalDiversityData>("POST", "/analyses/lexical-diversity", {
    apiVersion: "v1",
    text,
    config,
  });
}

export function analyzeLogLikelihoodText(
  textCorpus1: string,
  textCorpus2: string,
  config: AnalysisConfig,
) {
  return request<{ items: LogLikelihoodItem[] }>("POST", "/analyses/log-likelihood", {
    apiVersion: "v1",
    mode: "text",
    input: { textCorpus1, textCorpus2, config },
    topN: 50,
  });
}

export function cleanPreview(text: string, config: AnalysisConfig, rules?: string[]) {
  return request<CleanData>("POST", "/analyses/clean-preview", {
    apiVersion: "v1",
    text,
    config,
    ...(rules ? { rules } : {}),
  });
}

export function cleanText(text: string, config: AnalysisConfig, rules?: string[], orderId?: number) {
  return request<CleanData>("POST", "/analyses/clean", {
    apiVersion: "v1",
    text,
    config,
    ...(rules ? { rules } : {}),
    ...(orderId ? { orderId } : {}),
  });
}

export function querySentences(config: AnalysisConfig, keyword: string, fn?: string) {
  return request<SentenceListData>("POST", "/sentence-bank/query", {
    config,
    keyword: keyword || undefined,
    function: fn || undefined,
    page: 1,
    pageSize: 20,
  });
}

export function extractTextFromFile(file: LocalTextFile): Promise<ApiResponse<FileExtractData>> {
  // #ifdef H5
  if (file.file) {
    return extractTextFromBrowserFile(file);
  }
  // #endif
  return extractTextWithUniUpload(file);
}

async function extractTextFromBrowserFile(
  file: LocalTextFile,
  retryOnExpired = true,
): Promise<ApiResponse<FileExtractData>> {
  if (!file.file) {
    return uploadError<FileExtractData>("无法读取本地文件");
  }
  const formData = new FormData();
  formData.append("file", file.file, file.name);
  formData.append("fileName", file.name);
  try {
    const response = await fetch(`${getBaseUrl()}/files/extract-text`, {
      method: "POST",
      headers: authHeader(),
      body: formData,
    });
    const parsed = await parseFetchUploadResponse<FileExtractData>(response);
    if (retryOnExpired && isTokenExpiredResponse(parsed) && (await refreshToken())) {
      return extractTextFromBrowserFile(file, false);
    }
    return parsed;
  } catch (error) {
    return uploadError<FileExtractData>(uploadFailMessage(error));
  }
}

async function extractTextWithUniUpload(file: LocalTextFile): Promise<ApiResponse<FileExtractData>> {
  const response = await uploadWithUni(file);
  if (isTokenExpiredResponse(response) && (await refreshToken())) {
    return uploadWithUni(file);
  }
  return response;
}

function uploadWithUni(file: LocalTextFile): Promise<ApiResponse<FileExtractData>> {
  return new Promise((resolve) => {
    const uploadOptions: UniNamespace.UploadFileOption = {
      url: `${getBaseUrl()}/files/extract-text`,
      name: "file",
      timeout: 30000,
      header: authHeader(),
      formData: {
        fileName: file.name,
      },
      success(result) {
        if (result.statusCode < 200 || result.statusCode >= 300) {
          resolve(uploadError<FileExtractData>("文件上传失败，请稍后重试", result.statusCode));
          return;
        }
        resolve(parseUploadResponse<FileExtractData>(result.data));
      },
      fail(error) {
        resolve(uploadError<FileExtractData>(uploadFailMessage(error)));
      },
    };
    if (file.file) {
      uploadOptions.file = file.file;
    } else if (file.path) {
      uploadOptions.filePath = file.path;
    } else {
      resolve(uploadError<FileExtractData>("无法读取本地文件路径", 1003));
      return;
    }
    uni.uploadFile(uploadOptions);
  });
}

export interface CreateOrderData {
  orderId: number;
  wxPayParams: {
    timeStamp: string;
    nonceStr: string;
    package: string;
    signType: string;
    paySign: string;
  };
}

export function createOrder(tier: "monthly" | "yearly" | "credit") {
  return request<CreateOrderData>("POST", "/payment/create-order", { tier });
}

export function notifyPayment(orderId: number, transactionId: string, status: "paid" | "failed") {
  return request<{ status: string }>("POST", "/payment/notify", {
    orderId,
    transactionId,
    status,
  });
}
