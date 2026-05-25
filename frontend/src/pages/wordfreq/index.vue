<script setup lang="ts">
import { computed, ref } from "vue";
import AnalysisMeta from "@/components/analysis-meta/index.vue";
import FileTextUploader from "@/components/file-text-uploader/index.vue";
import PaymentGuide from "@/components/payment-guide/index.vue";
import ResourcePicker from "@/components/resource-picker/index.vue";
import { analyzeNgram, analyzeWordFrequency, defaultConfig } from "@/services/api";
import { useUserStore } from "@/stores/user";
import type { FileExtractData, NgramData, WordFrequencyData } from "@/types/api";

const QUOTA_EXCEEDED_CODE = 1001;

const userStore = useUserStore();
const mode = ref<"word" | "ngram">("word");
const language = ref<"en" | "zh">("en");
const n = ref(2);
const text = ref("");
const loading = ref(false);
const wordResult = ref<WordFrequencyData | null>(null);
const ngramResult = ref<NgramData | null>(null);

const showPaymentGuide = ref(false);
const config = computed(() => defaultConfig(language.value));
const canAnalyze = computed(() => text.value.trim().length >= 10 && text.value.length <= 5000);
const activeResult = computed(() => (mode.value === "word" ? wordResult.value : ngramResult.value));

async function runAnalyze(): Promise<void> {
  if (!canAnalyze.value) {
    uni.showToast({ title: "请输入 10 到 5000 个字符", icon: "none" });
    return;
  }
  if (!(await userStore.ensureLogin())) return;
  loading.value = true;
  try {
    const response =
      mode.value === "word"
        ? await analyzeWordFrequency(text.value, config.value, 50)
        : await analyzeNgram(text.value, config.value, n.value, 50);
    if (response.code !== 0 || !response.data) {
      if (response.code === QUOTA_EXCEEDED_CODE) {
        showPaymentGuide.value = true;
      } else {
        uni.showToast({ title: response.message, icon: "none" });
      }
      return;
    }
    if (mode.value === "word") wordResult.value = response.data as WordFrequencyData;
    else ngramResult.value = response.data as NgramData;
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
      <text class="eyebrow">Frequency Analysis</text>
      <text class="hero-title">词频与 N-gram</text>
      <text class="hero-subtitle">查看高频词、搭配模式与资源配置对结果的影响。</text>
    </view>

    <ResourcePicker :config="config" class="section" />

    <view class="segment section">
      <text :class="['segment-item', { active: mode === 'word' }]" @tap="mode = 'word'">词频</text>
      <text :class="['segment-item', { active: mode === 'ngram' }]" @tap="mode = 'ngram'">
        N-gram
      </text>
    </view>

    <view class="card section input-card">
      <view class="row controls">
        <view class="language-switch">
          <text :class="['tag', { activeTag: language === 'en' }]" @tap="language = 'en'">
            English
          </text>
          <text :class="['tag', { activeTag: language === 'zh' }]" @tap="language = 'zh'">
            中文
          </text>
        </view>
        <view v-if="mode === 'ngram'" class="n-control">
          <text
            v-for="size in [2, 3, 4]"
            :key="size"
            :class="['tag', { activeTag: n === size }]"
            @tap="n = size"
          >
            {{ size }}-gram
          </text>
        </view>
      </view>
      <FileTextUploader label="上传语料文件" @apply="applyExtractedText" />
      <textarea
        v-model="text"
        class="textarea"
        maxlength="5000"
        placeholder="粘贴论文段落、访谈文本或语料片段..."
      />
      <view class="row form-footer">
        <text :class="['counter', { invalid: !canAnalyze && text.length > 0 }]">
          {{ text.length }}/5000
        </text>
        <text class="hint">不会保存原文，只记录输入摘要</text>
      </view>
      <button class="primary-button" :loading="loading" @tap="runAnalyze">开始分析</button>
    </view>

    <view v-if="activeResult" class="result-summary section">
      <view class="summary-card">
        <text class="summary-value">
          {{
            mode === "word" && wordResult
              ? wordResult.summary.totalTokens
              : ngramResult?.totalNgrams
          }}
        </text>
        <text class="summary-label">{{ mode === "word" ? "Tokens" : "N-grams" }}</text>
      </view>
      <view class="summary-card">
        <text class="summary-value">
          {{ mode === "word" && wordResult ? wordResult.summary.totalTypes : n }}
        </text>
        <text class="summary-label">{{ mode === "word" ? "Types" : "Size" }}</text>
      </view>
    </view>

    <view v-if="mode === 'word' && wordResult" class="card section">
      <view class="result-head">
        <text class="card-title">Top tokens</text>
        <text class="card-subtitle">按频次排序</text>
      </view>
      <view v-for="item in wordResult.items.slice(0, 20)" :key="item.token" class="result-row">
        <text class="result-token">{{ item.token }}</text>
        <view class="result-metric">
          <text>{{ item.count }}</text>
          <text class="bar" :style="{ width: `${Math.max(item.frequency * 100, 8)}%` }" />
        </view>
      </view>
      <AnalysisMeta :meta="wordResult.meta" />
    </view>

    <view v-if="mode === 'ngram' && ngramResult" class="card section">
      <view class="result-head">
        <text class="card-title">Top N-grams</text>
        <text class="card-subtitle">共 {{ ngramResult.totalNgrams }} 个</text>
      </view>
      <view v-for="item in ngramResult.items.slice(0, 20)" :key="item.ngram" class="result-row">
        <text class="result-token">{{ item.ngram }}</text>
        <view class="result-metric">
          <text>{{ item.count }}</text>
          <text class="bar" :style="{ width: `${Math.max(item.frequency * 100, 8)}%` }" />
        </view>
      </view>
      <AnalysisMeta :meta="ngramResult.meta" />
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
.controls {
  align-items: flex-start;
  margin-bottom: 18rpx;
}

.language-switch,
.n-control {
  display: flex;
  flex-wrap: wrap;
  gap: 10rpx;
}

.activeTag {
  border-color: var(--ct-color-brand);
  background: var(--ct-color-brand);
  color: #fff;
}

.form-footer {
  margin: 10rpx 0 22rpx;
}

.counter,
.hint {
  color: var(--ct-color-muted);
  font-size: 22rpx;
}

.counter.invalid {
  color: var(--ct-color-danger);
}

.result-summary {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18rpx;
}

.summary-card {
  padding: 28rpx;
  border: 1rpx solid rgba(22, 119, 255, 0.18);
  border-radius: var(--ct-radius-lg);
  background: #fff;
  box-shadow: var(--ct-shadow-card);
}

.summary-value {
  display: block;
  color: var(--ct-color-brand);
  font-size: 46rpx;
  font-weight: 800;
}

.summary-label {
  display: block;
  color: var(--ct-color-muted);
  font-size: 23rpx;
}

.result-head {
  margin-bottom: 14rpx;
}

.result-row {
  display: grid;
  grid-template-columns: 1.4fr 1fr;
  gap: 18rpx;
  align-items: center;
  padding: 18rpx 0;
}

.result-token {
  color: var(--ct-color-title);
  font-size: 27rpx;
  font-weight: 600;
}

.result-metric {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8rpx;
  color: var(--ct-color-brand);
  font-size: 24rpx;
  font-weight: 700;
}

.bar {
  display: block;
  max-width: 180rpx;
  height: 8rpx;
  border-radius: 999rpx;
  background: linear-gradient(90deg, var(--ct-color-brand), var(--ct-color-brand-hover));
}
</style>
