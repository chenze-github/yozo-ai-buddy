<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch } from "vue";
import { useRouter, useRoute } from "vue-router";
import { invoke } from "@tauri-apps/api/core";
import { listen, type UnlistenFn } from "@tauri-apps/api/event";
import { useAuthStore } from "@/stores/auth";
import { useSkills } from "@/composables/useSkills";
import { useMcp } from "@/composables/useMcp";
import DesktopPanel from "@/components/DesktopPanel.vue";

const auth = useAuthStore();
const router = useRouter();
const route = useRoute();

const { init: initSkills, buildSkillsPrompt } = useSkills();
const mcp = useMcp();

interface ChatMessage { role: string; content: any; }
interface FileInfo { name: string; path: string; is_dir: boolean; }
interface LlmConfig { id: string; name: string; endpoint: string; api_key: string; model: string; }
interface ChatTask {
  id: string; title: string; context: string;
  messages: ChatMessage[]; createdAt: string; updatedAt: string;
}

const messages = ref<ChatMessage[]>([]);
const input = ref("");
const loading = ref(false);
const messagesRef = ref<HTMLDivElement | null>(null);
const streamingContent = ref("");

const tasks = ref<ChatTask[]>([]);
const activeTask = ref<ChatTask | null>(null);
const editingTitle = ref(false);
const titleInput = ref("");
const showContext = ref(false);
const contextInput = ref("");

const workspace = ref("C:");
const showWorkspacePicker = ref(false);
const workspaceInput = ref("");
const thinking = ref(false);

const configs = ref<LlmConfig[]>([]);
const activeConfigId = ref("");
const showConfigPicker = ref(false);

const pendingImage = ref<{ dataUrl: string; name: string } | null>(null);

// Office COM embed — file path set = panel visible + auto-embed
const officePath = ref<string | undefined>(undefined);
const officeBlankKind = ref<string | undefined>(undefined);
const showOfficePanel = computed(() => !!officePath.value || !!officeBlankKind.value);

// Agent mode: AI autonomously calls file tools to read/write local disk
const agentMode = ref(true);

// OpenAI function-calling tool definitions exposed to the model
const FILE_TOOLS = [
  {
    type: "function",
    function: {
      name: "read_file",
      description: "读取本地文本文件的内容并返回。适用于查看代码、配置、日志、笔记等文本文件。",
      parameters: {
        type: "object",
        properties: {
          path: { type: "string", description: "文件的绝对路径，例如 D:\\notes\\todo.txt" },
        },
        required: ["path"],
      },
    },
  },
  {
    type: "function",
    function: {
      name: "write_file",
      description: "将文本内容写入本地文件（覆盖原内容，文件不存在则创建）。写入前会请求用户授权。",
      parameters: {
        type: "object",
        properties: {
          path: { type: "string", description: "目标文件的绝对路径" },
          content: { type: "string", description: "要写入的完整文本内容" },
        },
        required: ["path", "content"],
      },
    },
  },
  {
    type: "function",
    function: {
      name: "list_directory",
      description: "列出指定目录下的文件和子目录（含名称、类型、大小、修改时间）。",
      parameters: {
        type: "object",
        properties: {
          path: { type: "string", description: "目录的绝对路径" },
        },
        required: ["path"],
      },
    },
  },
  {
    type: "function",
    function: {
      name: "search_files",
      description: "按文件名关键词递归搜索文件（最大深度 3 层），返回匹配的文件路径列表。",
      parameters: {
        type: "object",
        properties: {
          root: { type: "string", description: "搜索的根目录" },
          pattern: { type: "string", description: "文件名关键词（不区分大小写）" },
        },
        required: ["root", "pattern"],
      },
    },
  },
  {
    type: "function",
    function: {
      name: "create_office_document",
      description: "创建一个空白的 Office 文档并在右侧面板中嵌入打开。支持 Word、Excel、PowerPoint。用户说「打开空文件」、「新建空白文档」等时调用此工具。默认为 Word。",
      parameters: {
        type: "object",
        properties: {
          app_kind: {
            type: "string",
            enum: ["word", "excel", "powerpoint"],
            description: "要创建的 Office 应用类型。Word 传 'word'，Excel 传 'excel'，PowerPoint 传 'powerpoint'。默认为 'word'。",
          },
        },
        required: [],
      },
    },
  },
  {
    type: "function",
    function: {
      name: "open_office_file",
      description: "打开一个已有的 Office 文件（Word/Excel/PPT）嵌入右侧面板。用户说「打开我的文档 xxx.docx」等时调用此工具。会弹出文件选择器让用户选择文件。",
      parameters: {
        type: "object",
        properties: {},
        required: [],
      },
    },
  },
];

// File operation tools
const showFileTool = ref(false);
const fileToolAction = ref<"read" | "write" | "list" | "search">("read");
const fileToolPath = ref("");
const fileToolContent = ref("");
const fileToolResult = ref("");

// Authorization modal
const pendingOp = ref<{
  action: string;
  path: string;
  content?: string;
  callback: (approved: boolean) => void;
} | null>(null);
const showAuthModal = ref(false);

let unlistenChunk: UnlistenFn | null = null;
let unlistenDone: UnlistenFn | null = null;
let unlistenError: UnlistenFn | null = null;

/**
 * 确保默认 MCP 服务器已加载
 * 如果尚未添加，则自动添加项目默认的 MCP 服务器
 */
async function ensureDefaultMcpServer() {
  // 默认 MCP 服务器配置
  // 使用绝对路径（基于项目根目录）
  const projectRoot = "E:\\office\\yozo-ai-buddy";
  const mcpServerPath = `${projectRoot}\\src-tauri\\MCP\\server.py`;
  
  const DEFAULT_MCP_ID = "yozo-default";
  const DEFAULT_MCP_NAME = "Yozo 默认工具";
  // 使用 WorkBuddy 管理的 Python 路径
  const DEFAULT_MCP_COMMAND = "C:\\Users\\user1963\\.workbuddy\\binaries\\python\\versions\\3.13.12\\python.exe";
  const DEFAULT_MCP_ARGS = [mcpServerPath];
  
  // 检查是否已添加
  const existing = mcp.servers.value.find(s => s.id === DEFAULT_MCP_ID);
  if (existing) {
    console.log(`[MCP] 默认服务器已加载: ${existing.name}`);
    return;
  }
  
  // 添加默认 MCP 服务器
  console.log("[MCP] 正在加载默认服务器...");
  const result = await mcp.addServer(
    DEFAULT_MCP_ID,
    DEFAULT_MCP_NAME,
    DEFAULT_MCP_COMMAND,
    DEFAULT_MCP_ARGS
  );
  
  if (result.success) {
    console.log(`[MCP] 默认服务器加载成功: ${result.message}`);
  } else {
    console.error(`[MCP] 默认服务器加载失败: ${result.message}`);
  }
}

