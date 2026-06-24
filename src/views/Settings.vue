<script setup lang="ts">
import { ref, onMounted } from "vue";
import { invoke } from "@tauri-apps/api/core";
import { useTheme } from "@/composables/useTheme";
import { useSkills } from "@/composables/useSkills";
import { useMcp } from "@/composables/useMcp";
import { useLocalLLM } from "@/composables/useLocalLLM";

// ---------- Theme ----------
const { currentTheme, setTheme } = useTheme();

const themeOptions = [
  { value: "system", label: "🌓 跟随系统" },
  { value: "dark", label: "🌙 深色" },
  { value: "light", label: "☀️ 浅色" },
];

// ---------- Skills ----------
const { skills: skillList, toggle: toggleSkill, init: initSkills } = useSkills();
const mcp = useMcp();
const localLLM = useLocalLLM();

// ---------- MCP State ----------
const showMcpHelp = ref(false);
const editingMcpId = ref<string | null>(null);

// ---------- Types ----------
interface LlmConfig {
  id: string;
  name: string;
  endpoint: string;
  api_key: string;
  model: string;
}

// ---------- State ----------
const configs = ref<LlmConfig[]>([]);
const activeId = ref("");
const saved = ref(false);

// Modal: add / edit
const showModal = ref(false);
const editingId = ref<string | null>(null);
const editName = ref("");
const editEndpoint = ref("https://api.openai.com/v1");
const editApiKey = ref("");
const editModel = ref("");

// Backend presets
const BACKEND_PRESETS = {
  openai: { label: "OpenAI", endpoint: "https://api.openai.com/v1", needKey: true, hint: "sk-..." },
  ollama: { label: "Ollama", endpoint: "http://localhost:11434/v1", needKey: false, hint: "可选，留空即可" },
  llamacpp: { label: "Llama.cpp", endpoint: "http://localhost:8080/v1", needKey: false, hint: "可选，留空即可" },
  custom: { label: "自定义", endpoint: "", needKey: true, hint: "API Key" },
};
const editBackend = ref("openai");

function onBackendChange() {
  const preset = BACKEND_PRESETS[editBackend.value as keyof typeof BACKEND_PRESETS];
  if (preset && editBackend.value !== "custom") {
    editEndpoint.value = preset.endpoint;
  }
}

function detectBackend(endpoint: string): string {
  if (endpoint.includes("api.openai.com")) return "openai";
  if (endpoint.includes("localhost:11434")) return "ollama";
  if (endpoint.includes("localhost:8080")) return "llamacpp";
  return "custom";
}

// ---------- MCP ----------
const mcpForm = ref({ id: "", name: "", command: "", argsStr: "" });
const showMcpHelp = ref(false);
const editingMcpId = ref<string | null>(null);

/** Check if MCP server is connected (has tools) */
function isServerConnected(sid: string): boolean {
  return mcp.allTools.value.some(([serverId]) => serverId === sid);
}

/** Get number of tools for a server */
function getServerToolCount(sid: string): number {
  return mcp.allTools.value.filter(([serverId]) => serverId === sid).length;
}

/** Start editing a MCP server */
function editMcpServer(srv: any) {
  editingMcpId.value = srv.id;
  mcpForm.value = {
    id: srv.id,
    name: srv.name,
    command: srv.command,
    argsStr: srv.args.join(' ')
  };
}

/** Remove MCP server */
async function removeMcpServer(id: string) {
  if (!confirm(`确定要删除 MCP 服务器吗？`)) return;
  await mcp.removeServer(id);
  mcp.refreshServers();
  mcp.refreshTools();
}

/** Save MCP server (add or update) */
async function saveMcpServer() {
  const f = mcpForm.value;
  if (!f.id || !f.name || !f.command) return;
  
  const args = f.argsStr.split(/[ ,]+/).filter(Boolean);
  
  if (editingMcpId.value) {
    // Update: remove old and add new
    await mcp.removeServer(editingMcpId.value);
    await mcp.addServer(f.id, f.name, f.command, args);
    editingMcpId.value = null;
  } else {
    // Add new
    const result = await mcp.addServer(f.id, f.name, f.command, args);
    if (!result.success) {
      alert(`添加失败: ${result.message}`);
      return;
    }
  }
  
  mcpForm.value = { id: "", name: "", command: "", argsStr: "" };
  mcp.refreshServers();
  mcp.refreshTools();
}

/** Cancel editing */
function cancelEditMcp() {
  editingMcpId.value = null;
  mcpForm.value = { id: "", name: "", command: "", argsStr: "" };
}

// Model list fetching
const showModelPicker = ref(false);
const availableModels = ref<string[]>([]);
const loadingModels = ref(false);
const modelFetchError = ref("");

let idCounter = 1;

// ---------- Init ----------
onMounted(() => {
  loadConfigs();
  initSkills();
  mcp.refreshServers();
  mcp.refreshTools();
  localLLM.init();
});

