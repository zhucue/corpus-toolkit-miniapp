<script setup lang="ts">
import { computed, onMounted } from "vue";
import AppTabBar from "@/components/app-tab-bar/index.vue";
import { useUserStore } from "@/stores/user";

const userStore = useUserStore();

const analysisPercent = computed(() => {
  const quota = userStore.user?.quota;
  if (!quota || quota.analysisLimit === null) return 100;
  return Math.min((quota.analysisUsed / quota.analysisLimit) * 100, 100);
});

const queryPercent = computed(() => {
  const quota = userStore.user?.quota;
  if (!quota || quota.queryLimit === null) return 100;
  return Math.min((quota.queryUsed / quota.queryLimit) * 100, 100);
});

onMounted(() => {
  if (uni.getStorageSync("token")) {
    void userStore.fetchUser();
  }
});
</script>

<template>
  <view class="page">
    <view class="hero section">
      <text class="eyebrow">Account</text>
      <text class="hero-title">我的</text>
      <text class="hero-subtitle">配额、会员和使用记录会集中在这里。</text>
    </view>

    <view v-if="!userStore.user" class="card section login-card">
      <view class="avatar">CT</view>
      <text class="card-title">登录后解锁完整功能</text>
      <text class="card-subtitle">可使用分析、句库、导出和会员配额。</text>
      <button class="primary-button" :loading="userStore.loading" @tap="userStore.ensureLogin">
        微信登录
      </button>
    </view>

    <view v-else class="card section profile-card">
      <view class="profile-head">
        <view class="avatar">CT</view>
        <view>
          <text class="name">{{ userStore.user.nickname }}</text>
          <text class="card-subtitle">会员等级：{{ userStore.user.tier }}</text>
        </view>
      </view>

      <view class="quota-card">
        <view class="quota-head">
          <text>分析配额</text>
          <text>
            {{ userStore.user.quota.analysisUsed }} /
            {{ userStore.user.quota.analysisLimit ?? "不限" }}
          </text>
        </view>
        <view class="progress">
          <view class="progress-inner" :style="{ width: `${analysisPercent}%` }" />
        </view>
      </view>

      <view class="quota-card">
        <view class="quota-head">
          <text>句库查询</text>
          <text>
            {{ userStore.user.quota.queryUsed }} /
            {{ userStore.user.quota.queryLimit ?? "不限" }}
          </text>
        </view>
        <view class="progress">
          <view class="progress-inner" :style="{ width: `${queryPercent}%` }" />
        </view>
      </view>
    </view>

    <AppTabBar active="user" />
  </view>
</template>

<style scoped>
.login-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 18rpx;
  text-align: center;
}

.avatar {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 96rpx;
  height: 96rpx;
  border-radius: 28rpx;
  background: linear-gradient(135deg, var(--ct-color-brand), var(--ct-color-brand-hover));
  box-shadow: var(--ct-shadow-float);
  color: #fff;
  font-size: 30rpx;
  font-weight: 800;
}

.profile-head {
  display: flex;
  align-items: center;
  gap: 20rpx;
  margin-bottom: 26rpx;
}

.name {
  display: block;
  color: var(--ct-color-title);
  font-size: 34rpx;
  font-weight: 800;
}

.quota-card {
  padding: 20rpx;
  border-radius: 16rpx;
  background: var(--ct-color-fill);
}

.quota-card + .quota-card {
  margin-top: 16rpx;
}

.quota-head {
  display: flex;
  justify-content: space-between;
  color: var(--ct-color-text);
  font-size: 25rpx;
  font-weight: 600;
}

.progress {
  overflow: hidden;
  height: 12rpx;
  margin-top: 14rpx;
  border-radius: 999rpx;
  background: #edf2f7;
}

.progress-inner {
  height: 100%;
  border-radius: 999rpx;
  background: linear-gradient(90deg, var(--ct-color-brand), var(--ct-color-brand-hover));
}
</style>
