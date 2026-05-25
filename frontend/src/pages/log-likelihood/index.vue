<script setup lang="ts">
import { computed, ref } from "vue";
import FileTextUploader from "@/components/file-text-uploader/index.vue";
import PaymentGuide from "@/components/payment-guide/index.vue";
import { analyzeLogLikelihoodText, defaultConfig } from "@/services/api";
import { useUserStore } from "@/stores/user";
import type { FileExtractData, LogLikelihoodItem } from "@/types/api";

const QUOTA_EXCEEDED_CODE = 1001;

const userStore = useUserStore();
const language = ref<"en" | "zh">("en");
const text1 = ref("");
const text2 = ref("");
const loading = ref(false);
const items = ref<LogLikelihoodItem[]>([]);
const showPaymentGuide = ref(false);
const config = computed(() => defaultConfig(language.value));

async function runAnalyze(): Promise<void> {
  if (text1.value.length < 10 || text2.value.length < 10) {
    uni.showToast({ title: "每段文本至少 10 个字符", icon: "none" });
    return;
  }
  if (!(await userStore.ensureLogin())) return;
  loading.value = true;
  try {
    const response = await analyzeLogLikelihoodText(text1.value, text2.value, config.value);
    if (response.code === 0 && response.data) items.value = response.data.items;
    else if (response.code === QUOTA_EXCEEDED_CODE) showPaymentGuide.value = true;
    else uni.showToast({ title: response.message, icon: "none" });
  } finally {
    loading.value = false;
  }
}

function applyToCorpusA(payload: {
  mode: "replace" | "append";
  text: string;
  files: FileExtractData[];
}): void {
  text1.value =
    payload.mode === "replace" ? payload.text : `${text1.value}\n\n${payload.text}`.trim();
  uni.showToast({ title: `语料 A 已导入 ${payload.files.length} 个文件`, icon: "none" });
}

function applyToCorpusB(payload: {
  mode: "replace" | "append";
  text: string;
  files: FileExtractData[];
}): void {
  text2.value =
    payload.mode === "replace" ? payload.text : `${text2.value}\n\n${payload.text}`.trim();
  uni.showToast({ title: `语料 B 已导入 ${payload.files.length} 个文件`, icon: "none" });
}
</script>

<template>
  <view class="page">
    <view class="hero section">
      <text class="eyebrow">Keyword Comparison</text>
      <text class="hero-title">对数似然比</text>
      <text class="hero-subtitle">比较两个语料中的关键词差异、显著性和方向。</text>
    </view>

    <view class="card section">
      <view class="language-switch">
        <text :class="['tag', { activeTag: language === 'en' }]" @tap="language = 'en'">
          English
        </text>
        <text :class="['tag', { activeTag: language === 'zh' }]" @tap="language = 'zh'">
          中文
        </text>
      </view>
      <FileTextUploader label="上传语料 A 文件" @apply="applyToCorpusA" />
      <textarea v-model="text1" class="textarea small" maxlength="5000" placeholder="语料 A..." />
      <FileTextUploader label="上传语料 B 文件" @apply="applyToCorpusB" />
      <textarea v-model="text2" class="textarea small" maxlength="5000" placeholder="语料 B..." />
      <button class="primary-button" :loading="loading" @tap="runAnalyze">计算差异</button>
    </view>

    <view v-if="items.length" class="card section">
      <view class="table-head">
        <text>词项</text>
        <text>LL</text>
        <text>方向</text>
      </view>
      <view v-for="item in items.slice(0, 30)" :key="item.word" class="table-row">
        <text class="word">{{ item.word }}</text>
        <text>{{ item.ll }}</text>
        <text :class="['direction', item.direction === '+' ? 'positive' : 'negative']">
          {{ item.direction }} {{ item.significance }}
        </text>
      </view>
    </view>
    <PaymentGuide
      :visible="showPaymentGuide"
      :show-credit="false"
      @close="showPaymentGuide = false"
      @success="showPaymentGuide = false"
    />
  </view>
</template>

<style scoped>
.language-switch {
  display: flex;
  gap: 10rpx;
  margin-bottom: 18rpx;
}

.small {
  min-height: 220rpx;
  margin-bottom: 16rpx;
}

.activeTag {
  border-color: var(--ct-color-brand);
  background: var(--ct-color-brand);
  color: #fff;
}

.table-head,
.table-row {
  display: grid;
  grid-template-columns: 1.3fr 0.7fr 1fr;
  gap: 12rpx;
  align-items: center;
  padding: 18rpx 0;
  font-size: 24rpx;
}

.table-head {
  color: var(--ct-color-muted);
  font-weight: 700;
}

.word {
  color: var(--ct-color-title);
  font-weight: 700;
}

.direction {
  width: fit-content;
  padding: 4rpx 10rpx;
  border-radius: 999rpx;
  font-size: 22rpx;
  font-weight: 700;
}

.positive {
  background: var(--ct-color-danger-soft);
  color: var(--ct-color-danger);
}

.negative {
  background: var(--ct-color-brand-soft);
  color: var(--ct-color-brand);
}
</style>