function loadConfigs() {
  // Try new format first
  const raw = localStorage.getItem("llm_configs");
  if (raw) {
    try {
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed) && parsed.length > 0) {
        configs.value = parsed;
        activeId.value = localStorage.getItem("active_config_id") || parsed[0].id;
        return;
      }
    } catch { /* fall through */ }
  }

  // Fallback: migrate old single config
  const oldRaw = localStorage.getItem("llm_config");
  if (oldRaw) {
    try {
      const old = JSON.parse(oldRaw);
      const c: LlmConfig = {
        id: "config_1",
        name: old.model || "默认配置",
        endpoint: old.endpoint || "https://api.openai.com/v1",
        api_key: old.api_key || "",
        model: old.model || "gpt-4o",
      };
      configs.value = [c];
      activeId.value = "config_1";
      saveConfigs();
    } catch { /* ignore */ }
  }

  if (configs.value.length === 0) {
    // Default empty
    configs.value = [];
    activeId.value = "";
  }
}

function saveConfigs() {
  localStorage.setItem("llm_configs", JSON.stringify(configs.value));
  if (activeId.value) {
    localStorage.setItem("active_config_id", activeId.value);
  }
  saved.value = true;
  setTimeout(() => (saved.value = false), 2000);
}

// ---------- CRUD ----------
function openAdd() {
  editingId.value = null;
  editName.value = "";
  editEndpoint.value = "https://api.openai.com/v1";
  editApiKey.value = "";
  editModel.value = "";
  editBackend.value = "openai";
  showModal.value = true;
}

function openEdit(id: string) {
  const c = configs.value.find((x) => x.id === id);
  if (!c) return;
  editingId.value = id;
  editName.value = c.name;
  editEndpoint.value = c.endpoint;
  editApiKey.value = c.api_key;
  editModel.value = c.model;
  editBackend.value = detectBackend(c.endpoint);
  showModal.value = true;
}

function saveEdit() {
  if (!editName.value.trim()) return;

  if (editingId.value) {
    // Update existing
    const c = configs.value.find((x) => x.id === editingId.value);
    if (c) {
      c.name = editName.value.trim();
      c.endpoint = editEndpoint.value;
      c.api_key = editApiKey.value;
      c.model = editModel.value || editModel.value;
    }
  } else {
    // Add new
    const newId = "config_" + (++idCounter);
    configs.value.push({
      id: newId,
      name: editName.value.trim(),
      endpoint: editEndpoint.value,
      api_key: editApiKey.value,
      model: editModel.value,
    });
    if (!activeId.value) activeId.value = newId;
  }

  showModal.value = false;
  saveConfigs();
}

function deleteConfig(id: string) {
  configs.value = configs.value.filter((c) => c.id !== id);
  if (activeId.value === id) {
    activeId.value = configs.value[0]?.id || "";
  }
  saveConfigs();
}

function setActive(id: string) {
  activeId.value = id;
  saveConfigs();
}

// ---------- Fetch Models ----------
async function openModelPicker() {
  // Use current edit values
  if (!editEndpoint.value || !editApiKey.value) {
    modelFetchError.value = "请先填写 API 地址 和 API Key";
    return;
  }

  showModelPicker.value = true;
  availableModels.value = [];
  loadingModels.value = true;
  modelFetchError.value = "";

  try {
    const models = await invoke<string[]>("list_models", {
      endpoint: editEndpoint.value,
      apiKey: editApiKey.value,
    });
    // Filter: exclude non-chat models
    availableModels.value = models.filter(
      (m: string) =>
        !m.includes("embedding") &&
        !m.includes("whisper") &&
        !m.includes("tts") &&
        !m.includes("moderation") &&
        !m.includes("davinci") &&
        !m.includes("curie") &&
        !m.includes("babbage") &&
        !m.includes("ada-") &&
        !m.includes("instruct")
    );
  } catch (e) {
    modelFetchError.value = e instanceof Error ? e.message : String(e);
  } finally {
    loadingModels.value = false;
  }
}

function selectModel(m: string) {
  editModel.value = m;
  showModelPicker.value = false;
}

function closeModelPicker() {
  showModelPicker.value = false;
}

// ---------- Local LLM helpers ----------
async function browseLlamacppExe() {
  try {
    const { open } = await import("@tauri-apps/plugin-dialog");
    const s = await open({
      multiple: false,
      filters: [{ name: "可执行文件", extensions: ["exe"] }],
    });
    if (s) {
      localLLM.setExePath(s as string);
    }
  } catch (e) {
    // Fallback: manual input
  }
}

async function validateLlamacppExe() {
  if (!localLLM.llamacppExePath.value) {
    localLLM.lastError.value = "请先输入 llama-server.exe 路径";
    return;
  }
  const ok = await localLLM.checkExe(localLLM.llamacppExePath.value);
  if (ok) {
    localLLM.lastError.value = "";
    alert("✅ 可执行文件有效");
  } else {
    localLLM.lastError.value = "❌ 文件不存在或不是有效可执行文件";
  }
}

async function startDownload(model: any) {
  if (!model.url) return;
  try {
    await localLLM.downloadModel(model.id, model.url);
  } catch {
    // Error already set in composable
  }
}

async function startLocalServer(model: any) {
  if (!model.path) {
    localLLM.lastError.value = "模型路径为空";
    return;
  }
  if (!localLLM.llamacppExePath.value) {
    localLLM.lastError.value = "请先设置 llama-server.exe 路径";
    return;
  }
  try {
    await localLLM.startServer(model.path);
  } catch {
    // Error set in composable
  }
}

async function stopLocalServer() {
  try {
    await localLLM.stopServer();
  } catch {
    // Error set in composable
  }
}