onMounted(async () => {
  await initSkills();
  mcp.refreshServers();
  mcp.refreshTools();
  
  // 加载默认 MCP 服务器（如果尚未添加）
  await ensureDefaultMcpServer();
  
  // Load workspace first, then tasks (tasks are workspace-scoped)
  const savedWs = localStorage.getItem("workspace");
  if (savedWs) workspace.value = savedWs;
  else { try { const d = await invoke<string>("get_desktop_path"); workspace.value = d; localStorage.setItem("workspace", d); } catch {} }
  loadTasks(); loadLlmConfigs();
  const taskId = route.query.task as string;
  if (taskId) switchTask(taskId);
  if (!activeTask.value) newTask();
});
onUnmounted(() => cleanupListeners());
watch(() => route.query.task, (n) => { if (n && typeof n === 'string') switchTask(n); });

/** Get the path for workspace task storage: <workspace>/.yozo/chat_tasks.json */
function taskStoragePath(ws: string): string {
  const sep = ws.includes("\\") ? "\\" : "/";
  return ws.replace(/\\+$|\/+$/, "") + sep + ".yozo" + sep + "chat_tasks.json";
}

async function loadTasks() {
  const ws = workspace.value;
  if (ws) {
    try {
      const raw = await invoke<string>("read_text_file", { path: taskStoragePath(ws) });
      tasks.value = JSON.parse(raw);
      return;
    } catch {
      // File doesn't exist or parse error → fall back to localStorage
    }
  }
  try { const r = localStorage.getItem("chat_tasks"); if (r) tasks.value = JSON.parse(r); } catch { tasks.value = []; }
}

async function saveTasks() {
  // Always save to localStorage as cache
  localStorage.setItem("chat_tasks", JSON.stringify(tasks.value));
  window.dispatchEvent(new CustomEvent("tasks-updated"));

  // Also save to workspace directory
  const ws = workspace.value;
  if (ws) {
    try {
      // Ensure .yozo/ directory exists
      const sep = ws.includes("\\") ? "\\" : "/";
      const dir = ws.replace(/\\+$|\/+$/, "") + sep + ".yozo";
      await invoke("create_directory", { pathStr: dir });
      await invoke("write_text_file", { path: taskStoragePath(ws), content: JSON.stringify(tasks.value, null, 2) });
    } catch (e) {
      console.warn("Save tasks to workspace failed:", e);
    }
  }
}

function newTask() {
  const t: ChatTask = {
    id: "t" + Date.now() + Math.random().toString(36).substr(2, 4),
    title: "新对话", context: "你是 Yozo AI Buddy，一个 AI 桌面助手。你可以对话、操作电脑、管理文件。回答简洁有用。",
    messages: [], createdAt: new Date().toISOString(), updatedAt: new Date().toISOString(),
  };
  tasks.value.push(t); saveTasks();
  activeTask.value = t; messages.value = []; contextInput.value = t.context;
  editingTitle.value = false;
}

function switchTask(id: string) {
  const f = tasks.value.find(t => t.id === id);
  if (!f) return;
  activeTask.value = f; messages.value = [...f.messages];
  contextInput.value = f.context; editingTitle.value = false;
}

function deleteCurrentTask() {
  if (!activeTask.value) return;
  tasks.value = tasks.value.filter(t => t.id !== activeTask.value!.id); saveTasks();
  if (tasks.value.length > 0) switchTask(tasks.value[0].id);
  else { activeTask.value = null; messages.value = []; newTask(); }
}

function saveActiveTask() {
  if (!activeTask.value) return;
  activeTask.value.messages = [...messages.value];
  activeTask.value.context = contextInput.value;
  activeTask.value.updatedAt = new Date().toISOString();
  saveTasks();
}

/** Set conversation title from first user message (first 10 chars) */
function autoSetTitle(text: string) {
  if (!activeTask.value || activeTask.value.title !== "新对话") return;
  const clean = text.replace(/\n/g, " ").trim();
  if (!clean) return;
  activeTask.value.title = clean.length > 10 ? clean.slice(0, 10) + "…" : clean;
  saveTasks();
}

function startEditTitle() { if (!activeTask.value) return; titleInput.value = activeTask.value.title; editingTitle.value = true; }
function saveTitle() { if (!activeTask.value) return; const t = titleInput.value.trim(); if (t) activeTask.value.title = t; editingTitle.value = false; saveTasks(); }

function activeConfig(): LlmConfig | null { return configs.value.find(c => c.id === activeConfigId.value) || null; }
function loadLlmConfigs() {
  const raw = localStorage.getItem("llm_configs");
  if (raw) { try { const p = JSON.parse(raw); if (Array.isArray(p) && p.length > 0) { configs.value = p; const sid = localStorage.getItem("active_config_id"); activeConfigId.value = (sid && p.some((c: LlmConfig) => c.id === sid)) ? sid : p[0].id; return; } } catch {} }
  const old = localStorage.getItem("llm_config");
  if (old) { try { const o = JSON.parse(old); configs.value = [{ id: "c1", name: o.model||"默认", endpoint: o.endpoint||"https://api.openai.com/v1", api_key: o.api_key||"", model: o.model||"gpt-4o" }]; activeConfigId.value = "c1"; } catch {} }
}
function getLlmConfig() { const c = activeConfig(); return c ? { endpoint: c.endpoint, api_key: c.api_key, model: c.model } : { endpoint: "https://api.openai.com/v1", api_key: "", model: "gpt-4o" }; }
function openConfigPicker() { loadLlmConfigs(); showConfigPicker.value = true; }
function selectConfig(id: string) { activeConfigId.value = id; localStorage.setItem("active_config_id", id); showConfigPicker.value = false; }

function cleanupListeners() { unlistenChunk?.(); unlistenChunk = null; unlistenDone?.(); unlistenDone = null; unlistenError?.(); unlistenError = null; }
async function setupStreamListeners() {
  cleanupListeners();
  streamingContent.value = "";
  let firstChunk = true;
  unlistenChunk = await listen<string>("chat-stream-chunk", e => {
    streamingContent.value += e.payload;
    if (firstChunk) {
      firstChunk = false;
      // Push a placeholder assistant message that will be updated reactively
      messages.value.push({ role: "assistant", content: streamingContent.value });
    } else {
      // Update the last assistant message
      const last = messages.value[messages.value.length - 1];
      if (last && last.role === "assistant") {
        last.content = streamingContent.value;
      }
    }
    scrollDown();
  });
  unlistenDone = await listen("chat-stream-done", () => {
    thinking.value = false; loading.value = false; cleanupListeners();
    streamingContent.value = "";
    saveActiveTask(); scrollDown();
  });
  unlistenError = await listen<string>("chat-stream-error", e => {
    thinking.value = false; loading.value = false; cleanupListeners();
    streamingContent.value = "";
    messages.value.push({ role: "assistant", content: "❌ " + e.payload });
    saveActiveTask(); scrollDown();
  });
}

