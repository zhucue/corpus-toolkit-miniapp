<script setup lang="ts">
import { computed, ref } from "vue";
import AnalysisMeta from "@/components/analysis-meta/index.vue";
import FileTextUploader from "@/components/file-text-uploader/index.vue";
import ResourcePicker from "@/components/resource-picker/index.vue";
import { cleanPreview, cleanText, createOrder, defaultConfig, notifyPayment } from "@/services/api";
import type { CreateOrderData } from "@/services/api";
import { getBaseUrl, getToken } from "@/services/http";
import { useUserStore } from "@/stores/user";
import type { AnalysisConfig, CleanData, FileExtractData } from "@/types/api";

const userStore = useUserStore();
const text = ref("");
const loading = ref(false);
const confirming = ref(false);
const result = ref<CleanData | null>(null);
const confirmed = ref(false);
const showPaymentGuide = ref(false);
const paying = ref(false);

const CREDIT_REQUIRED_CODE = 1008;

interface CleaningTemplate {
  id: string;
  name: string;
  scene: string;
  description: string;
  profileId: "profile-zh-academic" | "profile-en-academic" | "profile-en-general";
  language: "zh" | "en";
}

const cleaningTemplates = [
  {
    id: "clean-academic-pdf",
    name: "学术 PDF",
    scene: "论文/PDF",
    description: "去页码、引用标记、断字换行和多余空行。",
    profileId: "profile-zh-academic",
    language: "zh",
  },
  {
    id: "clean-web-text",
    name: "网页文本",
    scene: "网页复制",
    description: "清理 HTML、链接、邮箱、广告导航行。",
    profileId: "profile-en-general",
    language: "en",
  },
  {
    id: "clean-ocr-post",
    name: "OCR 后处理",
    scene: "扫描识别",
    description: "处理 OCR 噪点、连字和断字换行。",
    profileId: "profile-en-general",
    language: "en",
  },
  {
    id: "clean-social-media",
    name: "社媒文本",
    scene: "微博/小红书",
    description: "去链接、@提及、话题标签、转发标记和表情。",
    profileId: "profile-zh-academic",
    language: "zh",
  },
  {
    id: "clean-minimal",
    name: "最小清洗",
    scene: "通用保守",
    description: "只统一换行、控制字符和多余空行。",
    profileId: "profile-en-general",
    language: "en",
  },
] satisfies CleaningTemplate[];

const selectedTemplateId = ref<CleaningTemplate["id"]>("clean-academic-pdf");
const selectedTemplate = computed(
  () =>
    cleaningTemplates.find((template) => template.id === selectedTemplateId.value) ??
    cleaningTemplates[0],
);
const canDownload = computed(
  () => confirmed.value && Boolean(result.value?.cleanedText.trim()),
);
const config = computed<AnalysisConfig>(() => {
  const base = defaultConfig(selectedTemplate.value.language);
  return {
    ...base,
    profile: { id: selectedTemplate.value.profileId },
    resources: {
      ...base.resources,
      cleaningRules: { id: selectedTemplate.value.id },
    },
  };
});

function selectTemplate(templateId: CleaningTemplate["id"]): void {
  selectedTemplateId.value = templateId;
  result.value = null;
  confirmed.value = false;
}

async function preview(): Promise<void> {
  if (!text.value.trim()) return;
  if (!(await userStore.ensureLogin())) return;
  loading.value = true;
  try {
    const response = await cleanPreview(text.value, config.value);
    if (response.code === 0 && response.data) {
      result.value = response.data;
      confirmed.value = false;
    }
    else uni.showToast({ title: response.message, icon: "none" });
  } finally {
    loading.value = false;
  }
}

async function confirmClean(orderId?: number): Promise<void> {
  if (!text.value.trim()) return;
  if (!(await userStore.ensureLogin())) return;
  confirming.value = true;
  try {
    const response = await cleanText(text.value, config.value, undefined, orderId);
    if (response.code === 0 && response.data) {
      result.value = response.data;
      confirmed.value = true;
    } else if (response.code === CREDIT_REQUIRED_CODE) {
      showPaymentGuide.value = true;
    } else {
      uni.showToast({ title: response.message, icon: "none" });
    }
  } finally {
    confirming.value = false;
  }
}

