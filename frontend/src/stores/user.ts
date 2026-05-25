import { defineStore } from "pinia";
import { computed, ref } from "vue";
import { getMe, login } from "@/services/api";
import type { UserInfo } from "@/types/api";

function uniLogin(): Promise<string> {
  return new Promise((resolve, reject) => {
    uni.login({
      success: (result) => resolve(result.code),
      fail: reject,
    });
  });
}

export const useUserStore = defineStore("user", () => {
  const user = ref<UserInfo | null>(null);
  const loading = ref(false);
  const isLoggedIn = computed(() => user.value !== null || !!uni.getStorageSync("token"));

  async function fetchUser(): Promise<boolean> {
    const response = await getMe();
    if (response.code === 0 && response.data) {
      user.value = response.data;
      return true;
    }
    user.value = null;
    return false;
  }

  async function ensureLogin(): Promise<boolean> {
    loading.value = true;
    try {
      if (!uni.getStorageSync("token")) {
        const code = await uniLogin();
        const response = await login(code || `dev-${Date.now()}`);
        if (response.code !== 0) return false;
      }
      return fetchUser();
    } finally {
      loading.value = false;
    }
  }

  return { user, loading, isLoggedIn, fetchUser, ensureLogin };
});