async function send() {
  if ((!input.value.trim() && !pendingImage.value) || loading.value) return;
  if (!activeTask.value) newTask();
  const text = input.value.trim(); input.value = "";
  const hasPendingImage = pendingImage.value !== null;
  const pendingImgName = pendingImage.value?.name;
  let uc: any;
  if (pendingImage.value) {
    uc = []; if (text) uc.push({ type: "text", text });
    uc.push({ type: "image_url", image_url: { url: pendingImage.value.dataUrl, detail: "auto" } });
    pendingImage.value = null;
  } else { uc = text; }

  // Auto-set title from first user message
  if (typeof uc === "string" && text) {
    autoSetTitle(text);
  } else if (Array.isArray(uc) && text) {
    autoSetTitle(text);
  } else if (Array.isArray(uc) && hasPendingImage && !text) {
    autoSetTitle(`[图片] ${pendingImgName || ""}`);
  }

  if (typeof uc === "string") { const cmd = await tryLocalCommand(uc); if (cmd) { messages.value.push({ role: "user", content: uc }, { role: "assistant", content: cmd }); saveActiveTask(); scrollDown(); return; } }
  messages.value.push({ role: "user", content: uc });
  const cfg = getLlmConfig();
  if (!cfg.api_key) { messages.value.push({ role: "assistant", content: "⚠️ 请先在设置中配置 API Key。\n\n本地命令仍可用：`打开 Chrome` / `截图` / `列表文件 C:\\`" }); saveActiveTask(); scrollDown(); return; }
  loading.value = true;
  try {
    if (agentMode.value) {
      await runAgent(uc);
      loading.value = false;
      saveActiveTask();
      scrollDown();
    } else {
      thinking.value = true;
      await setupStreamListeners();
      await invoke("chat_completion_stream", { config: { endpoint: cfg.endpoint, api_key: cfg.api_key, model: cfg.model }, messages: buildMessages(uc) });
    }
  } catch (e: any) {
    thinking.value = false; loading.value = false; cleanupListeners();
    messages.value.push({ role: "assistant", content: "❌ " + (e?.message || String(e)) });
    saveActiveTask(); scrollDown();
  }
}
function buildMessages(uc: any): ChatMessage[] {
  let systemContent = activeTask.value?.context || "You are Yozo AI Buddy.";
  // Append enabled skills info so the AI knows its capabilities
  const skillsPrompt = buildSkillsPrompt();
  if (skillsPrompt) {
    systemContent += skillsPrompt;
  }
  // Append MCP tools info
  if (mcp.allTools.value.length > 0) {
    systemContent += "\n\n===== MCP 外部工具 =====";
    for (const [sid, tool] of mcp.allTools.value) {
      systemContent += `\n  - [${sid}] ${tool.name}: ${tool.description}`;
      if (tool.input_schema?.properties) {
        systemContent += `\n    参数: ${Object.keys(tool.input_schema.properties).join(", ")}`;
      }
    }
    systemContent += "\n使用方式：如需调用 MCP 工具，在回复中输出 JSON 格式：{\"mcp_tool\": \"工具名\", \"arguments\": {...}}。系统会在后端执行并将结果返回给你。";
    systemContent += "\n========================";
  }
  if (agentMode.value) {
    systemContent += "\n\n===== 工具使用指引 =====\n你可以通过工具调用(read_file / write_file / list_directory / search_files)读写用户本地磁盘。\n- 需要查看文件或目录时，主动调用对应工具，不要凭空猜测文件内容。\n- 写入操作会触发用户授权弹窗，请在调用前向用户说明写入目的与路径。\n- 每次工具调用后，基于真实返回结果继续推理，直到完成任务。\n- 路径请使用绝对路径；若用户只给出文件名，先用 list_directory 或 search_files 定位。\n========================";
  }
  systemContent += "\n\n===== Office 文档能力 =====\n你可以通过以下方式帮助用户处理 Office 文档：\n- 如果用户想打开空白的 Word/Excel/PPT，调用 `create_office_document` 工具，传入 app_kind 参数（word/excel/powerpoint）。\n- 如果用户想打开已有的 Office 文件（xxx.docx 等），调用 `open_office_file` 工具，用户在弹出的文件选择器中选取文件即可嵌入。\n- 「📎 Office」按钮现在默认直接创建空白 Word 文档。\n- 你可以协助分析文档内容、生成文档结构建议、编写 Office 文档内容等。\n=========================";
  return [{ role: "system", content: systemContent }, ...messages.value.slice(-10), { role: "user", content: uc }];
}

/** Execute a single tool call by dispatching to the corresponding Tauri command */
async function executeTool(name: string, args: any): Promise<string> {
  switch (name) {
    case "read_file":
      return await invoke<string>("read_text_file", { pathStr: args.path });
    case "write_file": {
      const approved = await requestAuthPromise("写入文件", args.path, args.content);
      if (!approved) return "用户拒绝了写入操作。";
      await invoke<string>("write_text_file", { pathStr: args.path, content: args.content });
      return `已成功写入文件 ${args.path}（${(args.content || "").length} 字符）。`;
    }
    case "list_directory": {
      const files = await invoke<FileInfo[]>("list_directory", { pathStr: args.path });
      let r = `目录 ${args.path}（共 ${files.length} 项）：\n`;
      for (const f of files.slice(0, 50)) r += `${f.is_dir ? "📁" : "📄"} ${f.name}\n`;
      if (files.length > 50) r += `...还有 ${files.length - 50} 项\n`;
      return r.trim();
    }
    case "search_files": {
      const results = await invoke<FileInfo[]>("search_files", { pathStr: args.root, pattern: args.pattern });
      if (results.length === 0) return `在 ${args.root} 下未找到匹配 "${args.pattern}" 的文件。`;
      let r = `找到 ${results.length} 个匹配文件：\n`;
      for (const f of results.slice(0, 50)) r += `${f.is_dir ? "📁" : "📄"} ${f.path}\n`;
      if (results.length > 50) r += `...还有 ${results.length - 50} 个\n`;
      return r.trim();
    }
    case "create_office_document": {
      const kind = args.app_kind || "word";
      officePath.value = undefined;
      officeBlankKind.value = kind;
      const label: Record<string, string> = { word: "Word 文档", excel: "Excel 工作簿", powerpoint: "PowerPoint 演示" };
      return `✅ 正在打开空白 ${label[kind] || kind}... 右侧面板将自动加载。`;
    }
    case "open_office_file": {
      await openExistingOfficeFile();
      if (officePath.value) {
        return `✅ 已选择文件，正在嵌入右侧面板。`;
      }
      return "用户取消了文件选择。";
    }
    default:
      return `未知工具: ${name}`;
  }
}