function getProgressPercent(modelId: string): number {
  const p = localLLM.getProgress(modelId);
  if (!p || p.total === 0) return 0;
  return Math.round((p.downloaded / p.total) * 100);
}

function getProgressText(modelId: string): string {
  const p = localLLM.getProgress(modelId);
  if (!p) return "";
  const pct = getProgressPercent(modelId);
  return `${pct}% (${(p.downloaded / 1024 / 1024).toFixed(1)} MB / ${(p.total / 1024 / 1024).toFixed(1)} MB) ${p.speed}`;
}

// ---------- Helpers ----------
function activeConfig(): LlmConfig | undefined {
  return configs.value.find((c) => c.id === activeId.value);
}
</script>

<template>
  <div class="settings-page">
    <h2>设置</h2>

    <!-- LLM Configs Section -->
    <div class="section">
      <div class="section-header">
        <h3>🤖 模型配置</h3>
        <button class="btn-sm btn-add" @click="openAdd">+ 添加模型</button>
      </div>
      <p class="desc">可配置多个 AI 后端（OpenAI / Ollama / 通义千问 / DeepSeek 等），通过聊天页工具栏切换</p>

      <!-- Config List -->
      <div v-if="configs.length === 0" class="empty-state">
        暂无配置，点击上方「+ 添加模型」开始
      </div>

      <div v-for="c in configs" :key="c.id" :class="['config-card', { active: c.id === activeId }]">
        <div class="card-left">
          <div class="card-radio" @click="setActive(c.id)" :title="c.id === activeId ? '当前使用中' : '点击激活'">
            <div v-if="c.id === activeId" class="radio-dot active"></div>
            <div v-else class="radio-dot"></div>
          </div>
          <div class="card-info" @click="openEdit(c.id)">
            <div class="card-name">{{ c.name }}</div>
            <div class="card-model">{{ c.model }} <span class="card-endpoint">— {{ c.endpoint }}</span></div>
          </div>
        </div>
        <button class="btn-icon" @click="deleteConfig(c.id)" title="删除">✕</button>
      </div>

      <!-- Active summary -->
      <div v-if="activeConfig()" class="active-summary">
        ✅ 当前活动模型: <strong>{{ activeConfig()!.name }}</strong> — {{ activeConfig()!.model }}
        <br><span class="active-hint">可在聊天页顶部 🧠 下拉切换</span>
      </div>
    </div>


    <!-- Theme -->
    <div class="section">
      <h3>🎨 界面主题</h3>
      <p class="desc">选择你喜欢的界面配色方案</p>
      <div class="theme-options">
        <button
          v-for="opt in themeOptions"
          :key="opt.value"
          :class="['theme-btn', { active: currentTheme === opt.value }]"
          @click="setTheme(opt.value as 'light' | 'dark' | 'system')"
        >
          {{ opt.label }}
        </button>
      </div>
    </div>


    <!-- Skills -->
    <div class="section">
      <div class="section-header">
        <h3>🧩 技能管理</h3>
        <span class="badge">{{ skillList.filter(s => s.enabled).length }}/{{ skillList.length }} 已启用</span>
      </div>
      <p class="desc">管理 AI 助手可使用的功能模块。关闭可禁用对应能力。</p>
      <div class="skill-list">
        <div
          v-for="skill in skillList"
          :key="skill.id"
          :class="['skill-item', { disabled: !skill.enabled }]"
        >
          <div class="skill-left">
            <span class="skill-icon">{{ skill.icon }}</span>
            <div class="skill-info">
              <div class="skill-name">
                {{ skill.name }}
                <span v-if="skill.builtin" class="skill-badge">built-in</span>
              </div>
              <div class="skill-desc">{{ skill.description }}</div>
            </div>
          </div>
          <label class="switch" @click.prevent="toggleSkill(skill.id)">
            <input type="checkbox" :checked="skill.enabled" />
            <span class="slider"></span>
          </label>
        </div>
      </div>
    </div>

    <!-- MCP 服务器 -->
    <div class="section">
      <div class="section-header">
        <h3>🔌 MCP 外部工具</h3>
        <button class="btn-sm btn-add" @click="showMcpHelp = !showMcpHelp">❓ 帮助</button>
      </div>
      <p class="desc">
        连接 MCP（Model Context Protocol）服务器，将外部工具注入 AI 提示。
        MCP 服务器允许 AI 访问文件系统、数据库、API 等外部资源。
      </p>
      
      <!-- Help text -->
      <div v-if="showMcpHelp" class="mcp-help">
        <p><strong>什么是 MCP？</strong></p>
        <p>MCP（Model Context Protocol）是一个开放协议，允许 AI 模型调用外部工具和服务。</p>
        <p><strong>如何使用：</strong></p>
        <ol>
          <li>在下方添加 MCP 服务器（输入名称、命令和参数）</li>
          <li>点击「添加并连接」按钮</li>
          <li>连接成功后，AI 将能够调用该服务器提供的工具</li>
        </ol>
        <p><strong>示例：</strong></p>
        <code>npx @modelcontextprotocol/server-filesystem .</code> - 提供文件系统访问<br>
        <code>python server.py</code> - 运行自定义 Python MCP 服务器
      </div>

      <!-- MCP server list -->
      <div v-if="mcp.servers.value.length === 0" class="empty-state">
        暂无 MCP 服务器。添加后，AI 将能够调用外部工具。
      </div>

      <div v-for="srv in mcp.servers.value" :key="srv.id" :class="['mcp-server-item', { 'mcp-server-active': isServerConnected(srv.id) }]">
        <div class="mcp-server-left">
          <div :class="['mcp-server-status', { connected: isServerConnected(srv.id) }]">
            {{ isServerConnected(srv.id) ? '●' : '○' }}
          </div>
          <div class="mcp-server-info">
            <div class="mcp-server-name">{{ srv.name }}</div>
            <div class="mcp-server-id">ID: {{ srv.id }}</div>
            <div class="mcp-server-command"><code>{{ srv.command }} {{ srv.args.join(' ') }}</code></div>
            <div v-if="isServerConnected(srv.id)" class="mcp-server-tools">
              已注册工具: {{ getServerToolCount(srv.id) }} 个
            </div>
          </div>
        </div>
        <div class="mcp-server-actions">
          <button class="btn-sm btn-edit" @click="editMcpServer(srv)" title="编辑">✏️</button>
          <button class="btn-sm btn-remove" @click="removeMcpServer(srv.id)" title="删除">✕</button>
        </div>
      </div>

      <!-- Add/Edit server form -->
      <div class="mcp-add-form">
        <h4>{{ editingMcpId ? '编辑 MCP 服务器' : '添加 MCP 服务器' }}</h4>
        <div class="form-row">
          <input v-model="mcpForm.name" placeholder="名称 (如 Filesystem)" class="input-sm" />
          <input v-model="mcpForm.id" placeholder="ID (如 my-fs)" class="input-sm" :disabled="!!editingMcpId" />
        </div>
        <div class="form-row">
          <input v-model="mcpForm.command" placeholder="命令 (如 npx 或 python)" class="input-sm cmd-input" />
          <input v-model="mcpForm.argsStr" placeholder="参数 (空格或逗号分隔)" class="input-sm cmd-args" />
        </div>
        <div class="form-row">
          <button class="btn-sm btn-add" @click="saveMcpServer" :disabled="mcp.loading.value || !mcpForm.name || !mcpForm.command">
            {{ mcp.loading.value ? '连接中...' : (editingMcpId ? '保存修改' : '添加并连接') }}
          </button>
          <button v-if="editingMcpId" class="btn-sm btn-secondary" @click="cancelEditMcp">取消编辑</button>
        </div>
      </div>

      <!-- MCP tools list -->
      <div v-if="mcp.allTools.value.length > 0" class="mcp-tools-section">
        <div class="sub-label">已注册工具 ({{ mcp.allTools.value.length }})</div>
        <div v-for="[sid, tool] in mcp.allTools.value" :key="sid + '-' + tool.name" class="mcp-tool-item">
          <div class="mcp-tool-name">{{ tool.name }} <span class="mcp-tool-server">[{{ sid }}]</span></div>
          <div class="mcp-tool-desc">{{ tool.description }}</div>
          <div v-if="tool.input_schema?.properties" class="mcp-tool-params">
            参数: {{ Object.keys(tool.input_schema.properties).join(', ') }}
          </div>
        </div>
      </div>
    </div>

    <!-- Local LLM -->
    <div class="section">
      <div class="section-header">
        <h3>🤖 本地 AI（Llama.cpp）</h3>
        <span v-if="localLLM.serverStatus.value.running" class="badge badge-running">● 运行中</span>
        <span v-else class="badge badge-stopped">○ 未启动</span>
      </div>
      <p class="desc">下载模型后启动本地 Llama.cpp 服务，无需 API Key，实现离线 AI 能力。</p>

      <!-- Llama-server Executable -->
      <div class="sub-section">
        <div class="sub-label">Llama-server 路径</div>
        <div class="key-row">
          <input v-model="localLLM.llamacppExePath.value" type="text" placeholder="如: D:\llama.cpp\llama-server.exe" class="key-input" />
          <button class="btn-sm btn-browse" @click="browseLlamacppExe">浏览</button>
          <button class="btn-sm btn-fetch" @click="validateLlamacppExe">验证</button>
        </div>
      </div>

      <!-- Port -->
      <div class="sub-section">
        <div class="sub-label">服务端口</div>
        <input v-model.number="localLLM.selectedPort.value" type="number" min="1024" max="65535" class="input-sm" />
      </div>

      <!-- Available Models -->
      <div class="sub-section">
        <div class="sub-label">
          已下载模型
          <button class="btn-sm btn-fetch" @click="localLLM.refreshModels()" style="margin-left:8px">刷新</button>
        </div>

        <div v-if="localLLM.models.value.length === 0" class="empty-state" style="margin-top:8px">
          暂无模型。选择一个预设模型下载，或将 .gguf 文件放入 <code>{{ localLLM.modelsDir.value }}</code>
        </div>

        <div v-for="model in localLLM.getPresetModels()" :key="model.id" class="model-item">
          <div class="model-item-left">
            <div class="model-item-name">
              {{ model.name }}
              <span v-if="model.downloaded" class="model-badge-done">已下载</span>
              <span v-if="localLLM.isDownloading(model.id)" class="model-badge-progress">下载中...</span>
            </div>
            <div v-if="model.downloaded" class="model-item-meta">
              {{ model.path.split('\\').pop() }} — {{ (model.size_mb / 1024).toFixed(1) }} GB
            </div>
            <div v-if="localLLM.isDownloading(model.id)" class="download-progress">
              <div class="progress-bar">
                <div
                  class="progress-fill"
                  :style="{ width: getProgressPercent(model.id) + '%' }"
                ></div>
              </div>
              <span class="progress-text">{{ getProgressText(model.id) }}</span>
            </div>
          </div>
          <div class="model-item-actions">
            <button
              v-if="!model.downloaded"
              class="btn-sm btn-add"
              @click="startDownload(model)"
              :disabled="localLLM.isDownloading(model.id)"
            >
              {{ localLLM.isDownloading(model.id) ? '下载中...' : '下载' }}
            </button>
            <button
              v-if="model.downloaded && model.path"
              class="btn-sm btn-fetch"
              @click="startLocalServer(model)"
              :disabled="localLLM.serverStatus.value.running"
            >
              启动服务
            </button>
          </div>
        </div>

        <!-- Custom downloaded models (non-preset) -->
        <div v-if="localLLM.getCustomModels().length > 0" style="margin-top:12px">
          <div class="sub-label" style="margin-bottom:8px">其他模型</div>
          <div v-for="model in localLLM.getCustomModels()" :key="model.id" class="model-item">
            <div class="model-item-left">
              <div class="model-item-name">{{ model.name }}</div>
              <div class="model-item-meta">
                {{ model.path.split('\\').pop() }} — {{ (model.size_mb / 1024).toFixed(1) }} GB
              </div>
            </div>
            <div class="model-item-actions">
              <button
                class="btn-sm btn-fetch"
                @click="startLocalServer(model)"
                :disabled="localLLM.serverStatus.value.running"
              >
                启动服务
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- Server Control -->
      <div v-if="localLLM.serverStatus.value.running" class="server-running">
        <div class="server-info">
          ● 服务运行中 (PID: {{ localLLM.serverStatus.value.pid }}, 端口: {{ localLLM.serverStatus.value.port }})
        </div>
        <button class="btn-sm" style="background:var(--danger);color:#fff" @click="stopLocalServer">
          停止服务
        </button>
      </div>

      <!-- Error -->
      <div v-if="localLLM.lastError.value" class="llm-error">
        ❌ {{ localLLM.lastError.value }}
      </div>
    </div>


    <!-- Local Commands -->
    <div class="section">
      <h3>📋 本地命令参考</h3>
      <p class="desc">无需 API Key 即可使用的桌面操控指令</p>
      <div class="cmd-list">
        <div class="cmd-item"><code>打开 Chrome</code> — 启动应用</div>
        <div class="cmd-item"><code>截图</code> — 屏幕截图</div>
        <div class="cmd-item"><code>列表文件 C:\</code> — 浏览目录</div>
        <div class="cmd-item"><code>窗口 或 窗口列表</code> — 查看打开窗口</div>
        <div class="cmd-item"><code>点击 100 200</code> — 鼠标点击坐标</div>
        <div class="cmd-item"><code>鼠标位置</code> — 获取光标坐标</div>
      </div>
    </div>


    <!-- Add / Edit Modal -->
    <Teleport to="body">
      <div v-if="showModal" class="modal-overlay" @click.self="showModal = false">
        <div class="modal-card">
          <h3>{{ editingId ? '编辑' : '添加' }}模型配置</h3>

          <div class="field">
            <label>名称</label>
            <input v-model="editName" type="text" placeholder="如: OpenAI / Ollama / 通义千问" />
          </div>

          <div class="field">
            <label>后端类型</label>
            <div class="backend-tabs">
              <button
                v-for="(preset, key) in BACKEND_PRESETS"
                :key="key"
                :class="['backend-tab', { active: editBackend === key }]"
                @click="editBackend = key as string; onBackendChange()"
              >
                {{ preset.label }}
              </button>
            </div>
          </div>

          <div class="field">
            <label>API 地址</label>
            <input v-model="editEndpoint" type="text" placeholder="https://api.openai.com/v1" />
          </div>

          <div class="field">
            <label>API Key <span v-if="!BACKEND_PRESETS[editBackend as keyof typeof BACKEND_PRESETS]?.needKey" class="optional-hint">（可选）</span></label>
            <div class="key-row">
              <input
                v-model="editApiKey"
                :type="BACKEND_PRESETS[editBackend as keyof typeof BACKEND_PRESETS]?.needKey ? 'password' : 'text'"
                :placeholder="BACKEND_PRESETS[editBackend as keyof typeof BACKEND_PRESETS]?.hint || 'sk-...'"
                class="key-input"
              />
              <button class="btn-sm btn-fetch" @click="openModelPicker" :disabled="!editEndpoint || (!editApiKey && BACKEND_PRESETS[editBackend as keyof typeof BACKEND_PRESETS]?.needKey)">
                获取模型
              </button>
            </div>
          </div>

          <div class="field">
            <label>模型</label>
            <div class="key-row">
              <input v-model="editModel" type="text" placeholder="gpt-4o / qwen-plus / deepseek-chat" class="key-input" />
              <button class="btn-sm btn-browse" @click="openModelPicker" :disabled="!editEndpoint">
                📋 列表
              </button>
            </div>
          </div>

          <div class="modal-actions">
            <button class="modal-btn secondary" @click="showModal = false">取消</button>
            <button class="modal-btn primary" @click="saveEdit" :disabled="!editName.trim()">保存</button>
          </div>
        </div>
      </div>
    </Teleport>

    <!-- Model Picker Modal -->
    <Teleport to="body">
      <div v-if="showModelPicker" class="modal-overlay" @click.self="closeModelPicker">
        <div class="modal-card model-card">
          <div class="model-header">
            <h3>选择模型</h3>
            <button class="btn-icon" @click="closeModelPicker">✕</button>
          </div>
          <p class="desc">来自 {{ editEndpoint }}</p>

          <div v-if="loadingModels" class="model-status">
            <span class="spinner"></span> 加载模型中...
          </div>
          <div v-else-if="modelFetchError" class="model-status error">
            ❌ {{ modelFetchError }}
            <button class="btn-sm btn-retry" @click="openModelPicker">重试</button>
          </div>
          <div v-else-if="availableModels.length === 0" class="model-status empty">
            未获取到模型列表
          </div>
          <div v-else class="model-list">
            <div
              v-for="m in availableModels"
              :key="m"
              :class="['model-option', { active: m === editModel }]"
              @click="selectModel(m)"
            >
              <span class="model-name">{{ m }}</span>
              <span v-if="m === editModel" class="model-check">✓</span>
            </div>
          </div>

          <div class="model-footer">
            <input v-model="editModel" type="text" placeholder="或手动输入模型名" class="model-footer-input" @keydown.enter="closeModelPicker" />
            <button class="modal-btn primary" @click="closeModelPicker">确认</button>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