function applyExtractedText(payload: {
  mode: "replace" | "append";
  text: string;
  files: FileExtractData[];
}): void {
  text.value = payload.mode === "replace" ? payload.text : `${text.value}\n\n${payload.text}`.trim();
  result.value = null;
  confirmed.value = false;
  uni.showToast({ title: `已导入 ${payload.files.length} 个文件`, icon: "none" });
}

function markInputChanged(): void {
  result.value = null;
  confirmed.value = false;
}

function replaceInputWithCleanedText(): void {
  const cleanedText = result.value?.cleanedText;
  if (!cleanedText) return;
  text.value = cleanedText;
  uni.showToast({ title: "已替换输入文本", icon: "none" });
}

function cleanedFileName(): string {
  const stamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
  return `cleaned-corpus-${stamp}.txt`;
}

async function downloadTextInH5(fileName: string, content: string): Promise<void> {
  const token = getToken();
  if (!token) throw new Error("missing token");
  const body = new URLSearchParams();
  body.append("fileName", fileName);
  body.append("text", content);
  body.append("token", token);
  const resp = await fetch(`${getBaseUrl()}/files/export-text`, {
    method: "POST",
    body,
  });
  if (!resp.ok) throw new Error(`export failed: ${resp.status}`);
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = fileName;
  anchor.style.display = "none";
  document.body.appendChild(anchor);
  anchor.click();
  window.setTimeout(() => {
    anchor.remove();
    URL.revokeObjectURL(url);
  }, 1000);
}

function copyCleanedText(content: string): Promise<void> {
  return new Promise((resolve, reject) => {
    uni.setClipboardData({
      data: content,
      success() {
        resolve();
      },
      fail(error) {
        reject(new Error(error.errMsg));
      },
    });
  });
}

function writeAndShareTextInWechat(fileName: string, content: string): Promise<void> {
  return new Promise((resolve, reject) => {
    // #ifdef MP-WEIXIN
    const filePath = `${wx.env.USER_DATA_PATH}/${fileName}`;
    wx.getFileSystemManager().writeFile({
      filePath,
      data: content,
      encoding: "utf8",
      success() {
        wx.shareFileMessage({
          filePath,
          fileName,
          success() {
            resolve();
          },
          fail(error) {
            reject(new Error(error.errMsg));
          },
        });
      },
      fail(error) {
        reject(new Error(error.errMsg));
      },
    });
    // #endif
    // #ifndef MP-WEIXIN
    resolve();
    // #endif
  });
}

async function downloadCleanedText(): Promise<void> {
  if (!canDownload.value || !result.value?.cleanedText) {
    uni.showToast({ title: "请先确认清洗后再下载", icon: "none" });
    return;
  }
  if (!(await userStore.ensureLogin())) {
    uni.showToast({ title: "登录后才能下载", icon: "none" });
    return;
  }
  const content = result.value.cleanedText;
  try {
    // #ifdef H5
    await downloadTextInH5(cleanedFileName(), content);
    uni.showToast({ title: "已开始下载 TXT", icon: "none" });
    // #endif
    // #ifdef MP-WEIXIN
    await writeAndShareTextInWechat(cleanedFileName(), content);
    uni.showToast({ title: "TXT 已生成", icon: "none" });
    // #endif
  } catch {
    await copyCleanedText(content);
    uni.showToast({ title: "下载受限，已复制文本", icon: "none" });
  }
}
async function purchaseCredit(): Promise<void> {
  if (!(await userStore.ensureLogin())) return;
  paying.value = true;
  try {
    const orderResp = await createOrder("credit");
    if (orderResp.code !== 0 || !orderResp.data) {
      uni.showToast({ title: orderResp.message || "创建订单失败", icon: "none" });
      return;
    }
    const orderData: CreateOrderData = orderResp.data;
    // #ifdef MP-WEIXIN
    await wxPay(orderData);
    // #endif
    // #ifndef MP-WEIXIN
    await mockPay(orderData);
    // #endif
  } finally {
    paying.value = false;
  }
}