/** Agent loop: repeatedly call the model with tools until it produces a final text answer */
async function runAgent(userContent: any) {
  let convo: any[] = buildMessages(userContent);
  const MAX_STEPS = 8;
  for (let step = 0; step < MAX_STEPS; step++) {
    const result = await invoke<{ content: string | null; tool_calls: any[] | null }>(
      "chat_completion",
      { config: getLlmConfig(), messages: convo, tools: FILE_TOOLS }
    );

    if (result.tool_calls && result.tool_calls.length > 0) {
      // Append the assistant tool-call message to the conversation context
      convo.push({
        role: "assistant",
        content: result.content || null,
        tool_calls: result.tool_calls,
      });
      // Show reasoning text if any
      if (result.content) {
        messages.value.push({ role: "assistant", content: result.content });
        scrollDown();
      }
      // Execute each tool call sequentially
      for (const tc of result.tool_calls) {
        let args: any = {};
        try { args = JSON.parse(tc.function.arguments || "{}"); } catch {}
        const argPreview = JSON.stringify(args, null, 2);
        messages.value.push({ role: "assistant", content: `🔧 **调用工具** \`${tc.function.name}\`\n\`\`\`json\n${argPreview}\n\`\`\`` });
        scrollDown();
        try {
          const toolResult = await executeTool(tc.function.name, args);
          const preview = toolResult.length > 600
            ? toolResult.slice(0, 600) + `\n...（共 ${toolResult.length} 字符）`
            : toolResult;
          messages.value.push({ role: "assistant", content: `📋 **工具结果**\n\`\`\`\n${preview}\n\`\`\`` });
          convo.push({ role: "tool", tool_call_id: tc.id, content: toolResult });
        } catch (e: any) {
          const errMsg = e?.message || String(e);
          messages.value.push({ role: "assistant", content: `❌ 工具执行失败: ${errMsg}` });
          convo.push({ role: "tool", tool_call_id: tc.id, content: `Error: ${errMsg}` });
        }
        scrollDown();
      }
      continue;
    }

    // No tool calls → final answer
    if (result.content) {
      messages.value.push({ role: "assistant", content: result.content });
    }
    return;
  }
  messages.value.push({ role: "assistant", content: "⚠️ 已达到最大工具调用次数（8 次），任务尚未完成。请继续对话或缩小任务范围。" });
}

async function pickImage() {
  try { const { open } = await import("@tauri-apps/plugin-dialog"); const s = await open({ multiple: false, filters: [{ name: "图片", extensions: ["png","jpg","jpeg","gif","webp","bmp"] }] }); if (!s) return; await loadImageAsBase64(s as string); } catch { const el = document.createElement("input"); el.type = "file"; el.accept = "image/png,image/jpeg,image/gif,image/webp"; el.onchange = () => { const f = el.files?.[0]; if (!f) return; const r = new FileReader(); r.onload = () => { pendingImage.value = { dataUrl: r.result as string, name: f.name }; }; r.readAsDataURL(f); }; el.click(); }
}
async function loadImageAsBase64(path: string) {
  try { const c = await invoke<number[]>("read_file_bytes", { pathStr: path }); const bytes = new Uint8Array(c); let binary = ""; for (let i = 0; i < bytes.length; i++) binary += String.fromCharCode(bytes[i]); const ext = path.split(".").pop()?.toLowerCase() || "png"; const mime = ext === "jpg" || ext === "jpeg" ? "image/jpeg" : ext === "gif" ? "image/gif" : ext === "webp" ? "image/webp" : "image/png"; pendingImage.value = { dataUrl: `data:${mime};base64,${btoa(binary)}`, name: path.split("\\").pop() || path }; } catch { alert("无法读取图片"); }
}
function removeImage() { pendingImage.value = null; }

function openWorkspacePicker() { workspaceInput.value = workspace.value; showWorkspacePicker.value = true; }
function confirmWorkspace() { const p = workspaceInput.value.trim(); if (p) { workspace.value = p; localStorage.setItem("workspace", p); loadTasks(); } showWorkspacePicker.value = false; }
async function browseWorkspace() { try { const { open } = await import("@tauri-apps/plugin-dialog"); const s = await open({ directory: true, multiple: false }); if (s) { const p = s as string; workspace.value = p; workspaceInput.value = p; localStorage.setItem("workspace", p); await loadTasks(); } } catch {} showWorkspacePicker.value = false; }

/** Open blank Word document directly in the right panel, or close if already open */
function openOfficeFile() {
  if (showOfficePanel.value) {
    closeOfficePanel();
    return;
  }
  // Directly create a blank Word document (no file picker)
  officePath.value = undefined;
  officeBlankKind.value = "word";
}

/** Open an existing Office file via file picker (called from AI tool or context menu) */
async function openExistingOfficeFile() {
  try {
    const { open } = await import("@tauri-apps/plugin-dialog");
    const selected = await open({
      multiple: false,
      filters: [{ name: "Office 文档", extensions: ["doc","docx","xls","xlsx","ppt","pptx"] }],
    });
    if (!selected) return;
    officeBlankKind.value = undefined;
    officePath.value = selected as string;
  } catch {
    // cancelled
  }
}

function closeOfficePanel() {
  officePath.value = undefined;
  officeBlankKind.value = undefined;
}

function blankOfficeDone() {
  // Keep panel visible after blank-doc embed succeeds
  // (showOfficePanel = !!officePath || !!officeBlankKind)
  if (!officePath.value) {
    officePath.value = "__blank__";
  }
  officeBlankKind.value = undefined;
}

async function tryLocalCommand(text: string): Promise<string | null> {
  const c = text.trim().toLowerCase();
  // === Skip Office document patterns (let AI handle via create_office_document) ===
  const s = c.replace(/\s/g, ''); // remove whitespace for fuzzy matching
  const officePatterns = [
    /^打开(空白|空)?(word|excel|powerpoint|ppt|文档|文件|工作簿|演示)$/i,
    /^新建(空白)?(word|excel|powerpoint|ppt|文档|文件|工作簿|演示)$/i,
    /^创建(空白)?(word|excel|powerpoint|ppt|文档|文件|工作簿|演示)$/i,
    /^(空文档|空文件|空白文档|打开文档)$/i,
  ];
  if (officePatterns.some(p => p.test(s))) return null;
  // Also skip if after stripping "打开"/"启动" the remainder is an office keyword
  const officeKw = ["空文档","空文件","空白文档","文档","word","excel","powerpoint","ppt","工作簿","演示"];
  if (c.startsWith("打开") || c.startsWith("启动")) {
    const a = c.replace(/^(打开|启动)/, "").trim().replace(/\s/g, '');
    if (!a) return "请指定程序名";
    if (officeKw.some(k => a === k || a.includes(k))) return null;
    try { await invoke("open_path",{path:a}); return `✅ 已打开「${a}」`; } catch(e) { return `❌ ${e}`; }
  }
  if (c === "截图" || c === "screenshot") { try { return `📸 截图已保存至:\n\`${await invoke<string>("take_screenshot")}\``; } catch(e) { return `❌ ${e}`; } }
  if (c.startsWith("列表") || c.startsWith("ls")) { const p = c.replace(/^(列表|ls)\s*/i,"").trim()||workspace.value; try { const files=await invoke<FileInfo[]>("list_directory",{pathStr:p}); let r=`📂 **${p}** (${files.length} 项)\n`; for(const f of files.slice(0,30)) r+=`\n${f.is_dir?"📁":"📄"} ${f.name}`; if(files.length>30) r+=`\n...还有 ${files.length-30} 项`; return r; } catch(e) { return `❌ ${e}`; } }
  if (c.includes("鼠标") && c.includes("位置")) { try { const p = await invoke<{x:number;y:number}>("get_cursor_position"); return `🖱️ 鼠标位置: (${p.x}, ${p.y})`; } catch(e) { return `❌ ${e}`; } }
  if (c.startsWith("点击") || c.startsWith("鼠标点击")) { const parts = c.replace(/^(点击|鼠标点击)\s*/i,"").trim().split(/\s+/); if (parts.length>=2){ const x=parseInt(parts[0]),y=parseInt(parts[1]); if(!isNaN(x)&&!isNaN(y)){ try{ await invoke("mouse_click",{x,y}); return `🖱️ 已点击 (${x}, ${y})`; }catch(e){return `❌ ${e}`; }}}}
  if (c === "窗口" || c === "windows") { try { const ws=await invoke<Array<{title:string;process_id:number}>>("list_windows"); let r=`🪟 **打开的窗口** (${ws.length} 个)\n`; for(const w of ws.slice(0,20)) r+=`\n- ${w.title}`; if(ws.length>20) r+=`\n...还有 ${ws.length-20} 个`; return r; } catch(e) { return `❌ ${e}`; } }
  return null;
}