.settings-page {
  padding: 32px;
  overflow-y: auto;
  height: 100%;
}

h2 {
  font-size: 20px;
  font-weight: 700;
  margin-bottom: 24px;
  color: var(--text-primary);
}

/* Sections */
.section {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 24px;
  margin-bottom: 20px;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 4px;
}

.section-header h3 {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 0;
}

.section h3 {
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 4px;
  color: var(--text-primary);
}

.desc {
  font-size: 13px;
  color: var(--text-muted);
  margin-bottom: 16px;
}

/* Buttons */
.btn-sm {
  padding: 6px 14px;
  border: none;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: opacity 0.15s;
  white-space: nowrap;
}
.btn-sm:hover { opacity: 0.85; }
.btn-sm:disabled { opacity: 0.4; cursor: not-allowed; }

.btn-add {
  background: linear-gradient(135deg, #4a9eff, #6c63ff);
  color: #fff;
}

.btn-fetch {
  background: rgba(74, 158, 255, 0.15);
  color: #4a9eff;
  flex-shrink: 0;
}

.btn-browse {
  background: var(--bg-input);
  color: var(--text-secondary);
  flex-shrink: 0;
}

.btn-retry {
  background: var(--bg-input);
  color: var(--accent);
  margin-left: 8px;
}

.btn-icon {
  background: none;
  border: none;
  color: var(--text-dim);
  cursor: pointer;
  font-size: 14px;
  padding: 4px 8px;
  border-radius: 4px;
  transition: all 0.15s;
}
.btn-icon:hover {
  background: var(--danger-bg);
  color: var(--danger);
}

/* Config Cards */
.empty-state {
  text-align: center;
  padding: 32px;
  color: var(--text-muted);
  font-size: 14px;
}

.config-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-radius: 10px;
  margin-bottom: 8px;
  border: 1px solid var(--border);
  background: rgba(0, 0, 0, 0.02);
  transition: all 0.15s;
  cursor: default;
}

