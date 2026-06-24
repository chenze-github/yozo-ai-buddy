<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, nextTick } from "vue";
import { invoke } from "@tauri-apps/api/core";
import { listen, type UnlistenFn } from "@tauri-apps/api/event";

// ── Types ────────────────────────────────────────
interface EmbedInfo { path: string; name: string; }

// ── Props & Emits ────────────────────────────────
const props = defineProps<{ visible: boolean; filePath?: string; blankKind?: string }>();
const emit = defineEmits<{ (e: "close"): void; (e: "blank-done"): void }>();

// ── State ────────────────────────────────────────
const isEmbedded = ref(false);
const embeddedInfo = ref<EmbedInfo | null>(null);
const showSaveDialog = ref(false);
const embedError = ref<string>("");
const embedLoading = ref(false);
const collapsed = ref(false);

// Panel width
const panelWidth = ref(420);
const MAX_PCT = 0.75; // 75% max width
let resizeState: { startX: number; initW: number } | null = null;

let unlistenClosed: UnlistenFn | null = null;
let unlistenSave: UnlistenFn | null = null;
let embedUpdateTimer: number | null = null;
let wasVisible = false;

// ── Lifecycle ────────────────────────────────────
onMounted(async () => {
  unlistenClosed = await listen<null>("office-closed", () => {
    isEmbedded.value = false;
    embeddedInfo.value = null;
    showSaveDialog.value = false;
  });

  unlistenSave = await listen<null>("office-save-prompt", () => {
    showSaveDialog.value = true;
  });

  // Restore saved width
  const saved = localStorage.getItem("office_panel_width");
  if (saved) panelWidth.value = Math.max(280, Math.min(Math.round(window.innerWidth * MAX_PCT), parseInt(saved)));

  // Init embed if filePath already set and visible
  if (props.visible && props.filePath) {
    await nextTick();
    await doEmbed(props.filePath);
  }
  // Init blank embed if blankKind already set and visible
  if (props.visible && props.blankKind) {
    await nextTick();
    await doBlankEmbed(props.blankKind);
    emit("blank-done");
  }

  window.addEventListener("resize", onWindowResize);
});

onUnmounted(() => {
  unlistenClosed?.();
  unlistenSave?.();
  window.removeEventListener("resize", onWindowResize);
  if (embedUpdateTimer) cancelAnimationFrame(embedUpdateTimer);
});

// ── Watch props ──────────────────────────────
watch(() => props.visible, async (v) => {
  if (v && props.filePath && !wasVisible) {
    wasVisible = true;
    await nextTick();
    await doEmbed(props.filePath!);
  }
  if (!v) {
    wasVisible = false;
    // Close embedded Office when panel is hidden
    if (isEmbedded.value) {
      try { await invoke<boolean>("close_embedded_office"); } catch {}
      isEmbedded.value = false;
      embeddedInfo.value = null;
    }
  }
});

watch(() => props.filePath, async (path) => {
  if (path && props.visible && path !== "__blank__") {
    await nextTick();
    await doEmbed(path);
  }
});

watch(() => props.blankKind, async (kind) => {
  if (kind && props.visible) {
    collapsed.value = false;
    await nextTick();
    await doBlankEmbed(kind);
    emit("blank-done");
  }
});

// Sync Office window visibility when panel is collapsed/expanded
watch(collapsed, (isCollapsed) => {
  if (!isEmbedded.value) return;
  if (isCollapsed) {
    // Hide Office window immediately
    invoke<boolean>("show_embedded_office", { visible: false }).catch(() => {});
  } else {
    // Show and re-sync position
    invoke<boolean>("show_embedded_office", { visible: true }).catch(() => {});
    nextTick(() => syncEmbedRect());
  }
});

function onWindowResize() {
  if (isEmbedded.value) scheduleEmbedSync();
}

