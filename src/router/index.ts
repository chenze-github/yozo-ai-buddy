import { createRouter, createWebHistory } from "vue-router";
import { useAuthStore } from "@/stores/auth";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/login",
      name: "Login",
      component: () => import("@/views/Login.vue"),
    },
    {
      path: "/",
      component: () => import("@/views/Layout.vue"),
      redirect: "/chat",
      children: [
        {
          path: "chat",
          name: "Chat",
          component: () => import("@/views/Chat.vue"),
        },
        {
          path: "admin",
          name: "Admin",
          component: () => import("@/views/Admin.vue"),
        },
        {
          path: "settings",
          name: "Settings",
          component: () => import("@/views/Settings.vue"),
        },
      ],
    },
  ],
});

// Navigation guard
router.beforeEach((to, _from, next) => {
  const auth = useAuthStore();
  auth.init();
  if (to.name !== "Login" && !auth.isLoggedIn) {
    next({ name: "Login" });
  } else if (to.name === "Login" && auth.isLoggedIn) {
    next({ name: "Chat" });
  } else {
    next();
  }
});

export default router;