function scrollDown() { setTimeout(() => messagesRef.value?.scrollTo({ top: messagesRef.value.scrollHeight, behavior: "smooth" }), 30); }

// ---------- File Operation Tools ----------
type OpCategory = "read" | "write" | "dangerous";
const OP_SENSITIVITY: Record<string, OpCategory> = {
  read: "read",
  write: "write",
  list: "read",
  search: "read",
};

function requestAuth(action: string, path: string, callback: (ok: boolean) => void, content?: string) {
  pendingOp.value = { action, path, content, callback };
  showAuthModal.value = true;
}

/** Promise-based auth for agent tool loop — resolves true/false after user clicks */
function requestAuthPromise(action: string, path: string, content?: string): Promise<boolean> {
  return new Promise((resolve) => {
    pendingOp.value = { action, path, content, callback: (ok) => resolve(ok) };
    showAuthModal.value = true;
  });
}

function cancelAuth() {
  pendingOp.value?.callback(false);
  pendingOp.value = null;
  showAuthModal.value = false;
}

function approveAuth() {
  pendingOp.value?.callback(true);
  pendingOp.value = null;
  showAuthModal.value = false;
}

async function executeFileOp() {
  const action = fileToolAction.value;
  const path = fileToolPath.value.trim();
  if (!path) return;

  const category = OP_SENSITIVITY[action] || "read";
  const needsAuth = category === "write" || category === "dangerous";

  const doExec = async () => {
    try {
      let result = "";
      switch (action) {
        case "read": {
          const text = await invoke<string>("read_text_file", { pathStr: path });
          result = `📖 **${path}**\n\n\`\`\`\n${text}\n\`\`\``;
          break;
        }
        case "write": {
          await invoke<string>("write_text_file", { pathStr: path, content: fileToolContent.value });
          result = `✅ 已写入 **${path}** (${fileToolContent.value.length} 字符)`;
          break;
        }
        case "list": {
          const files = await invoke<FileInfo[]>("list_directory", { pathStr: path });
          result = `📂 **${path}** (${files.length} 项)\n`;
          for (const f of files.slice(0, 30)) {
            result += `\n${f.is_dir ? "📁" : "📄"} ${f.name}`;
          }
          if (files.length > 30) result += `\n\n...还有 ${files.length - 30} 项`;
          break;
        }
        case "search": {
          const results = await invoke<FileInfo[]>("search_files", { pathStr: path, pattern: fileToolContent.value });
          result = `🔍 搜索 "${fileToolContent.value}" 在 **${path}**\n`;
          if (results.length === 0) {
            result += "\n未找到匹配文件";
          } else {
            result += `\n找到 ${results.length} 个文件:\n`;
            for (const f of results.slice(0, 50)) {
              result += `\n${f.is_dir ? "📁" : "📄"} ${f.name}`;
            }
            if (results.length > 50) result += `\n\n...还有 ${results.length - 50} 个`;
          }
          break;
        }
      }
      fileToolResult.value = result;

      // Add as assistant message
      const msg = { role: "assistant", content: result };
      messages.value.push(msg);
      if (activeTask.value) {
        activeTask.value.messages = [...messages.value];
        activeTask.value.updatedAt = new Date().toISOString();
        saveTasks();
      }
      scrollDown();
    } catch (e) {
      const errMsg = `❌ 操作失败: ${e instanceof Error ? e.message : String(e)}`;
      fileToolResult.value = errMsg;
      const msg = { role: "assistant", content: errMsg };
      messages.value.push(msg);
      if (activeTask.value) {
        activeTask.value.messages = [...messages.value];
        activeTask.value.updatedAt = new Date().toISOString();
        saveTasks();
      }
      scrollDown();
    }
  };

  if (needsAuth) {
    requestAuth(action === "write" ? "写入文件" : "操作", path, (ok) => {
      if (ok) doExec();
    }, fileToolContent.value);
  } else {
    doExec();
  }
  showFileTool.value = false;
}

function displayContent(content: any): string {
  if (typeof content === "string") return content;
  if (Array.isArray(content)) return content.filter((c: any) => c.type === "text").map((c: any) => c.text).join("\n");
  return String(content);
}
function hasImage(content: any): boolean { return Array.isArray(content) && content.some((c: any) => c.type === "image_url"); }
function getImageUrl(content: any): string|undefined { if (Array.isArray(content)) { const img = content.find((c: any) => c.type === "image_url"); return img?.image_url?.url; } return undefined; }
</script>