// ── Embed rect from panel DOM ────────────────────
function getEmbedRect() {
  const el = document.querySelector(".desktop-panel") as HTMLElement | null;
  if (!el) return null;
  const rect = el.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  // Title bar height
  const titleH = el.querySelector(".panel-titlebar")?.getBoundingClientRect().height || 44;
  const yTop = rect.top + titleH;
  const RESIZE_HANDLE_OFFSET = 4; // px from panel left edge to avoid covering the resize handle
  // Use screen coordinates: viewport + window screen position
  const screenX = window.screenX ?? window.screenLeft ?? 0;
  const screenY = window.screenY ?? window.screenTop ?? 0;
  return {
    x: Math.round((rect.left + screenX + RESIZE_HANDLE_OFFSET) * dpr),
    y: Math.round((yTop + screenY) * dpr),
    width: Math.round((rect.width - RESIZE_HANDLE_OFFSET) * dpr),
    height: Math.max(100, Math.round((rect.bottom - yTop) * dpr)),
  };
}

function scheduleEmbedSync() {
  if (embedUpdateTimer) cancelAnimationFrame(embedUpdateTimer);
  embedUpdateTimer = requestAnimationFrame(() => {
    embedUpdateTimer = null;
    syncEmbedRect();
  });
}

function syncEmbedRect() {
  const r = getEmbedRect();
  if (!r) return;
  invoke<boolean>("resize_embedded_office", { x: r.x, y: r.y, width: r.width, height: r.height }).catch(() => {});
}

// ── Embed a file ─────────────────────────────────
async function doEmbed(path: string) {
  embedError.value = "";
  embedLoading.value = true;

  // Expand panel
  collapsed.value = false;
  await nextTick();

  const r = getEmbedRect();
  if (!r) { embedError.value = "无法计算嵌入区域"; embedLoading.value = false; return; }

  try {
    const ok = await invoke<boolean>("embed_office_file", {
      path,
      x: Math.round(r.x),
      y: Math.round(r.y),
      width: Math.round(r.width),
      height: Math.round(r.height),
    });
    if (ok) {
      isEmbedded.value = true;
      embeddedInfo.value = { path, name: path.split("\\").pop() || path };
      showSaveDialog.value = false;
    } else {
      embedError.value = "嵌入失败，请重试";
    }
  } catch (e: any) {
    embedError.value = e?.message || String(e);
  } finally {
    embedLoading.value = false;
  }
}

/** Embed a blank Office document (Word/Excel/PowerPoint) */
async function doBlankEmbed(kind: string) {
  embedError.value = "";
  embedLoading.value = true;

  const r = getEmbedRect();
  if (!r) { embedError.value = "无法计算嵌入区域"; embedLoading.value = false; return; }

  try {
    const ok = await invoke<boolean>("embed_blank_office", {
      appKind: kind,
      x: Math.round(r.x),
      y: Math.round(r.y),
      width: Math.round(r.width),
      height: Math.round(r.height),
    });
    if (ok) {
      isEmbedded.value = true;
      const nameMap: Record<string, string> = { word: "空白文档.docx", excel: "空白工作簿.xlsx", powerpoint: "空白演示.pptx" };
      embeddedInfo.value = { path: `blank-${kind}`, name: nameMap[kind] || `空白.${kind}` };
      showSaveDialog.value = false;
    } else {
      embedError.value = "创建空白文档失败";
    }
  } catch (e: any) {
    embedError.value = e?.message || String(e);
  } finally {
    embedLoading.value = false;
  }
}

// ── Panel resize ─────────────────────────────────
function startPanelResize(e: MouseEvent) {
  if (e.button !== 0) return;
  e.preventDefault();
  resizeState = { startX: e.clientX, initW: panelWidth.value };
  document.body.style.cursor = "col-resize";
  document.body.style.userSelect = "none";
  window.addEventListener("mousemove", onResizeMove);
  window.addEventListener("mouseup", onResizeEnd);
}

