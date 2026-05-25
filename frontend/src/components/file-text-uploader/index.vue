<script setup lang="ts">
import { computed, ref } from "vue";
import { extractTextFromFile, type LocalTextFile } from "@/services/api";
import { useUserStore } from "@/stores/user";
import type { FileExtractData } from "@/types/api";

const SUPPORTED_EXTENSIONS = ["txt", "pdf", "xlsx", "xlsm", "xls"];

const props = withDefaults(
  defineProps<{
    label?: string;
    disabled?: boolean;
    maxCount?: number;
  }>(),
  {
    label: "上传 PDF / TXT / Excel",
    disabled: false,
    maxCount: 3,
  },
);

const emit = defineEmits<{
  (
    event: "apply",
    payload: { mode: "replace" | "append"; text: string; files: FileExtractData[] },
  ): void;
}>();

const userStore = useUserStore();
const loading = ref(false);
const files = ref<FileExtractData[]>([]);

const summary = computed(() => {
  if (!files.value.length) return "支持 TXT、文本型 PDF、Excel .xlsx/.xlsm/.xls";
  const totalChars = files.value.reduce((sum, file) => sum + file.charCount, 0);
  return `已解析 ${files.value.length} 个文件，${totalChars} 字符`;
});

function extensionOf(name: string): string {
  const parts = name.toLowerCase().split(".");
  return parts.length > 1 ? parts[parts.length - 1] : "";
}

function fileNameFromPath(path: string): string {
  const normalized = path.replace(/\\/g, "/");
  const parts = normalized.split("/");
  return parts[parts.length - 1] || "uploaded-file";
}

function isSupported(file: LocalTextFile): boolean {
  return SUPPORTED_EXTENSIONS.includes(extensionOf(file.name));
}

function isBrowserFile(
  file: UniNamespace.ChooseFileSuccessCallbackResultFile | File,
): file is File {
  return typeof File !== "undefined" && file instanceof File;
}

function normalizeH5File(
  file: UniNamespace.ChooseFileSuccessCallbackResultFile | File,
): LocalTextFile {
  if (isBrowserFile(file)) {
    return {
      name: file.name,
      size: file.size,
      file,
    };
  }
  return {
    name: fileNameFromPath(file.path),
    size: file.size,
    path: file.path,
  };
}

function chooseH5Files(count: number): Promise<LocalTextFile[]> {
  return new Promise((resolve) => {
    uni.chooseFile({
      count,
      type: "all",
      extension: SUPPORTED_EXTENSIONS,
      success(result) {
        const selected = Array.isArray(result.tempFiles) ? result.tempFiles : [result.tempFiles];
        resolve(selected.map((file) => normalizeH5File(file)));
      },
      fail() {
        resolve([]);
      },
    });
  });
}

function chooseWechatFiles(count: number): Promise<LocalTextFile[]> {
  return new Promise((resolve) => {
    // #ifdef MP-WEIXIN
    wx.chooseMessageFile({
      count,
      type: "file",
      extension: SUPPORTED_EXTENSIONS,
      success(result: WechatFilePicker.ChooseMessageFileResult) {
        resolve(
          result.tempFiles.map((file) => ({
            name: file.name,
            size: file.size,
            path: file.path,
          })),
        );
      },
      fail() {
        resolve([]);
      },
    });
    // #endif
    // #ifndef MP-WEIXIN
    resolve([]);
    // #endif
  });
}

function chooseLocalFiles(count: number): Promise<LocalTextFile[]> {
  // #ifdef MP-WEIXIN
  return chooseWechatFiles(count);
  // #endif
  // #ifndef MP-WEIXIN
  return chooseH5Files(count);
  // #endif
}

function applyText(
  mode: "replace" | "append",
  text: string,
  parsedFiles: FileExtractData[],
): void {
  emit("apply", { mode, text, files: parsedFiles });
}

