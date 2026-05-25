<script setup lang="ts">
import { ref } from "vue";
import AppTabBar from "@/components/app-tab-bar/index.vue";
import PaymentGuide from "@/components/payment-guide/index.vue";
import { defaultConfig, querySentences } from "@/services/api";
import { useUserStore } from "@/stores/user";
import type { SentenceItem } from "@/types/api";

const QUOTA_EXCEEDED_CODE = 1001;

const userStore = useUserStore();
const keyword = ref("");
const fn = ref("");
const loading = ref(false);
const items = ref<SentenceItem[]>([]);
const total = ref(0);
const showPaymentGuide = ref(false);
const config = defaultConfig("en");

async function search(): Promise<void> {
  if (!(await userStore.ensureLogin())) return;
  loading.value = true;
  try {
    const response = await querySentences(config, keyword.value, fn.value);
    if (response.code === 0 && response.data) {
      items.value = response.data.items.length ? response.data.items : response.data.recommendations;
      total.value = response.data.total;
    } else if (response.code === QUOTA_EXCEEDED_CODE) {
      showPaymentGuide.value = true;
    } else {
      uni.showToast({ title: response.message, icon: "none" });
    }
  } finally {
    loading.value = false;
  }
}

function copy(text: string): void {
  uni.setClipboardData({ data: text });
}
</script>

<template>
  <view class="page">
    <view class="hero section">
      <text class="eyebrow">Sentence Bank</text>
      <text class="hero-title">学术句库</text>
      <text class="hero-subtitle">按关键词、章节和语用功能检索论文表达。</text>
    </view>

    <view class="card section">
      <input v-model="keyword" class="search-input" placeholder="搜索 academic / study / hedging..." />
      <view class="function-row">
        <text
          v-for="name in ['hedging', 'reporting', 'comparing']"
          :key="name"
          :class="['tag', { activeTag: fn === name }]"
          @tap="fn = fn === name ? '' : name"
        >
          {{ name }}
        </text>
      </view>
      <button class="primary-button" :loading="loading" @tap="search">搜索句库</button>
    </view>

    <view v-if="items.length" class="section-head">
      <text class="card-title">结果</text>
      <text class="section-action">共 {{ total }} 条</text>
    </view>

    <view v-for="item in items" :key="item.id" class="card sentence" @longpress="copy(item.text)">
      <text class="sentence-text">{{ item.text }}</text>
      <view class="function-row">
        <text class="tag">{{ item.section }}</text>
        <text v-for="itemFn in item.functions" :key="itemFn" class="tag">{{ itemFn }}</text>
      </view>
      <text class="source">{{ item.sourceType }} · {{ item.usageNote }}</text>
    </view>

    <PaymentGuide
      :visible="showPaymentGuide"
      :show-credit="false"
      @close="showPaymentGuide = false"
      @success="showPaymentGuide = false"
    />

    <AppTabBar active="sentence" />
  </view>
</template>

<style scoped>
.function-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10rpx;
  margin: 18rpx 0;
}

.activeTag {
  border-color: var(--ct-color-brand);
  background: var(--ct-color-brand);
  color: #fff;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 18rpx;
}

.section-action {
  color: var(--ct-color-brand);
  font-size: 24rpx;
  font-weight: 700;
}

.sentence {
  margin-bottom: 16rpx;
}

.sentence-text {
  display: block;
  color: var(--ct-color-title);
  font-size: 28rpx;
  font-weight: 600;
  line-height: 1.7;
}

.source {
  display: block;
  color: var(--ct-color-muted);
  font-size: 23rpx;
  line-height: 1.6;
}
</style>