.config-card.active {
  border-color: var(--border-accent);
  background: var(--accent-bg);
}

.card-left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
  cursor: pointer;
}

.card-radio {
  width: 20px; height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.radio-dot {
  width: 16px; height: 16px;
  border-radius: 50%;
  border: 2px solid var(--border);
  transition: all 0.15s;
}

.radio-dot.active {
  border-color: var(--accent);
  background: var(--accent);
  box-shadow: 0 0 8px rgba(74, 158, 255, 0.3);
}

.card-info { flex: 1; }

.card-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.card-model {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 2px;
}

.card-endpoint {
  color: var(--text-dim);
  font-size: 11px;
}

.active-summary {
  margin-top: 16px;
  padding: 12px 16px;
  background: var(--accent-bg);
  border-radius: 8px;
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.6;
}

.active-hint {
  font-size: 12px;
  color: var(--text-muted);
}

/* Fields */
.field {
  margin-bottom: 14px;
}

.field label {
  display: block;
  font-size: 13px;
  color: var(--text-muted);
  margin-bottom: 6px;
}

.field input {
  width: 100%;
  padding: 10px 14px;
  border: 1px solid var(--border-light);
  border-radius: 8px;
  background: var(--bg-input);
  color: var(--text-primary);
  font-size: 14px;
  outline: none;
  transition: border-color 0.2s;
}

.field input:focus {
  border-color: var(--accent);
}

.key-row {
  display: flex;
  gap: 8px;
}

.key-input {
  flex: 1;
  min-width: 0;
}

/* Modals */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: 14px;
  padding: 24px;
  width: 460px;
  max-width: 90vw;
}