function showApplyAction(text: string, parsedFiles: FileExtractData[]): Promise<void> {
  return new Promise((resolve) => {
    uni.showActionSheet({
      itemList: ["替换当前文本", "追加到当前文本"],
      success(result) {
        applyText(result.tapIndex === 0 ? "replace" : "append", text, parsedFiles);
      },
      fail(error) {
        const errMsg = typeof error.errMsg === "string" ? error.errMsg.toLowerCase() : "";
        if (!errMsg.includes("cancel")) {
          applyText("replace", text, parsedFiles);
          uni.showToast({ title: "已自动导入文本", icon: "none" });
        }
      },
      complete() {
        resolve();
      },
    });
  });
}

async function pickAndUpload(): Promise<void> {
  if (props.disabled || loading.value) return;
  if (!(await userStore.ensureLogin())) return;
  loading.value = true;
  try {
    const selected = await chooseLocalFiles(props.maxCount);
    if (!selected.length) return;
    const unsupported = selected.filter((file) => !isSupported(file));
    if (unsupported.length) {
      uni.showToast({ title: "仅支持 txt、pdf、xlsx、xlsm、xls", icon: "none" });
    }
    const supported = selected.filter(isSupported);
    if (!supported.length) return;

    const parsed: FileExtractData[] = [];
    for (const file of supported) {
      const response = await extractTextFromFile(file);
      if (response.code !== 0 || !response.data) {
        uni.showToast({ title: response.message, icon: "none" });
        continue;
      }
      parsed.push(response.data);
    }

    if (!parsed.length) return;
    files.value = parsed;
    const mergedText = parsed.map((file) => file.text).filter((item) => item.trim()).join("\n\n");
    if (!mergedText.trim()) {
      uni.showToast({ title: "未抽取到可用文本", icon: "none" });
      return;
    }
    await showApplyAction(mergedText, parsed);
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <view class="upload-box">
    <view class="upload-copy">
      <text class="upload-title">{{ label }}</text>
      <text class="upload-subtitle">{{ summary }}</text>
    </view>
    <button class="upload-button" :loading="loading" :disabled="disabled" @tap="pickAndUpload">
      {{ loading ? "解析中" : "选择文件" }}
    </button>
    <view v-if="files.length" class="file-list">
      <view v-for="file in files" :key="file.fileName" class="file-item">
        <text class="file-name">{{ file.fileName }}</text>
        <text class="file-meta">{{ file.fileType }} · {{ file.charCount }} 字符</text>
        <text v-for="warning in file.warnings" :key="warning.code" class="file-warning">
          {{ warning.message }}
        </text>
      </view>
    </view>
  </view>
</template>

<style scoped>
.upload-box {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
  margin-bottom: 18rpx;
  padding: 22rpx;
  border: 1rpx dashed rgba(22, 119, 255, 0.28);
  border-radius: var(--ct-radius-md);
  background: linear-gradient(135deg, rgba(22, 119, 255, 0.08), rgba(22, 119, 255, 0.02));
}

.upload-copy {
  display: flex;
  flex-direction: column;
  gap: 6rpx;
}

.upload-title {
  color: var(--ct-color-title);
  font-size: 26rpx;
  font-weight: 700;
}

.upload-subtitle,
.file-meta,
.file-warning {
  color: var(--ct-color-muted);
  font-size: 22rpx;
  line-height: 1.5;
}

.upload-button {
  width: 100%;
  height: 72rpx;
  border-radius: var(--ct-radius-md);
  background: #fff;
  color: var(--ct-color-brand);
  font-size: 25rpx;
  font-weight: 700;
}

.file-list {
  display: flex;
  flex-direction: column;
  gap: 10rpx;
}

.file-item {
  padding: 14rpx 16rpx;
  border-radius: 12rpx;
  background: rgba(255, 255, 255, 0.75);
}

.file-name {
  display: block;
  color: var(--ct-color-title);
  font-size: 24rpx;
  font-weight: 700;
}

.file-meta,
.file-warning {
  display: block;
  margin-top: 4rpx;
}

.file-warning {
  color: var(--ct-color-warning);
}
</style>
