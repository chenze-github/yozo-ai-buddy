import { ref } from "vue";

const STORAGE_KEY = "app_theme";

type ThemeMode = "light" | "dark" | "system";

const currentTheme = ref<ThemeMode>(loadTheme());

// Actual applied theme (after resolving "system")
const appliedTheme = ref<"light" | "dark">("dark");

let mediaQuery: MediaQueryList | null = null;
let mediaHandler: ((e: MediaQueryListEvent) => void) | null = null;

function loadTheme(): ThemeMode {
  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved === "light" || saved === "dark" || saved === "system") {
    return saved;
  }
  return "system"; // default = follow system
}

function resolveSystem(): "light" | "dark" {
  if (typeof window !== "undefined" && window.matchMedia) {
    return window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  }
  return "dark";
}

function applyTheme(mode: ThemeMode) {
  const resolved = mode === "system" ? resolveSystem() : mode;
  appliedTheme.value = resolved;
  document.documentElement.setAttribute("data-theme", resolved);
}

function setupSystemListener() {
  cleanupSystemListener();
  if (typeof window !== "undefined" && window.matchMedia) {
    mediaQuery = window.matchMedia("(prefers-color-scheme: dark)");
    mediaHandler = () => {
      if (currentTheme.value === "system") {
        applyTheme("system");
      }
    };
    mediaQuery.addEventListener("change", mediaHandler);
  }
}

function cleanupSystemListener() {
  if (mediaQuery && mediaHandler) {
    mediaQuery.removeEventListener("change", mediaHandler);
  }
  mediaQuery = null;
  mediaHandler = null;
}

export function useTheme() {
  function setTheme(mode: ThemeMode) {
    currentTheme.value = mode;
    localStorage.setItem(STORAGE_KEY, mode);
    applyTheme(mode);
    if (mode === "system") {
      setupSystemListener();
    } else {
      cleanupSystemListener();
    }
  }

  function initTheme() {
    applyTheme(currentTheme.value);
    if (currentTheme.value === "system") {
      setupSystemListener();
    }
  }

  return {
    currentTheme,
    appliedTheme,
    setTheme,
    initTheme,
  };
}
