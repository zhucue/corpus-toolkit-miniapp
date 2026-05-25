<script setup lang="ts">
import { computed } from "vue";
import type { AnalysisConfig } from "@/types/api";

const props = defineProps<{
  config: AnalysisConfig;
}>();

const profileName = computed(() =>
  props.config.profile?.id === "profile-zh-academic" ? "中文学术默认" : "英文学术默认",
);
</script>

<template>
  <view class="resource-picker card">
    <view class="resource-main">
      <text class="label">当前分析模板</text>
      <text class="name">{{ profileName }}</text>
      <text class="hint">分词器、停用词、句库与清洗规则会随结果一起记录</text>
    </view>
    <view class="resource-side">
      <text class="tag">{{ config.language === "en" ? "English" : "中文" }}</text>
      <text class="status">Active</text>
    </view>
  </view>
</template>

<style scoped>
.resource-picker {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24rpx;
  padding: 28rpx;
}

.resource-main {
  flex: 1;
}

.resource-side {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 12rpx;
}

.label {
  display: block;
  color: var(--ct-color-muted);
  font-size: 22rpx;
}

.name {
  display: block;
  margin-top: 6rpx;
  color: var(--ct-color-title);
  font-size: 30rpx;
  font-weight: 700;
}

.hint {
  display: block;
  margin-top: 8rpx;
  color: var(--ct-color-subtle);
  font-size: 22rpx;
}

.status {
  color: var(--ct-color-success);
  font-size: 22rpx;
  font-weight: 700;
}
</style>
