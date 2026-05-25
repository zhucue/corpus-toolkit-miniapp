<script setup lang="ts">
import { computed, ref } from "vue";
import AnalysisMeta from "@/components/analysis-meta/index.vue";
import FileTextUploader from "@/components/file-text-uploader/index.vue";
import PaymentGuide from "@/components/payment-guide/index.vue";
import ResourcePicker from "@/components/resource-picker/index.vue";
import { analyzeLexicalDiversity, defaultConfig } from "@/services/api";
import { useUserStore } from "@/stores/user";
import type { AnalysisMetric, FileExtractData, LexicalDiversityData } from "@/types/api";

const QUOTA_EXCEEDED_CODE = 1001;

const userStore = useUserStore();
const language = ref<"en" | "zh">("en");
const text = ref("");
const loading = ref(false);
const result = ref<LexicalDiversityData | null>(null);
const showPaymentGuide = ref(false);
const config = computed(() => defaultConfig(language.value));

const metricNames: Record<AnalysisMetric, string> = {
  ttr: "TTR",
  sttr: "STTR",
  mtld: "MTLD",
  mattr: "MATTR",
};

async function runAnalyze(): Promise<void> {
  if (text.value.trim().length < 50) {
    uni.showToast({ title: "文本过短，建议至少 50 个字符", icon: "none" });
    return;
  }
  if (!(await userStore.ensureLogin())) return;
  loading.value = true;
  try {
    const response = await analyzeLexicalDiversity(text.value, config.value);
    if (response.code === 0 && response.data) result.value = response.data;
    else if (response.code === QUOTA_EXCEEDED_CODE) showPaymentGuide.value = true;
    else uni.showToast({ title: response.message, icon: "none" });
  } finally {
    loading.value = false;
  }
}

function applyExtractedText(payload: {
  mode: "replace" | "append";
  text: string;
  files: FileExtractData[];
}): void {
  text.value = payload.mode === "replace" ? payload.text : `${text.value}\n\n${payload.text}`.trim();
  uni.showToast({ title: `已导入 ${payload.files.length} 个文件`, icon: "none" });
}
</script>

<template>
  <view class="page">
    <view class="hero section">
      <text class="eyebrow">Lexical Diversity</text>
      <text class="hero-title">词汇丰富度</text>
      <text class="hero-subtitle">用多指标观察文本词汇多样性，并保留解读依据。</text>
    </view>

    <ResourcePicker :config="config" class="section" />

    <view class="card section">
      <view class="language-switch">
        <text :class="['tag', { activeTag: language === 'en' }]" @tap="language = 'en'">
          English
        </text>
        <text :class="['tag', { activeTag: language === 'zh' }]" @tap="language = 'zh'">
          中文
        </text>
      </view>
      <FileTextUploader label="上传语料文件" @apply="applyExtractedText" />
      <textarea
        v-model="text"
        class="textarea"
        maxlength="10000"
        placeholder="粘贴至少 50 个字符的文本..."
      />
      <view class="row footer">
        <text>{{ text.length }}/10000</text>
        <text>建议使用完整段落以提高稳定性</text>
      </view>
      <button class="primary-button" :loading="loading" @tap="runAnalyze">分析丰富度</button>
    </view>

    <view v-if="result" class="card section">
      <text class="card-title">指标概览</text>
      <view class="metric-grid">
        <view v-for="(value, key) in result.metrics" :key="key" class="metric">
          <text class="metric-value">{{ value ?? "N/A" }}</text>
          <text class="metric-label">{{ metricNames[key as AnalysisMetric] }}</text>
        </view>
      </view>
      <view class="notes">
        <text v-for="note in result.interpretation.notes" :key="note.metric" class="note">
          {{ note.message }}
        </text>
      </view>
      <AnalysisMeta :meta="result.meta" />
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

.activeTag {
  border-color: var(--ct-color-brand);
  background: var(--ct-color-brand);
  color: #fff;
}

.footer {
  margin: 10rpx 0 22rpx;
  color: var(--ct-color-muted);
  font-size: 22rpx;
}

.metric-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16rpx;
  margin-top: 18rpx;
}

.metric {
  padding: 24rpx;
  border: 1rpx solid rgba(22, 119, 255, 0.14);
  border-radius: var(--ct-radius-md);
  background: var(--ct-color-brand-bg);
}

.metric-value {
  display: block;
  color: var(--ct-color-brand);
  font-size: 40rpx;
  font-weight: 800;
}

.metric-label,
.note {
  display: block;
  color: var(--ct-color-muted);
  font-size: 24rpx;
}

.notes {
  display: flex;
  flex-direction: column;
  gap: 12rpx;
  margin-top: 24rpx;
}

.note {
  padding: 14rpx 18rpx;
  border-radius: 12rpx;
  background: var(--ct-color-fill);
}
</style>