function onResizeMove(e: MouseEvent) {
  if (!resizeState) return;
  const maxW = Math.round(window.innerWidth * MAX_PCT);
  // Moving mouse left = panel wider (cursor moves left from right edge)
  const dx = resizeState.startX - e.clientX;
  panelWidth.value = Math.max(280, Math.min(maxW, resizeState.initW + dx));
  if (isEmbedded.value) scheduleEmbedSync();
}

function onResizeEnd() {
  resizeState = null;
  document.body.style.cursor = "";
  document.body.style.userSelect = "";
  window.removeEventListener("mousemove", onResizeMove);
  window.removeEventListener("mouseup", onResizeEnd);
  localStorage.setItem("office_panel_width", String(panelWidth.value));
}

// ── Actions ──────────────────────────────────────
async function closeEmbedded() {
  try { await invoke<boolean>("close_embedded_office"); } catch {}
  isEmbedded.value = false;
  embeddedInfo.value = null;
}

async function focusEmbedded() {
  try { await invoke<boolean>("focus_embedded_office"); } catch {}
}

async function resolveSave(action: number) {
  try { await invoke<boolean>("resolve_save_dialog", { choice: action }); showSaveDialog.value = false; } catch {}
}

function getIcon(name: string): string {
  const lower = name.toLowerCase();
  if (lower.endsWith(".doc") || lower.endsWith(".docx")) return "📝";
  if (lower.endsWith(".xls") || lower.endsWith(".xlsx")) return "📊";
  if (lower.endsWith(".ppt") || lower.endsWith(".pptx")) return "📽️";
  return "📄";
}

function onClose() {
  emit("close");
  if (isEmbedded.value) closeEmbedded();
  isEmbedded.value = false;
  embeddedInfo.value = null;
}
</script>

<template>
  <div v-if="visible" class="desktop-panel" :class="{ collapsed }" :style="{ width: collapsed ? '48px' : panelWidth + 'px' }">
    <!-- Resize handle (left edge) -->
    <div class="panel-resize-handle" @mousedown.prevent="startPanelResize"></div>

    <!-- Title bar -->
    <div class="panel-titlebar" @click="collapsed = !collapsed">
      <span class="pt-icon">📎</span>
      <span class="pt-text">Office</span>
      <div class="pt-actions">
        <button class="pt-btn close" @click.stop="onClose" title="关闭面板">✕</button>
      </div>
    </div>

    <div v-if="!collapsed" class="panel-body">
      <!-- Save dialog -->
      <div v-if="showSaveDialog" class="save-bar">
        <span>💾 是否保存更改？</span>
        <div class="save-bar-actions">
          <button class="sb-btn save" @click="resolveSave(0)">保存</button>
          <button class="sb-btn discard" @click="resolveSave(1)">不保存</button>
          <button class="sb-btn cancel" @click="resolveSave(2)">取消</button>
        </div>
      </div>

      <!-- Loading / Error -->
      <div v-if="embedLoading" class="status-bar loading">⏳ 正在启动 Office...</div>
      <div v-if="embedError" class="status-bar error">❌ {{ embedError }}</div>

      <!-- Embedded content area (Office window fills here) -->
      <div v-if="isEmbedded" class="embed-area">
        <div class="embed-info-row">
          <span class="eic-icon">{{ getIcon(embeddedInfo?.name || '') }}</span>
          <div class="eic-details">
            <div class="eic-name">{{ embeddedInfo?.name }}</div>
            <div class="eic-status">● 已嵌入</div>
          </div>
          <button class="eic-focus-btn" @click="focusEmbedded">🎯</button>
        </div>
      </div>

      <!-- Collapsed state when not embedded -->
      <div v-if="!isEmbedded && !embedLoading" class="empty-area">
        <div class="empty-icon">📄</div>
        <p class="empty-text">选择一个 Office 文档打开</p>
        <p class="empty-hint">从聊天窗口点击 📎 Office 按钮</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.desktop-panel {
  height: 100vh;
  background: var(--bg-sidebar);
  border-left: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  overflow: hidden;
  position: relative;
}