function wxPay(orderData: CreateOrderData): Promise<void> {
  return new Promise((resolve) => {
    const params = orderData.wxPayParams;
    uni.requestPayment({
      provider: "wxpay",
      timeStamp: params.timeStamp,
      nonceStr: params.nonceStr,
      package: params.package,
      signType: params.signType,
      paySign: params.paySign,
      async success() {
        await onPaymentSuccess(orderData.orderId);
        resolve();
      },
      fail() {
        uni.showToast({ title: "支付已取消", icon: "none" });
        resolve();
      },
    });
  });
}

async function mockPay(orderData: CreateOrderData): Promise<void> {
  await notifyPayment(orderData.orderId, `mock-tx-${Date.now()}`, "paid");
  await onPaymentSuccess(orderData.orderId);
}

async function onPaymentSuccess(orderId: number): Promise<void> {
  showPaymentGuide.value = false;
  uni.showToast({ title: "支付成功", icon: "success" });
  await confirmClean(orderId);
}
</script>

<template>
  <view class="page">
    <view class="hero section">
      <text class="eyebrow">Corpus Cleaner</text>
      <text class="hero-title">语料清洗</text>
      <text class="hero-subtitle">先预览，再确认清洗。预览不消耗分析配额。</text>
    </view>

    <ResourcePicker :config="config" class="section" />

    <view class="card section template-card">
      <view class="section-head">
        <view>
          <text class="card-title">清洗模板</text>
          <text class="card-subtitle">选择适合文本来源的规则集，预览不消耗配额。</text>
        </view>
        <text class="tag">{{ selectedTemplate.scene }}</text>
      </view>
      <view class="template-grid">
        <view
          v-for="template in cleaningTemplates"
          :key="template.id"
          :class="['template-option', { active: selectedTemplateId === template.id }]"
          @tap="selectTemplate(template.id)"
        >
          <text class="template-name">{{ template.name }}</text>
          <text class="template-desc">{{ template.description }}</text>
        </view>
      </view>
    </view>

    <view class="card section">
      <FileTextUploader label="上传待清洗文件" @apply="applyExtractedText" />
      <textarea
        v-model="text"
        class="textarea"
        maxlength="50000"
        placeholder="粘贴待清洗文本..."
        @input="markInputChanged"
      />
      <view class="action-grid">
        <button class="secondary-button" :loading="loading" @tap="preview">预览清洗</button>
        <button class="primary-button" :loading="confirming" @tap="confirmClean()">确认清洗</button>
      </view>
    </view>

    <view v-if="result" class="card section">
      <view class="stats">
        <view class="stat">
          <text class="stat-value">{{ result.stats.removedChars }}</text>
          <text class="stat-label">移除字符</text>
        </view>
        <view class="stat">
          <text class="stat-value">{{ result.stats.removedLines }}</text>
          <text class="stat-label">移除行</text>
        </view>
        <view class="stat">
          <text class="stat-value">{{ result.stats.rulesApplied.length }}</text>
          <text class="stat-label">命中规则</text>
        </view>
      </view>
      <textarea :value="result.cleanedText" class="textarea output" disabled />
      <view class="action-grid">
        <button
          :class="['secondary-button', { disabled: !canDownload }]"
          :disabled="!canDownload"
          @tap="downloadCleanedText"
        >
          下载 TXT
        </button>
        <button class="primary-button" @tap="replaceInputWithCleanedText">
          替换为清洗结果
        </button>
      </view>
      <text class="download-hint">
        {{ confirmed ? "确认清洗结果可下载为 TXT。" : "当前是预览结果，请先点击确认清洗后再下载。" }}
      </text>
      <AnalysisMeta :meta="result.meta" />
    </view>

    <view v-if="showPaymentGuide" class="payment-overlay" @tap="showPaymentGuide = false">
      <view class="payment-modal" @tap.stop>
        <text class="modal-title">解锁本次清洗</text>
        <text class="modal-desc">预览结果满意？付费后即可确认清洗并下载完整结果。</text>
        <view class="payment-options">
          <view class="payment-option highlight" @tap="purchaseCredit">
            <text class="option-price">¥20</text>
            <text class="option-label">单次清洗</text>
            <text class="option-note">无字符/文件限制</text>
          </view>
          <view class="payment-option" @tap="purchaseCredit">
            <text class="option-price">¥19.9/月</text>
            <text class="option-label">月度订阅</text>
            <text class="option-note">无限次清洗+全部功能</text>
          </view>
          <view class="payment-option" @tap="purchaseCredit">
            <text class="option-price">¥99/年</text>
            <text class="option-label">年度订阅</text>
            <text class="option-note">最划算</text>
          </view>
        </view>
        <button class="close-btn" :loading="paying" @tap="showPaymentGuide = false">稍后再说</button>
      </view>
    </view>
  </view>