.model-card {
  max-height: 80vh;
  display: flex;
  flex-direction: column;
}

.modal-card h3 {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 16px;
  color: var(--text-primary);
}

.model-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}
.model-header h3 { margin-bottom: 0; }

.modal-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
  margin-top: 8px;
}

.modal-btn {
  padding: 8px 20px;
  border: none;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: opacity 0.15s;
}
.modal-btn:disabled { opacity: 0.4; cursor: not-allowed; }

.modal-btn.primary {
  background: var(--gradient);
  color: #fff;
}

.modal-btn.secondary {
  background: var(--bg-input);
  color: var(--text-secondary);
}

/* Model List */
.model-status {
  padding: 24px;
  text-align: center;
  font-size: 13px;
  color: var(--text-muted);
}

.model-status.error { color: var(--danger); }
.model-status.empty { color: var(--text-muted); }

.spinner {
  display: inline-block;
  width: 14px; height: 14px;
  border: 2px solid rgba(255, 255, 255, 0.15);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
  vertical-align: middle;
  margin-right: 6px;
}

@keyframes spin { to { transform: rotate(360deg); } }

.model-list {
  flex: 1;
  overflow-y: auto;
  max-height: 280px;
  margin-bottom: 12px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: rgba(0, 0, 0, 0.15);
}