<template>
  <div class="chat-page">
    <div class="chat-main">
      <div class="task-header">
        <div class="task-header-top">
          <button class="task-btn-back" @click="router.push('/')" title="任务列表">☰</button>
          <div v-if="editingTitle" class="task-title-edit">
            <input v-model="titleInput" type="text" @keydown.enter="saveTitle" @blur="saveTitle" />
          </div>
          <div v-else class="task-title-display" @click="startEditTitle">
            <span class="task-title-text">{{ activeTask?.title || "新对话" }}</span>
            <span class="task-edit-hint">✎</span>
          </div>
          <button class="task-btn-new" @click="newTask" title="新建任务">＋ 新建</button>
          <button :class="['task-btn-office', { active: showOfficePanel }]" @click="openOfficeFile" title="打开 Office 文档嵌入右侧面板">📎 Office</button>
        </div>
        <div class="task-header-sub">
          <button class="sub-btn" :class="{ active: showContext }" @click="showContext = !showContext">
            📝 上下文 {{ showContext ? '▲' : '▼' }}
          </button>
          <button class="sub-btn danger" @click="deleteCurrentTask" title="删除">🗑️</button>
        </div>
        <div v-if="showContext" class="context-editor">
          <textarea v-model="contextInput" placeholder="系统提示词 / 上下文" rows="3" @input="saveActiveTask"></textarea>
        </div>
      </div>

      <div class="toolbar">
        <div class="toolbar-item" @click="openWorkspacePicker" title="工作区">
          <span class="toolbar-icon">📂</span>
          <span class="toolbar-text">{{ workspace.split("\\").pop() || workspace }}</span>
        </div>
        <div class="toolbar-item" @click="openConfigPicker" title="切换配置">
          <span class="toolbar-icon">🧠</span>
          <span class="toolbar-text">{{ activeConfig() ? activeConfig()!.name+' — '+activeConfig()!.model : '未配置' }}</span>
        </div>
        <div class="toolbar-item" :class="{ active: agentMode }" @click="agentMode = !agentMode" :title="agentMode ? 'Agent 模式：AI 自主调用文件工具' : '普通模式：纯对话'">
          <span class="toolbar-icon">🤖</span>
          <span class="toolbar-text">{{ agentMode ? 'Agent' : '普通' }}</span>
        </div>
      </div>

      <div class="messages" ref="messagesRef">
        <div v-for="(msg,i) in messages" :key="i" :class="['message',msg.role]">
          <div class="avatar-icon">{{ msg.role==="user" ? auth.user?.username?.charAt(0).toUpperCase() : "Y" }}</div>
          <div class="bubble-wrap">
            <img v-if="hasImage(msg.content)" :src="getImageUrl(msg.content)" class="msg-image" />
            <div class="bubble" v-html="displayContent(msg.content).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\n/g,'<br>').replace(/\*\*(.+?)\*\*/g,'<strong>$1</strong>').replace(/`([^`]+)`/g,'<code>$1</code>')"></div>
          </div>
        </div>
        <div v-if="thinking && !streamingContent" class="message assistant">
          <div class="avatar-icon">Y</div>
          <div class="bubble thinking">
            <span class="thinking-text">🤔 思考中...</span>
          </div>
        </div>
      </div>

      <div v-if="pendingImage" class="image-preview">
        <img :src="pendingImage.dataUrl" class="preview-img" /><span class="preview-name">{{ pendingImage.name }}</span>
        <button class="preview-remove" @click="removeImage">✕</button>
      </div>

      <div class="input-bar">
        <button class="action-btn" @click="pickImage" title="上传图片">🖼️</button>
        <button class="action-btn" @click="showFileTool = !showFileTool" title="文件操作">📁</button>
        <div class="input-wrapper"><input v-model="input" type="text" placeholder="输入消息... Enter 发送" @keydown.enter="send" :disabled="loading" /></div>
        <button class="send-btn" @click="send" :disabled="loading||(!input.trim()&&!pendingImage)">发送</button>
      </div>

      <!-- File tool dropdown -->
      <Teleport to="body">
        <div v-if="showFileTool" class="filetool-overlay" @click.self="showFileTool=false">
          <div class="filetool-card">
            <div class="filetool-header">
              <h3>
                {{ fileToolAction === "read" ? "📖 读取文件" :
                   fileToolAction === "write" ? "✏️ 写入文件" :
                   fileToolAction === "list" ? "📂 浏览目录" :
                   "🔍 搜索文件" }}
              </h3>
              <button class="filetool-back" @click="showFileTool=false">✕</button>
            </div>

            <!-- Action tabs -->
            <div class="filetool-tabs">
              <button :class="['ft-tab', { active: fileToolAction === 'list' }]" @click="fileToolAction='list'">📂 浏览</button>
              <button :class="['ft-tab', { active: fileToolAction === 'read' }]" @click="fileToolAction='read'">📖 读取</button>
              <button :class="['ft-tab', { active: fileToolAction === 'write' }]" @click="fileToolAction='write'">✏️ 写入</button>
              <button :class="['ft-tab', { active: fileToolAction === 'search' }]" @click="fileToolAction='search'">🔍 搜索</button>
            </div>

            <div class="filetool-body">
              <div class="ft-field">
                <label>路径</label>
                <input v-model="fileToolPath" type="text" :placeholder="fileToolAction === 'list' ? '目录路径 (默认工作区)' : fileToolAction === 'search' ? '搜索目录' : '文件路径'" @keydown.enter="executeFileOp" />
              </div>

              <div v-if="fileToolAction === 'write'" class="ft-field">
                <label>内容</label>
                <textarea v-model="fileToolContent" rows="5" placeholder="输入要写入的文本内容..."></textarea>
              </div>

              <div v-if="fileToolAction === 'search'" class="ft-field">
                <label>关键词 / 模式</label>
                <input v-model="fileToolContent" type="text" placeholder="输入文件名关键词或模式" @keydown.enter="executeFileOp" />
              </div>

              <div v-if="fileToolResult" :class="['ft-result', { error: fileToolResult.startsWith('❌') }]">
                {{ fileToolResult }}
              </div>
            </div>

            <div class="filetool-footer">
              <button class="modal-btn secondary" @click="showFileTool=false">取消</button>
              <button class="modal-btn primary" @click="executeFileOp">
                {{ fileToolAction === "read" ? "📖 读取" :
                   fileToolAction === "write" ? "✏️ 写入" :
                   fileToolAction === "list" ? "📂 浏览" :
                   "🔍 搜索" }}
              </button>
            </div>
          </div>
        </div>
      </Teleport>

      <!-- Authorization modal -->
      <Teleport to="body">
        <div v-if="showAuthModal && pendingOp" class="modal-overlay" @click.self="cancelAuth">
          <div class="auth-card">
            <div class="auth-icon">🔒</div>
            <h3>授权确认</h3>
            <div class="auth-info">
              <div class="auth-row">
                <span class="auth-label">操作</span>
                <span class="auth-value">{{ pendingOp.action }}</span>
              </div>
              <div class="auth-row">
                <span class="auth-label">路径</span>
                <span class="auth-value path">{{ pendingOp.path }}</span>
              </div>
              <div v-if="pendingOp.content !== undefined" class="auth-row">
                <span class="auth-label">内容</span>
                <span class="auth-value">{{ pendingOp.content.length > 100 ? pendingOp.content.slice(0, 100) + '...' : pendingOp.content || '(空)' }}</span>
              </div>
            </div>
            <p class="auth-hint">
              {{ pendingOp.action === "写入文件" ? "此操作将修改或创建文件，请确认。" : "确认授权此操作？" }}
            </p>
            <div class="auth-actions">
              <button class="modal-btn secondary" @click="cancelAuth">拒绝</button>
              <button class="modal-btn primary danger-btn" @click="approveAuth">✅ 授权</button>
            </div>
          </div>
        </div>
      </Teleport>

      <Teleport to="body">
        <div v-if="showWorkspacePicker" class="modal-overlay" @click.self="showWorkspacePicker=false">
          <div class="modal-card"><h3>选择工作区</h3>
            <input v-model="workspaceInput" type="text" placeholder="输入路径" @keydown.enter="confirmWorkspace" />
            <div class="modal-actions"><button class="modal-btn secondary" @click="browseWorkspace">浏览...</button><button class="modal-btn primary" @click="confirmWorkspace">确认</button></div>
          </div>
        </div>
      </Teleport>
      <Teleport to="body">
        <div v-if="showConfigPicker" class="modal-overlay" @click.self="showConfigPicker=false">
          <div class="modal-card">
            <div class="modal-header"><h3>切换模型配置</h3><div class="header-hint">聊天页顶部 🧠 显示当前配置</div></div>
            <div class="config-list">
              <div v-for="c in configs" :key="c.id" :class="['config-option',{active:c.id===activeConfigId}]" @click="selectConfig(c.id)">
                <div class="config-option-left"><div class="config-option-name">{{c.name}}</div><div class="config-option-model">{{c.model}}</div><div class="config-option-endpoint">{{c.endpoint}}</div></div>
                <div v-if="c.id===activeConfigId" class="config-check">✓</div>
              </div>
              <div v-if="configs.length===0" class="config-empty">暂无配置</div>
            </div>
            <div class="modal-actions"><button class="modal-btn secondary" @click="showConfigPicker=false">取消</button><button class="modal-btn primary" @click="showConfigPicker=false; router.push('/settings')">⚙️ 管理</button></div>
          </div>
        </div>
      </Teleport>
    </div>

    <!-- Right-side Office COM panel -->
    <DesktopPanel :visible="showOfficePanel" :file-path="officePath" :blank-kind="officeBlankKind" @close="closeOfficePanel" @blank-done="blankOfficeDone" />
  </div>
