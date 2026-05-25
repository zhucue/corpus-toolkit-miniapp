<script setup lang="ts">
import { ref } from "vue";
import { createOrder, notifyPayment } from "@/services/api";
import type { CreateOrderData } from "@/services/api";

const props = defineProps<{
  visible: boolean;
  showCredit?: boolean;
}>();

const emit = defineEmits<{
  close: [];
  success: [orderId: number, tier: string];
}>();

const paying = ref(false);

async function purchase(tier: "credit" | "monthly" | "yearly"): Promise<void> {
  paying.value = true;
  try {
    const resp = await createOrder(tier);
    if (resp.code !== 0 || !resp.data) {
      uni.showToast({ title: resp.message || "创建订单失败", icon: "none" });
      return;
    }
    const orderData: CreateOrderData = resp.data;
    // #ifdef MP-WEIXIN
    await wxPay(orderData, tier);
    // #endif
    // #ifndef MP-WEIXIN
    await mockPay(orderData, tier);
    // #endif
  } finally {
    paying.value = false;
  }
}

function wxPay(orderData: CreateOrderData, tier: string): Promise<void> {
  return new Promise((resolve) => {
    const p = orderData.wxPayParams;
    uni.requestPayment({
      provider: "wxpay",
      timeStamp: p.timeStamp,
      nonceStr: p.nonceStr,
      package: p.package,
      signType: p.signType,
      paySign: p.paySign,
      async success() {
        await onSuccess(orderData.orderId, tier);
        resolve();
      },
      fail() {
        uni.showToast({ title: "支付已取消", icon: "none" });
        resolve();
      },
    });
  });
}

async function mockPay(orderData: CreateOrderData, tier: string): Promise<void> {
  await notifyPayment(orderData.orderId, `mock-tx-${Date.now()}`, "paid");
  await onSuccess(orderData.orderId, tier);
}

async function onSuccess(orderId: number, tier: string): Promise<void> {
  uni.showToast({ title: "支付成功", icon: "success" });
  emit("success", orderId, tier);
}
</script>

<template>
  <view v-if="props.visible" class="overlay" @tap="emit('close')">
    <view class="modal" @tap.stop>
      <text class="title">解锁完整功能</text>
      <text class="desc">订阅后无限次使用所有分析和清洗功能。</text>
      <view class="options">
        <view v-if="props.showCredit" class="option hl" @tap="purchase('credit')">
          <text class="price">¥20</text>
          <text class="label">单次清洗</text>
          <text class="note">无字符/文件限制</text>
        </view>
        <view class="option" @tap="purchase('monthly')">
          <text class="price">¥19.9/月</text>
          <text class="label">月度订阅</text>
          <text class="note">无限次使用全部功能</text>
        </view>
        <view class="option" @tap="purchase('yearly')">
          <text class="price">¥99/年</text>
          <text class="label">年度订阅（最划算）</text>
          <text class="note">无限次使用全部功能</text>
        </view>
      </view>
      <button class="close-btn" :loading="paying" @tap="emit('close')">
        稍后再说
      </button>
    </view>
  </view>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  z-index: 999;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.5);
}

.modal {
  width: 600rpx;
  padding: 40rpx;
  border-radius: 24rpx;
  background: var(--ct-color-card);
}

.title {
  display: block;
  color: var(--ct-color-title);
  font-size: 34rpx;
  font-weight: 800;
}

.desc {
  display: block;
  margin-top: 12rpx;
  color: var(--ct-color-muted);
  font-size: 24rpx;
  line-height: 1.5;
}

.options {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
  margin-top: 30rpx;
}

.option {
  padding: 24rpx;
  border: 1rpx solid var(--ct-color-border);
  border-radius: 16rpx;
  background: var(--ct-color-fill);
}

.option.hl {
  border-color: rgba(22, 119, 255, 0.42);
  background: linear-gradient(135deg, rgba(22, 119, 255, 0.08), rgba(22, 119, 255, 0.02));
}

.price {
  display: block;
  color: var(--ct-color-brand);
  font-size: 32rpx;
  font-weight: 800;
}

.label {
  display: block;
  margin-top: 6rpx;
  color: var(--ct-color-title);
  font-size: 26rpx;
  font-weight: 600;
}

.note {
  display: block;
  margin-top: 4rpx;
  color: var(--ct-color-muted);
  font-size: 22rpx;
}

.close-btn {
  margin-top: 24rpx;
  border: 1rpx solid var(--ct-color-border);
  border-radius: 12rpx;
  background: transparent;
  color: var(--ct-color-muted);
  font-size: 26rpx;
}
</style>