/* ── Resize Handle ──────────────────────────── */
.panel-resize-handle {
  position: absolute;
  left: -3px;
  top: 0;
  bottom: 0;
  width: 6px;
  z-index: 100;
  cursor: col-resize;
  transition: background 0.12s;
}
.panel-resize-handle:hover,
.panel-resize-handle:active {
  background: var(--accent);
  opacity: 0.35;
}

/* ── Title Bar ──────────────────────────────── */
.panel-titlebar {
  height: 44px;
  min-height: 44px;
  padding: 0 12px;
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  user-select: none;
  flex-shrink: 0;
}
.pt-icon { font-size: 15px; }
.pt-text { font-size: 13px; font-weight: 600; color: var(--text-secondary); flex: 1; }
.pt-actions { display: flex; gap: 4px; }
.pt-btn {
  width: 26px; height: 26px; border: none; border-radius: 5px;
  background: transparent; cursor: pointer; font-size: 13px;
  display: flex; align-items: center; justify-content: center;
  color: var(--text-muted); transition: all 0.1s;
}
.pt-btn.close:hover { background: rgba(239,68,68,0.2); color: #ef4444; }

/* ── Body ───────────────────────────────────── */
.panel-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* ── Status Bars ────────────────────────────── */
.status-bar {
  padding: 8px 12px;
  font-size: 12px;
  flex-shrink: 0;
}
.status-bar.loading { background: var(--accent-bg); color: var(--accent); }
.status-bar.error { background: var(--danger-bg); color: var(--danger); white-space: pre-wrap; word-break: break-word; }

/* ── Save Bar ───────────────────────────────── */
.save-bar {
  background: rgba(255,193,7,0.08);
  border-bottom: 1px solid rgba(255,193,7,0.2);
  padding: 8px 12px;
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  font-size: 12px; color: var(--text-primary); flex-shrink: 0;
}
.save-bar-actions { display: flex; gap: 4px; }
.sb-btn {
  padding: 3px 10px; border: 1px solid var(--border); border-radius: 4px;
  font-size: 11px; cursor: pointer; background: var(--bg-input);
  color: var(--text-secondary); transition: all 0.1s;
}
.sb-btn.save { border-color: var(--accent); color: var(--accent); }
.sb-btn.discard { border-color: transparent; color: #ef4444; }
.sb-btn.cancel { border-color: var(--border); color: var(--text-muted); }
.sb-btn:hover { opacity: 0.85; }

/* ── Embed Info ─────────────────────────────── */
.embed-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: var(--bg-app);
  position: relative;
}
.embed-info-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: var(--bg-card);
  border-bottom: 1px solid var(--border);
  flex-shrink: 0;
}
.eic-icon { font-size: 18px; flex-shrink: 0; }
.eic-details { flex: 1; min-width: 0; }
.eic-name { font-size: 12px; font-weight: 600; color: var(--text-primary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.eic-status { font-size: 10px; color: #2ecc71; margin-top: 1px; }
.eic-focus-btn {
  width: 28px; height: 28px; border: 1px solid var(--border); border-radius: 6px;
  background: var(--bg-input); cursor: pointer; font-size: 14px;
  display: flex; align-items: center; justify-content: center;
  transition: all 0.1s;
}
.eic-focus-btn:hover { background: var(--bg-card-hover); }

/* ── Empty State ────────────────────────────── */
.empty-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 24px 16px;
  text-align: center;
}
.empty-icon { font-size: 40px; margin-bottom: 12px; opacity: 0.4; }
.empty-text { font-size: 13px; color: var(--text-secondary); line-height: 1.6; margin-bottom: 6px; }
.empty-hint { font-size: 11px; color: var(--text-muted); }
</style>