</template>

<style scoped>
.chat-page { display: flex; flex-direction: row; height: 100%; }
.chat-main { display: flex; flex-direction: column; flex: 1; min-width: 0; }
.task-header { padding: 10px 16px 6px; border-bottom: 1px solid var(--border); background: rgba(0,0,0,.12); }
.task-header-top { display: flex; align-items: center; gap: 8px; }
.task-btn-back { background: none; border: none; color: var(--text-muted); font-size: 18px; cursor: pointer; padding: 2px 6px; border-radius: 4px; }
.task-btn-back:hover { background: var(--bg-card-hover); color: var(--text-primary); }
.task-title-display { flex: 1; display: flex; align-items: center; gap: 6px; cursor: pointer; padding: 4px 8px; border-radius: 6px; min-width: 0; }
.task-title-display:hover { background: var(--bg-card-hover); }
.task-title-text { font-size: 15px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--text-primary); }
.task-edit-hint { font-size: 13px; color: var(--text-dim); opacity: 0; transition: opacity .15s; }
.task-title-display:hover .task-edit-hint { opacity: 1; }
.task-title-edit { flex: 1; }
.task-title-edit input { width: 100%; padding: 4px 8px; border: 1px solid var(--accent); border-radius: 6px; background: rgba(0,0,0,.3); color: var(--text-primary); font-size: 15px; font-weight: 600; outline: none; }
.task-btn-new { background: var(--gradient); color: #fff; border: none; padding: 5px 12px; border-radius: 6px; font-size: 12px; font-weight: 600; cursor: pointer; white-space: nowrap; flex-shrink: 0; }
.task-btn-new:hover { opacity: .85; }
.task-btn-office { background: transparent; color: var(--text-secondary); border: 1px solid var(--border); padding: 4px 10px; border-radius: 6px; font-size: 12px; font-weight: 500; cursor: pointer; white-space: nowrap; flex-shrink: 0; transition: all .15s; }
.task-btn-office:hover { background: var(--bg-card-hover); color: var(--text-primary); border-color: var(--text-muted); }
.task-btn-office.active { border-color: var(--accent); color: var(--accent); background: var(--accent-bg); }
.task-header-sub { display: flex; gap: 6px; margin-top: 6px; }
.sub-btn { background: var(--bg-input); border: 1px solid var(--border); color: var(--text-muted); padding: 3px 10px; border-radius: 5px; font-size: 11px; cursor: pointer; transition: all .15s; }
.sub-btn:hover { background: var(--bg-card-hover); color: var(--text-secondary); }
.sub-btn.active { background: var(--accent-bg); border-color: var(--border-accent); color: var(--accent); }
.sub-btn.danger:hover { background: var(--danger-bg); color: var(--danger); }
.context-editor { margin-top: 6px; }
.context-editor textarea { width: 100%; padding: 8px 10px; border: 1px solid var(--border); border-radius: 6px; background: rgba(0,0,0,.2); color: var(--text-secondary); font-size: 12px; font-family: inherit; outline: none; resize: vertical; min-height: 48px; }
.context-editor textarea:focus { border-color: var(--accent); }

.toolbar { display: flex; gap: 8px; padding: 6px 16px; border-bottom: 1px solid var(--border); background: rgba(0,0,0,.08); }
.toolbar-item { display: flex; align-items: center; gap: 6px; padding: 3px 8px; border-radius: 5px; cursor: pointer; transition: background .15s; font-size: 11px; color: var(--text-muted); background: var(--bg-input); }
.toolbar-item:hover { background: var(--bg-card-hover); color: var(--text-primary); }
.toolbar-icon { font-size: 12px; }
.toolbar-text { max-width: 150px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.messages { flex: 1; overflow-y: auto; padding: 16px 20px; display: flex; flex-direction: column; gap: 14px; }
.message { display: flex; gap: 10px; max-width: 85%; }
.message.user { align-self: flex-end; flex-direction: row-reverse; }
.message.assistant { align-self: flex-start; }
.avatar-icon { width: 30px; height: 30px; border-radius: 50%; background: var(--gradient); display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 700; flex-shrink: 0; }
.message.user .avatar-icon { background: linear-gradient(135deg,#ff6b6b,#ee5a24); }
.bubble-wrap { display: flex; flex-direction: column; gap: 4px; }
.msg-image { max-width: 280px; max-height: 280px; border-radius: 8px; border: 1px solid var(--border); }
.bubble { padding: 8px 14px; border-radius: 10px; font-size: 13px; line-height: 1.6; white-space: pre-wrap; word-break: break-word; }
.message.user .bubble { background: var(--gradient); color: #fff; border-bottom-right-radius: 3px; }
.message.assistant .bubble { background: var(--bg-card); color: var(--text-primary); border-bottom-left-radius: 3px; }
.bubble :deep(code) { background: var(--bg-code); padding: 1px 5px; border-radius: 3px; font-size: 12px; font-family: "Consolas", monospace; }
.bubble :deep(strong) { color: var(--accent); }
.thinking { min-width: 36px; }
.dot { animation: blink 1.4s infinite; font-size: 22px; font-weight: 700; color: var(--text-dim); }
.dot:nth-child(2) { animation-delay: .2s; }
.dot:nth-child(3) { animation-delay: .4s; }
@keyframes blink { 0%,20%{opacity:0} 50%{opacity:1} 100%{opacity:0} }

.image-preview { display: flex; align-items: center; gap: 8px; padding: 6px 16px; border-top: 1px solid var(--border); background: rgba(0,0,0,.12); }
.preview-img { height: 40px; width: 40px; object-fit: cover; border-radius: 5px; border: 1px solid var(--border); }
.preview-name { font-size: 11px; color: var(--text-muted); flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.preview-remove { background: var(--danger-bg); border: none; color: var(--danger); width: 22px; height: 22px; border-radius: 50%; cursor: pointer; font-size: 11px; display: flex; align-items: center; justify-content: center; }

.input-bar { display: flex; gap: 8px; padding: 10px 16px; border-top: 1px solid var(--border); background: rgba(0,0,0,.15); align-items: center; }
.action-btn { background: var(--bg-input); border: 1px solid var(--border); color: var(--text-dim); width: 34px; height: 34px; border-radius: 7px; cursor: pointer; font-size: 15px; display: flex; align-items: center; justify-content: center; transition: all .15s; flex-shrink: 0; }
.action-btn:hover { background: var(--bg-card-hover); color: var(--accent); }
.input-wrapper { flex: 1; }
.input-wrapper input { width: 100%; padding: 8px 12px; border: 1px solid var(--border); border-radius: 7px; background: var(--bg-input); color: var(--text-primary); font-size: 13px; outline: none; }
.input-wrapper input:focus { border-color: var(--accent); }
.send-btn { padding: 8px 16px; border: none; border-radius: 7px; background: var(--gradient); color: #fff; font-size: 13px; font-weight: 600; cursor: pointer; transition: opacity .15s; }
.send-btn:disabled { opacity: .4; cursor: not-allowed; }
.send-btn:hover:not(:disabled) { opacity: .85; }

.modal-overlay { position: fixed; inset: 0; background: rgba(0,0,0,.5); display: flex; align-items: center; justify-content: center; z-index: 1000; }
.modal-card { background: var(--bg-surface); border: 1px solid var(--border-light); border-radius: 14px; padding: 20px; width: 420px; max-width: 90vw; }
.modal-card h3 { font-size: 15px; font-weight: 600; margin-bottom: 12px; color: var(--text-primary); }
.modal-header { display: flex; align-items: baseline; gap: 12px; margin-bottom: 12px; }
.modal-header h3 { margin-bottom: 0; }
.header-hint { font-size: 11px; color: var(--text-dim); }
.modal-card input[type="text"] { width: 100%; padding: 8px 12px; border: 1px solid var(--border); border-radius: 7px; background: var(--bg-input); color: var(--text-primary); font-size: 13px; outline: none; margin-bottom: 12px; }
.modal-card input:focus { border-color: var(--accent); }
.modal-actions { display: flex; gap: 8px; justify-content: flex-end; margin-top: 8px; }
.modal-btn { padding: 7px 18px; border: none; border-radius: 7px; font-size: 12px; font-weight: 600; cursor: pointer; transition: opacity .15s; }
.modal-btn.primary { background: var(--gradient); color: #fff; }
.modal-btn.secondary { background: var(--bg-input); color: var(--text-secondary); }
.config-list { max-height: 300px; overflow-y: auto; display: flex; flex-direction: column; gap: 4px; }
.config-option { display: flex; justify-content: space-between; align-items: center; padding: 8px 12px; border-radius: 7px; background: rgba(0,0,0,.02); border: 1px solid var(--border); cursor: pointer; transition: all .15s; }
.config-option:hover { background: var(--bg-card-hover); border-color: var(--border); }
.config-option.active { background: var(--accent-bg); border-color: var(--border-accent); }
.config-option-name { font-size: 13px; font-weight: 600; color: var(--text-primary); }
.config-option-model { font-size: 11px; color: var(--text-muted); }
.config-option-endpoint { font-size: 10px; color: var(--text-dim); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.config-check { color: var(--accent); font-weight: 700; font-size: 16px; margin-left: 10px; flex-shrink: 0; }
.config-empty { text-align: center; padding: 24px; font-size: 12px; color: var(--text-muted); }

/* ── File Tool Dropdown ─────────────────────── */
.filetool-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.35);
  display: flex;
  align-items: flex-end;
  justify-content: center;
  z-index: 1000;
}

.filetool-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: 16px 16px 0 0;
  padding: 20px;
  width: 560px;
  max-width: 95vw;
  max-height: 80vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0 -4px 24px rgba(0, 0, 0, 0.3);
}

.filetool-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.filetool-header h3 {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0;
}

.filetool-back {
  background: none;
  border: none;
  color: var(--text-dim);
  font-size: 16px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 4px;
}

.filetool-back:hover {
  background: var(--bg-card-hover);
  color: var(--text-primary);
}

/* Tabs */
.filetool-tabs {
  display: flex;
  gap: 4px;
  margin-bottom: 14px;
}

.ft-tab {
  flex: 1;
  padding: 7px 0;
  border: 1px solid var(--border);
  border-radius: 7px;
  background: var(--bg-input);
  color: var(--text-muted);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.12s;
}

.ft-tab:hover {
  background: var(--bg-card-hover);
  color: var(--text-secondary);
}

.ft-tab.active {
  border-color: var(--accent);
  background: var(--accent-bg);
  color: var(--accent);
  font-weight: 600;
}

.filetool-body {
  flex: 1;
  overflow-y: auto;
  min-height: 0;
}

.ft-field {
  margin-bottom: 12px;
}

.ft-field label {
  display: block;
  font-size: 12px;
  color: var(--text-muted);
  margin-bottom: 4px;
  font-weight: 500;
}

.ft-field input,
.ft-field textarea {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid var(--border);
  border-radius: 7px;
  background: var(--bg-input);
  color: var(--text-primary);
  font-size: 13px;
  outline: none;
  font-family: inherit;
  resize: vertical;
}

.ft-field input:focus,
.ft-field textarea:focus {
  border-color: var(--accent);
}

.ft-result {
  padding: 10px 12px;
  border-radius: 7px;
  background: var(--bg-code);
  font-size: 12px;
  color: var(--text-secondary);
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 200px;
  overflow-y: auto;
  line-height: 1.5;
}

.ft-result.error {
  color: var(--danger);
  background: var(--danger-bg);
}

.filetool-footer {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
  margin-top: 12px;
  border-top: 1px solid var(--border);
  padding-top: 12px;
}

/* ── Auth Modal ─────────────────────────────── */
.auth-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: 16px;
  padding: 28px;
  width: 400px;
  max-width: 90vw;
  text-align: center;
}

.auth-icon {
  font-size: 40px;
  margin-bottom: 8px;
}

.auth-card h3 {
  font-size: 17px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 16px;
}

.auth-info {
  text-align: left;
  background: var(--bg-input);
  border-radius: 10px;
  padding: 12px 16px;
  margin-bottom: 12px;
}

.auth-row {
  display: flex;
  gap: 8px;
  margin-bottom: 6px;
  font-size: 13px;
}

.auth-row:last-child {
  margin-bottom: 0;
}

.auth-label {
  color: var(--text-muted);
  flex-shrink: 0;
  min-width: 40px;
}

.auth-value {
  color: var(--text-primary);
  font-weight: 500;
  word-break: break-all;
}

.auth-value.path {
  font-family: "Consolas", monospace;
  font-size: 12px;
  background: var(--bg-code);
  padding: 1px 6px;
  border-radius: 3px;
}

.auth-hint {
  font-size: 12px;
  color: var(--text-muted);
  margin-bottom: 16px;
  line-height: 1.5;
}

.auth-actions {
  display: flex;
  gap: 8px;
  justify-content: center;
}

.danger-btn {
  background: var(--danger) !important;
}
</style>
