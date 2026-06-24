<script setup lang="ts">
import { onMounted } from "vue";
import { useTheme } from "@/composables/useTheme";

const { initTheme } = useTheme();
onMounted(() => initTheme());
</script>

<template>
  <router-view />
</template>

<style>
/*
  ================================================
   Theme System — CSS Variables
   :root                    → dark  (default)
   [data-theme="light"]    → light
   ================================================
*/

/* ── Base (Dark) ──────────────────────────────── */
:root {
  /* Backgrounds */
  --bg-app: #1a1a2e;
  --bg-sidebar: rgba(255, 255, 255, 0.03);
  --bg-main: #1a1a2e;
  --bg-card: rgba(255, 255, 255, 0.05);
  --bg-card-hover: rgba(255, 255, 255, 0.08);
  --bg-input: rgba(255, 255, 255, 0.06);
  --bg-surface: #1e1e36;
  --bg-code: rgba(255, 255, 255, 0.05);

  /* Borders */
  --border: rgba(255, 255, 255, 0.06);
  --border-light: rgba(255, 255, 255, 0.1);
  --border-accent: rgba(74, 158, 255, 0.3);

  /* Text */
  --text-primary: #ffffff;
  --text-secondary: rgba(255, 255, 255, 0.6);
  --text-muted: rgba(255, 255, 255, 0.3);
  --text-dim: rgba(255, 255, 255, 0.15);

  /* Accent */
  --accent: #4a9eff;
  --accent-bg: rgba(74, 158, 255, 0.1);
  --gradient: linear-gradient(135deg, #4a9eff, #6c63ff);

  /* Danger */
  --danger: #ff6b6b;
  --danger-bg: rgba(255, 107, 107, 0.15);

  /* Shadows */
  --shadow-sm: 0 1px 3px rgba(0, 0, 0, 0.2);
  --shadow-md: 0 4px 12px rgba(0, 0, 0, 0.3);
  --shadow-lg: 0 8px 24px rgba(0, 0, 0, 0.4);

  /* Login background */
  --bg-login: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
}

/* ── Light ────────────────────────────────────── */
[data-theme="light"] {
  --bg-app: #f0f2f5;
  --bg-sidebar: #ffffff;
  --bg-main: #f0f2f5;
  --bg-card: #ffffff;
  --bg-card-hover: #f7f8fa;
  --bg-input: #f5f5f5;
  --bg-surface: #ffffff;
  --bg-code: #f5f5f5;

  --border: #e8e8e8;
  --border-light: #d9d9d9;
  --border-accent: rgba(74, 158, 255, 0.25);

  --text-primary: #1a1a2e;
  --text-secondary: #5a5a72;
  --text-muted: #999;
  --text-dim: #ccc;

  --accent: #4a9eff;
  --accent-bg: rgba(74, 158, 255, 0.08);
  --gradient: linear-gradient(135deg, #4a9eff, #6c63ff);

  --danger: #e8453c;
  --danger-bg: rgba(232, 69, 60, 0.1);

  --shadow-sm: 0 1px 3px rgba(0, 0, 0, 0.08);
  --shadow-md: 0 4px 12px rgba(0, 0, 0, 0.1);
  --shadow-lg: 0 8px 24px rgba(0, 0, 0, 0.12);

  --bg-login: linear-gradient(135deg, #e8ecf1 0%, #d5dbe3 50%, #c8d0db 100%);
}

/* ── Global resets ────────────────────────────── */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body, #app {
  height: 100%;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  overflow: hidden;
  background: var(--bg-app);
  color: var(--text-primary);
}

/* Scrollbar */
::-webkit-scrollbar {
  width: 6px;
}
::-webkit-scrollbar-track {
  background: transparent;
}
::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.12);
  border-radius: 3px;
}
[data-theme="light"] ::-webkit-scrollbar-thumb {
  background: rgba(0, 0, 0, 0.12);
}
</style>
