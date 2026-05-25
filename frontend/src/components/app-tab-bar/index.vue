<script setup lang="ts">
type TabKey = "home" | "sentence" | "user";
type TabItem = {
  key: TabKey;
  label: string;
  path: string;
  icon: string;
  activeIcon: string;
};

const props = defineProps<{
  active: TabKey;
}>();

const tabs = [
  {
    key: "home",
    label: "首页",
    path: "/pages/home/index",
    icon: "/static/tabbar/home.png",
    activeIcon: "/static/tabbar/home-white.png",
  },
  {
    key: "sentence",
    label: "句库",
    path: "/pages/sentence-bank/index",
    icon: "/static/tabbar/sentence.png",
    activeIcon: "/static/tabbar/sentence-white.png",
  },
  {
    key: "user",
    label: "我的",
    path: "/pages/user/index",
    icon: "/static/tabbar/user.png",
    activeIcon: "/static/tabbar/user-white.png",
  },
] satisfies TabItem[];

function navigateTab(tab: TabItem): void {
  if (props.active === tab.key) return;
  uni.reLaunch({ url: tab.path });
}
</script>

<template>
  <view class="app-tabbar">
    <view class="tabbar-panel">
      <view
        v-for="tab in tabs"
        :key="tab.key"
        :class="['tabbar-item', { active: props.active === tab.key }]"
        @tap="navigateTab(tab)"
      >
        <view class="icon-wrap">
          <image
            class="tab-icon-image"
            mode="aspectFit"
            :src="props.active === tab.key ? tab.activeIcon : tab.icon"
          />
        </view>
        <text class="tab-label">{{ tab.label }}</text>
      </view>
    </view>
  </view>
</template>

<style scoped>
.app-tabbar {
  position: fixed;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: 80;
  padding: 10rpx 28rpx calc(12rpx + env(safe-area-inset-bottom));
  background: linear-gradient(180deg, rgba(245, 247, 251, 0), rgba(245, 247, 251, 0.98) 44%);
  pointer-events: none;
}

.tabbar-panel {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12rpx;
  padding: 10rpx;
  border: 1rpx solid rgba(22, 119, 255, 0.12);
  border-radius: 28rpx;
  background: rgba(255, 255, 255, 0.96);
  box-shadow: 0 14rpx 42rpx rgba(15, 23, 42, 0.12);
  pointer-events: auto;
}

.tabbar-item {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12rpx;
  min-width: 0;
  height: 72rpx;
  border-radius: 20rpx;
  color: #6b7280;
}

.tabbar-item.active {
  background: linear-gradient(135deg, #1677ff, #4096ff);
  box-shadow: 0 12rpx 28rpx rgba(22, 119, 255, 0.26);
  color: #fff;
}

.icon-wrap {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 42rpx;
  height: 42rpx;
  flex: 0 0 auto;
}

.tab-icon-image {
  display: block;
  width: 32rpx;
  height: 32rpx;
}

.tab-label {
  color: currentcolor;
  font-size: 26rpx;
  font-weight: 800;
}
</style>