.model-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 9px 14px;
  font-size: 13px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: background 0.1s;
  border-bottom: 1px solid var(--border);
}

.model-option:last-child { border-bottom: none; }
.model-option:hover { background: var(--bg-card-hover); }
.model-option.active { background: var(--accent-bg); color: var(--accent); }

.model-check {
  color: var(--accent);
  font-weight: 700;
}

.model-footer {
  display: flex;
  gap: 8px;
}

.model-footer-input {
  flex: 1;
  padding: 8px 12px;
  border: 1px solid var(--border-light);
  border-radius: 8px;
  background: var(--bg-input);
  color: var(--text-primary);
  font-size: 13px;
  outline: none;
}

.model-footer-input:focus { border-color: var(--accent); }

/* Theme Options */
.theme-options {
  display: flex;
  gap: 8px;
}

.theme-btn {
  flex: 1;
  padding: 10px 16px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--bg-card);
  color: var(--text-secondary);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.theme-btn:hover {
  background: var(--bg-card-hover);
  color: var(--text-primary);
}

.theme-btn.active {
  border-color: var(--accent);
  background: var(--accent-bg);
  color: var(--accent);
  font-weight: 600;
}

/* Command list */
.cmd-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.cmd-item {
  font-size: 13px;
  color: var(--text-secondary);
}

.cmd-item code {
  background: var(--bg-code);
  padding: 2px 8px;
  border-radius: 4px;
  font-family: "Consolas", monospace;
  color: var(--accent);
  font-size: 12px;
}
/* Backend Type Tabs */
.backend-tabs {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

.backend-tab {
  padding: 6px 14px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--bg-input);
  color: var(--text-secondary);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.15s;
}

.backend-tab:hover {
  background: var(--bg-card-hover);
  color: var(--text-primary);
}

.backend-tab.active {
  border-color: var(--accent);
  background: var(--accent-bg);
  color: var(--accent);
  font-weight: 600;
}

.optional-hint {
  font-size: 11px;
  color: var(--text-muted);
  font-weight: 400;
}

/* Badge */
.badge {
  font-size: 11px;
  color: var(--text-muted);
  background: var(--bg-input);
  padding: 2px 10px;
  border-radius: 10px;
}

/* Skill List */
.skill-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.skill-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: rgba(0, 0, 0, 0.02);
  transition: all 0.15s;
}

.skill-item:hover {
  background: var(--bg-card-hover);
}

.skill-item.disabled {
  opacity: 0.5;
}

.skill-left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
  min-width: 0;
}

.skill-icon {
  font-size: 20px;
  flex-shrink: 0;
  width: 32px;
  text-align: center;
}

.skill-info {
  flex: 1;
  min-width: 0;
}

.skill-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
  display: flex;
  align-items: center;
  gap: 6px;
}

.skill-badge {
  font-size: 9px;
  color: var(--text-dim);
  background: var(--bg-input);
  padding: 1px 6px;
  border-radius: 4px;
  font-weight: 400;
}

.skill-desc {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 2px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* Toggle Switch */
.switch {
  position: relative;
  width: 36px;
  height: 20px;
  flex-shrink: 0;
  cursor: pointer;
}

.switch input {
  opacity: 0;
  width: 0;
  height: 0;
}

.slider {
  position: absolute;
  inset: 0;
  background: rgba(255, 255, 255, 0.15);
  border-radius: 20px;
  transition: all 0.2s;
}

.slider::before {
  content: "";
  position: absolute;
  width: 16px;
  height: 16px;
  left: 2px;
  bottom: 2px;
  background: #fff;
  border-radius: 50%;
  transition: all 0.2s;
}

.switch input:checked + .slider {
  background: var(--accent);
}

.switch input:checked + .slider::before {
  transform: translateX(16px);
}

/* ---- MCP ---- */
.mcp-help {
  background: var(--bg-input);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 12px 16px;
  margin-bottom: 16px;
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1.6;
}

.mcp-help p {
  margin-bottom: 8px;
}

.mcp-help ol {
  margin-left: 20px;
  margin-bottom: 12px;
}

.mcp-help li {
  margin-bottom: 4px;
}

.mcp-help code {
  background: var(--bg-code);
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 11px;
}

.mcp-server-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  margin-top: 8px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: var(--bg-card);
  transition: all 0.15s;
}

