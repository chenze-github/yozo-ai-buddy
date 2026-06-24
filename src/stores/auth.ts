import { defineStore } from "pinia";
import { ref, computed } from "vue";

export interface User {
  id: string;
  username: string;
  email: string;
  role?: string;
  avatar?: string;
}

export const useAuthStore = defineStore("auth", () => {
  const user = ref<User | null>(null);
  const token = ref<string | null>(null);

  const isLoggedIn = computed(() => !!token.value);

  function init() {
    const saved = localStorage.getItem("auth");
    if (saved) {
      try {
        const data = JSON.parse(saved);
        token.value = data.token;
        user.value = data.user;
      } catch {
        localStorage.removeItem("auth");
      }
    }
  }

  async function login(username: string, _password: string) {
    const mockUser: User = {
      id: "1",
      username,
      email: `${username}@example.com`,
      role: username === "admin" ? "admin" : "user",
    };
    const mockToken = "mock-jwt-token";

    user.value = mockUser;
    token.value = mockToken;
    localStorage.setItem("auth", JSON.stringify({ user: mockUser, token: mockToken }));
  }

  function logout() {
    user.value = null;
    token.value = null;
    localStorage.removeItem("auth");
  }

  return { user, token, isLoggedIn, init, login, logout };
});
