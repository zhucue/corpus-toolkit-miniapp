<script setup lang="ts">
import type { AnalysisResultMeta } from "@/types/api";

defineProps<{
  meta: AnalysisResultMeta;
}>();
</script>

<template>
  <view class="card meta">
    <view class="meta-head">
      <text class="meta-title">方法与资源</text>
      <text class="meta-badge">可复现</text>
    </view>
    <text class="meta-line">{{ meta.method.summary }}</text>
    <view class="resource-list">
      <text v-for="resource in meta.resources" :key="resource.id" class="tag">
        {{ resource.name }} · {{ resource.version }}
      </text>
    </view>
    <view v-if="meta.warnings.length" class="warnings">
      <text v-for="warning in meta.warnings" :key="warning.code" class="warning">
        {{ warning.message }}
      </text>
    </view>
  </view>
</template>

<style scoped>
.meta {
  margin-top: 32rpx;
  border-color: rgba(22, 119, 255, 0.18);
  background: linear-gradient(180deg, #ffffff 0%, #f8fbff 100%);
}

.meta-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20rpx;
}

.meta-title {
  display: block;
  color: var(--ct-color-title);
  font-size: 29rpx;
  font-weight: 700;
}

.meta-badge {
  padding: 4rpx 12rpx;
  border-radius: 999rpx;
  background: var(--ct-color-success-soft);
  color: var(--ct-color-success);
  font-size: 20rpx;
  font-weight: 700;
}

.meta-line {
  display: block;
  margin-top: 16rpx;
  color: var(--ct-color-text);
  font-size: 24rpx;
  line-height: 1.7;
}

.resource-list {
  display: flex;
  flex-wrap: wrap;
  gap: 10rpx;
  margin-top: 18rpx;
}

.warnings {
  display: flex;
  flex-direction: column;
  gap: 10rpx;
  margin-top: 16rpx;
}

.warning {
  display: block;
  padding: 12rpx 16rpx;
  border-radius: 12rpx;
  background: var(--ct-color-warning-soft);
  color: var(--ct-color-warning);
  font-size: 24rpx;
}
</style>