.mcp-server-item:hover {
  border-color: var(--border-accent);
}

.mcp-server-active {
  border-color: var(--accent);
  background: var(--accent-bg);
}

.mcp-server-left {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  flex: 1;
  min-width: 0;
}

.mcp-server-status {
  font-size: 12px;
  color: var(--text-dim);
  margin-top: 2px;
  flex-shrink: 0;
}

.mcp-server-status.connected {
  color: #34c759;
}

.mcp-server-info {
  flex: 1;
  min-width: 0;
}

.mcp-server-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.mcp-server-id {
  font-size: 10px;
  color: var(--text-dim);
  margin-top: 2px;
}

.mcp-server-command {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mcp-server-command code {
  font-size: 11px;
  background: var(--bg-input);
  padding: 1px 6px;
  border-radius: 3px;
}

.mcp-server-tools {
  font-size: 10px;
  color: var(--accent);
  margin-top: 4px;
  font-weight: 500;
}

.mcp-server-actions {
  display: flex;
  gap: 4px;
  flex-shrink: 0;
  margin-left: 8px;
}

.btn-edit {
  padding: 4px 8px;
  border: none;
  border-radius: 4px;
  background: var(--bg-input);
  color: var(--text-secondary);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.15s;
}

.btn-edit:hover {
  background: var(--accent-bg);
  color: var(--accent);
}

.btn-secondary {
  padding: 6px 14px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--bg-input);
  color: var(--text-secondary);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.15s;
}

.btn-secondary:hover {
  background: var(--bg-card-hover);
  color: var(--text-primary);
}

.mcp-add-form {
  margin-top: 16px;
  padding: 16px;
  background: var(--bg-input);
  border: 1px solid var(--border);
  border-radius: 8px;
}

.mcp-add-form h4 {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 12px;
}

.form-row {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}

.form-row .input-sm { flex: 1; }
.cmd-input { flex: 0 0 160px; }
.cmd-args { flex: 1; }

.mcp-tools-section {
  margin-top: 16px;
}

.mcp-tool-item {
  padding: 8px 12px;
  margin-top: 6px;
  border-radius: 6px;
  background: var(--bg-card);
  border: 1px solid var(--border-light);
}

.mcp-tool-name {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-primary);
}

.mcp-tool-server {
  font-size: 10px;
  color: var(--text-dim);
  font-weight: 400;
}

.mcp-tool-desc {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 4px;
}

.mcp-tool-params {
  font-size: 10px;
  color: var(--text-dim);
  margin-top: 4px;
  font-family: "Consolas", monospace;
}

/* ---- Local LLM ---- */
.sub-section {
  margin-bottom: 14px;
}

.sub-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 6px;
}

.input-sm {
  width: 120px;
  padding: 6px 10px;
  border: 1px solid var(--border-light);
  border-radius: 6px;
  background: var(--bg-input);
  color: var(--text-primary);
  font-size: 13px;
  outline: none;
}
.input-sm:focus { border-color: var(--accent); }

.model-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  margin-top: 6px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: var(--bg-card);
  transition: all 0.15s;
}
.model-item:hover { border-color: var(--accent); }

.model-item-left {
  flex: 1;
  min-width: 0;
}

.model-item-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
  display: flex;
  align-items: center;
  gap: 6px;
}

.model-item-meta {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 2px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.model-item-actions {
  flex-shrink: 0;
  margin-left: 12px;
}

.model-badge-done {
  font-size: 9px;
  background: rgba(52, 199, 89, 0.15);
  color: #34c759;
  padding: 1px 8px;
  border-radius: 6px;
  font-weight: 500;
}

.model-badge-progress {
  font-size: 9px;
  background: rgba(255, 149, 0, 0.15);
  color: #ff9500;
  padding: 1px 8px;
  border-radius: 6px;
  font-weight: 500;
}

.badge-running {
  background: rgba(52, 199, 89, 0.15) !important;
  color: #34c759 !important;
  font-weight: 600;
  font-size: 11px;
}

.badge-stopped {
  background: var(--bg-input) !important;
  color: var(--text-dim) !important;
  font-size: 11px;
}

.download-progress {
  margin-top: 6px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.progress-bar {
  flex: 1;
  height: 4px;
  background: var(--border);
  border-radius: 4px;
  overflow: hidden;
  max-width: 200px;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #4a9eff, #6c63ff);
  border-radius: 4px;
  transition: width 0.3s ease;
}

.progress-text {
  font-size: 10px;
  color: var(--text-muted);
  white-space: nowrap;
}

.server-running {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  margin-top: 8px;
  border-radius: 8px;
  background: rgba(52, 199, 89, 0.08);
  border: 1px solid rgba(52, 199, 89, 0.2);
}

.server-info {
  font-size: 12px;
  color: #34c759;
  font-weight: 500;
}

.llm-error {
  margin-top: 8px;
  padding: 8px 12px;
  border-radius: 6px;
  background: var(--danger-bg, rgba(255, 69, 58, 0.1));
  color: var(--danger, #ff453a);
  font-size: 12px;
}
</style>