</template>

<style scoped>
.section-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20rpx;
  margin-bottom: 20rpx;
}

.template-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14rpx;
}

.template-option {
  min-height: 150rpx;
  padding: 20rpx;
  border: 1rpx solid var(--ct-color-border);
  border-radius: 18rpx;
  background: var(--ct-color-fill);
}

.template-option.active {
  border-color: rgba(22, 119, 255, 0.42);
  background: linear-gradient(135deg, rgba(22, 119, 255, 0.14), rgba(22, 119, 255, 0.04));
  box-shadow: 0 12rpx 30rpx rgba(22, 119, 255, 0.12);
}

.template-name,
.template-desc,
.download-hint {
  display: block;
}

.template-name {
  color: var(--ct-color-title);
  font-size: 27rpx;
  font-weight: 800;
}

.template-desc {
  margin-top: 8rpx;
  color: var(--ct-color-muted);
  font-size: 22rpx;
  line-height: 1.55;
}

.action-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16rpx;
  margin-top: 18rpx;
}

.stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12rpx;
  margin-bottom: 18rpx;
}

.stat {
  padding: 18rpx 10rpx;
  border-radius: 14rpx;
  background: var(--ct-color-fill);
}

.stat-value {
  display: block;
  color: var(--ct-color-brand);
  font-size: 34rpx;
  font-weight: 800;
  text-align: center;
}

.stat-label {
  display: block;
  color: var(--ct-color-muted);
  font-size: 21rpx;
  text-align: center;
}

.output {
  margin-top: 16rpx;
  background: var(--ct-color-fill);
}

.download-hint {
  margin-top: 12rpx;
  color: var(--ct-color-subtle);
  font-size: 22rpx;
}

.secondary-button.disabled {
  border-color: var(--ct-color-border);
  background: var(--ct-color-fill);
  box-shadow: none;
  color: var(--ct-color-subtle);
}

.payment-overlay {
  position: fixed;
  inset: 0;
  z-index: 999;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.5);
}

.payment-modal {
  width: 600rpx;
  padding: 40rpx;
  border-radius: 24rpx;
  background: var(--ct-color-card);
}

.modal-title {
  display: block;
  color: var(--ct-color-title);
  font-size: 34rpx;
  font-weight: 800;
}

.modal-desc {
  display: block;
  margin-top: 12rpx;
  color: var(--ct-color-muted);
  font-size: 24rpx;
  line-height: 1.5;
}

.payment-options {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
  margin-top: 30rpx;
}

.payment-option {
  padding: 24rpx;
  border: 1rpx solid var(--ct-color-border);
  border-radius: 16rpx;
  background: var(--ct-color-fill);
}

.payment-option.highlight {
  border-color: rgba(22, 119, 255, 0.42);
  background: linear-gradient(135deg, rgba(22, 119, 255, 0.08), rgba(22, 119, 255, 0.02));
}
</style>
