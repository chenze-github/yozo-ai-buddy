import { ref, reactive } from "vue";
import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";

// ---------- Types ----------

export interface LocalModel {
  id: string;
  name: string;
  path: string;
  size_mb: number;
  downloaded: boolean;
  url: string;
}

export interface DownloadProgress {
  model_id: string;
  downloaded: number;
  total: number;
  speed: string;
}

export interface ServerStatus {
  running: boolean;
  model: string;
  port: number;
  pid: number;
}

// ---------- State ----------

const modelsDir = ref<string>("");
const models = ref<LocalModel[]>([]);
const downloading = ref<Set<string>>(new Set());
const downloadProgress = reactive<Record<string, DownloadProgress>>({});
const serverStatus = ref<ServerStatus>({ running: false, model: "", port: 0, pid: 0 });
const llamacppExePath = ref<string>("");
const selectedPort = ref<number>(8080);
const lastError = ref<string>("");

// ---------- Composable ----------

export function useLocalLLM() {
  async function init() {
    // Determine models directory
    const ws = localStorage.getItem("workspace") || "C:";
    modelsDir.value = `${ws}\\models`;

    // Set up progress listener
    await listen<DownloadProgress>("model-download-progress", (e) => {
      downloadProgress[e.payload.model_id] = e.payload;
    });

    // Set up server status listener
    await listen<ServerStatus>("llamacpp-status", (e) => {
      serverStatus.value = e.payload;
    });

    // Load saved llama-server path
    const saved = localStorage.getItem("llamacpp_exe_path");
    if (saved) llamacppExePath.value = saved;

    // Refresh models
    await refreshModels();
  }

  async function refreshModels() {
    if (!modelsDir.value) return;
    try {
      models.value = await invoke<LocalModel[]>("list_local_models", {
        modelsDir: modelsDir.value,
      });
    } catch (e: any) {
      lastError.value = `刷新模型列表失败: ${e}`;
    }
  }

  async function downloadModel(modelId: string, url: string) {
    if (!modelsDir.value || downloading.value.has(modelId)) return;

    downloading.value.add(modelId);
    lastError.value = "";

    try {
      const path = await invoke<string>("download_model", {
        url,
        destDir: modelsDir.value,
        modelId,
      });
      await refreshModels();
      return path;
    } catch (e: any) {
      lastError.value = `下载失败 (${modelId}): ${e}`;
      throw e;
    } finally {
      downloading.value.delete(modelId);
    }
  }

  async function startServer(modelPath: string) {
    lastError.value = "";
    if (!llamacppExePath.value) {
      lastError.value = "请先设置 llama-server.exe 路径";
      return;
    }

    try {
      const result = await invoke<string>("start_llamacpp_server", {
        exePath: llamacppExePath.value,
        modelPath,
        port: selectedPort.value,
      });
      // Auto-create LLM config for local server
      saveLlmConfigForLocal(modelPath);
      return result;
    } catch (e: any) {
      lastError.value = `启动失败: ${e}`;
      throw e;
    }
  }

  async function stopServer() {
    try {
      const result = await invoke<string>("stop_llamacpp_server");
      return result;
    } catch (e: any) {
      lastError.value = `停止失败: ${e}`;
      throw e;
    }
  }

  async function checkExe(path: string): Promise<boolean> {
    try {
      const ok = await invoke<boolean>("check_llamacpp_exe", { path });
      return ok;
    } catch {
      return false;
    }
  }

  function saveLlmConfigForLocal(modelPath: string) {
    const modelName = modelPath.split("\\").pop()?.replace(".gguf", "") || "local-model";
    const configs = JSON.parse(localStorage.getItem("llm_configs") || "[]");
    const existingIdx = configs.findIndex((c: any) => c.endpoint?.includes("127.0.0.1"));

    const localConfig = {
      id: `local-${Date.now()}`,
      name: `本地 AI (${modelName})`,
      endpoint: `http://127.0.0.1:${selectedPort.value}/v1`,
      api_key: "",  // no key needed for local
      model: modelName,
      backend_type: "llamacpp",
    };

    if (existingIdx >= 0) {
      // Update existing config
      configs[existingIdx] = { ...configs[existingIdx], ...localConfig };
    } else {
      configs.push(localConfig);
    }

    localStorage.setItem("llm_configs", JSON.stringify(configs));
    // Auto-activate the local config
    localStorage.setItem("active_config_id", localConfig.id);
  }

  function setExePath(path: string) {
    llamacppExePath.value = path;
    localStorage.setItem("llamacpp_exe_path", path);
  }

  function getProgress(modelId: string): DownloadProgress | undefined {
    return downloadProgress[modelId];
  }

  function isDownloading(modelId: string): boolean {
    return downloading.value.has(modelId);
  }

  // ----- Suggested download models (presets from Rust) -----

  function getPresetModels(): LocalModel[] {
    return models.value.filter((m) => m.url);
  }

  function getCustomModels(): LocalModel[] {
    return models.value.filter((m) => !m.url && m.downloaded);
  }

  return {
    modelsDir,
    models,
    downloading,
    downloadProgress,
    serverStatus,
    llamacppExePath,
    selectedPort,
    lastError,
    init,
    refreshModels,
    downloadModel,
    startServer,
    stopServer,
    checkExe,
    setExePath,
    getProgress,
    isDownloading,
    getPresetModels,
    getCustomModels,
    saveLlmConfigForLocal,
  };
}
