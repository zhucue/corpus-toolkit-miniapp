<script setup lang="ts">
import AppTabBar from "@/components/app-tab-bar/index.vue";

const tools = [
  {
    name: "词频与 N-gram",
    desc: "快速查看高频词、搭配、类型数量和资源来源",
    path: "/pages/wordfreq/index",
    icon: "Aa",
    color: "blue",
  },
  {
    name: "词汇丰富度",
    desc: "TTR、STTR、MTLD、MATTR 多指标评估",
    path: "/pages/lexical-diversity/index",
    icon: "Tt",
    color: "green",
  },
  {
    name: "对数似然比",
    desc: "比较两段语料的关键词差异与显著性",
    path: "/pages/log-likelihood/index",
    icon: "LL",
    color: "orange",
  },
  {
    name: "语料清洗",
    desc: "处理 PDF 断行、页码、引用标记和空行",
    path: "/pages/cleaner/index",
    icon: "Cl",
    color: "red",
  },
];

function goTo(path: string): void {
  uni.navigateTo({ url: path });
}
</script>

<template>
  <view class="page">
    <view class="hero section">
      <text class="eyebrow">Corpus Toolkit</text>
      <text class="hero-title">语言学工具箱</text>
      <text class="hero-subtitle">
        面向论文写作与语料分析的轻量工具集。每个结果都保留方法说明、模板和资源版本。
      </text>
      <view class="hero-stats">
        <view class="stat">
          <text class="stat-value">6</text>
          <text class="stat-label">MVP 工具</text>
        </view>
        <view class="stat">
          <text class="stat-value">v1</text>
          <text class="stat-label">API 契约</text>
        </view>
        <view class="stat">
          <text class="stat-value">Meta</text>
          <text class="stat-label">可解释结果</text>
        </view>
      </view>
    </view>

    <view class="section-head">
      <text class="card-title">分析工具</text>
      <text class="section-action">全部可用</text>
    </view>

    <view class="tool-grid section">
      <view
        v-for="tool in tools"
        :key="tool.path"
        :class="['tool-card', tool.color]"
        @tap="goTo(tool.path)"
      >
        <view class="tool-icon">{{ tool.icon }}</view>
        <text class="tool-title">{{ tool.name }}</text>
        <text class="tool-desc">{{ tool.desc }}</text>
      </view>
    </view>

    <view class="card section">
      <view class="card-row">
        <view>
          <text class="card-title">默认资源方案</text>
          <text class="card-subtitle">中文学术默认、英文学术默认会随语言自动选择</text>
        </view>
        <text class="tag">Active</text>
      </view>
      <view class="resource-chain">
        <text>Profile</text>
        <text>Tokenizer</text>
        <text>Stopwords</text>
        <text>Meta</text>
      </view>
    </view>

    <AppTabBar active="home" />
  </view>
</template>

<style scoped>
.hero-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14rpx;
  margin-top: 32rpx;
}

.stat {
  padding: 18rpx 12rpx;
  border: 1rpx solid rgba(22, 119, 255, 0.14);
  border-radius: 16rpx;
  background: rgba(255, 255, 255, 0.72);
}

.stat-value {
  display: block;
  color: var(--ct-color-brand);
  font-size: 32rpx;
  font-weight: 800;
}

.stat-label {
  display: block;
  margin-top: 4rpx;
  color: var(--ct-color-muted);
  font-size: 21rpx;
}

.section-head,
.card-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20rpx;
  margin-bottom: 18rpx;
}

.section-action {
  color: var(--ct-color-brand);
  font-size: 24rpx;
  font-weight: 700;
}

.tool-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18rpx;
}

.tool-card {
  position: relative;
  overflow: hidden;
  min-height: 230rpx;
  padding: 26rpx;
  border: 1rpx solid var(--ct-color-border);
  border-radius: 22rpx;
  background: #fff;
  box-shadow: var(--ct-shadow-card);
}

.tool-card::after {
  position: absolute;
  right: -40rpx;
  bottom: -52rpx;
  width: 150rpx;
  height: 150rpx;
  border-radius: 999rpx;
  background: var(--tool-bg);
  content: "";
}

.tool-card.blue {
  --tool-bg: rgba(22, 119, 255, 0.11);
}

.tool-card.green {
  --tool-bg: rgba(82, 196, 26, 0.13);
}

.tool-card.orange {
  --tool-bg: rgba(250, 173, 20, 0.15);
}

.tool-card.red {
  --tool-bg: rgba(255, 77, 79, 0.12);
}

.tool-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 62rpx;
  height: 62rpx;
  border-radius: 16rpx;
  background: var(--ct-color-brand-soft);
  color: var(--ct-color-brand);
  font-size: 24rpx;
  font-weight: 800;
}

.tool-title {
  display: block;
  margin-top: 20rpx;
  color: var(--ct-color-title);
  font-size: 29rpx;
  font-weight: 700;
}

.tool-desc {
  display: block;
  margin-top: 10rpx;
  color: var(--ct-color-muted);
  font-size: 23rpx;
  line-height: 1.55;
}

.resource-chain {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10rpx;
  margin-top: 24rpx;
}

.resource-chain text {
  height: 56rpx;
  border-radius: 12rpx;
  background: var(--ct-color-fill);
  color: var(--ct-color-muted);
  font-size: 22rpx;
  font-weight: 600;
  text-align: center;
  line-height: 56rpx;
}
</style>
