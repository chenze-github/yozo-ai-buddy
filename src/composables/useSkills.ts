import { ref } from "vue";
import { invoke } from "@tauri-apps/api/core";

// ---------- Types ----------
export interface Skill {
  id: string;
  name: string;
  description: string;
  version: string;
  icon: string;
  enabled: boolean;
  builtin: boolean;
  externalPath?: string;
  config?: Record<string, any>;
}

// ---------- Built-in skills ----------
const BUILTIN_SKILLS: Skill[] = [
  {
    id: "file_browser",
    name: "文件浏览",
    description: "浏览、读取、搜索本地文件系统中的文件和目录",
    version: "1.0.0",
    icon: "📁",
    enabled: true,
    builtin: true,
  },
  {
    id: "desktop_control",
    name: "桌面操控",
    description: "控制窗口焦点、鼠标点击、键盘输入、桌面截图等",
    version: "1.0.0",
    icon: "🖥️",
    enabled: true,
    builtin: true,
  },
  {
    id: "app_launcher",
    name: "应用启动",
    description: "通过路径打开文件、文件夹或应用程序",
    version: "1.0.0",
    icon: "🚀",
    enabled: true,
    builtin: true,
  },
  {
    id: "office_embed",
    name: "Office 嵌入",
    description: "在应用内嵌入 Office 文档（Word/Excel/PPT），支持 COM 编辑",
    version: "1.0.0",
    icon: "📄",
    enabled: false,
    builtin: true,
  },
  {
    id: "web_search",
    name: "网页搜索",
    description: "通过浏览器搜索网页、获取网页内容",
    version: "1.0.0",
    icon: "🌐",
    enabled: true,
    builtin: true,
  },
  {
    id: "image_vision",
    name: "图片视觉",
    description: "上传图片并利用多模态模型识别图像内容",
    version: "1.0.0",
    icon: "👁️",
    enabled: true,
    builtin: true,
  },
  {
    id: "screenshot",
    name: "截屏识别",
    description: "截取屏幕并让 AI 分析屏幕内容",
    version: "1.0.0",
    icon: "📸",
    enabled: true,
    builtin: true,
  },
  {
    id: "code_exec",
    name: "代码执行",
    description: "在终端中执行命令和脚本（慎用）",
    version: "1.0.0",
    icon: "⚡",
    enabled: false,
    builtin: true,
  },
  {
    id: "file_ops",
    name: "文件读写",
    description: "读取、写入、搜索文件内容，支持授权确认机制",
    version: "1.0.0",
    icon: "✏️",
    enabled: true,
    builtin: true,
  },
];

const STORAGE_KEY = "skills_state";

// ---------- State ----------
const skills = ref<Skill[]>([]);
const loaded = ref(false);

function loadBuiltins(): Skill[] {
  const saved = localStorage.getItem(STORAGE_KEY);
  const enabledMap: Record<string, boolean> = saved ? JSON.parse(saved) : {};
  return BUILTIN_SKILLS.map((s) => ({
    ...s,
    enabled: enabledMap[s.id] ?? s.enabled,
  }));
}

function persistState() {
  const map: Record<string, boolean> = {};
  for (const s of skills.value) {
    map[s.id] = s.enabled;
  }
  localStorage.setItem(STORAGE_KEY, JSON.stringify(map));
}

/** Scan skills/ directory for external skill packages */
async function loadExternalSkills(): Promise<Skill[]> {
  const externals: Skill[] = [];
  try {
    // Try multiple candidate paths for the skills directory
    const candidates = await findSkillsDirectories();
    for (const skillsDir of candidates) {
      const items = await invoke<any[]>("list_directory", { pathStr: skillsDir });
      for (const item of items) {
        if (!item.is_dir) continue;
        const manifestPath = `${item.path}\\manifest.json`;
        try {
          const jsonText = await invoke<string>("read_text_file", { pathStr: manifestPath });
          const manifest = JSON.parse(jsonText);
          if (manifest && manifest.id && manifest.name) {
            // Check if already loaded
            if (!externals.some((e) => e.id === manifest.id) && !BUILTIN_SKILLS.some((b) => b.id === manifest.id)) {
              externals.push({
                id: manifest.id,
                name: manifest.name,
                description: manifest.description || "",
                version: manifest.version || "0.0.0",
                icon: manifest.icon || "🧩",
                enabled: true,
                builtin: false,
                externalPath: item.path,
                config: manifest.config || {},
              });
            }
          }
        } catch {
          // skip invalid manifest
        }
      }
    }
  } catch {
    // skills dir not found — that's fine
  }
  return externals;
}

/** Find all possible skills directories */
async function findSkillsDirectories(): Promise<string[]> {
  const dirs: string[] = [];
  // Candidate 1: <workspace>/skills
  const ws = localStorage.getItem("workspace") || "C:";
  dirs.push(`${ws}\\skills`);
  // Candidate 2: %APPDATA%/yozo-ai-buddy/skills
  try {
    const appdata = await invoke<string>("get_env_var", { name: "APPDATA" });
    dirs.push(`${appdata}\\yozo-ai-buddy\\skills`);
  } catch { /* ignore */ }
  // Candidate 3: <desktop>/skills
  try {
    const desktop = await invoke<string>("get_desktop_path");
    dirs.push(`${desktop}\\skills`);
  } catch { /* ignore */ }
  return dirs;
}

// ---------- Composables ----------
export function useSkills() {
  async function init() {
    if (loaded.value) return;
    skills.value = loadBuiltins();
    const externals = await loadExternalSkills();
    // Merge: builtins + externals (externals override if same id)
    for (const ext of externals) {
      if (!skills.value.some((s) => s.id === ext.id)) {
        skills.value.push(ext);
      }
    }
    loaded.value = true;
  }

  function toggle(id: string) {
    const skill = skills.value.find((s) => s.id === id);
    if (skill) {
      skill.enabled = !skill.enabled;
      persistState();
    }
  }

  function enable(id: string) {
    const skill = skills.value.find((s) => s.id === id);
    if (skill) {
      skill.enabled = true;
      persistState();
    }
  }

  function disable(id: string) {
    const skill = skills.value.find((s) => s.id === id);
    if (skill) {
      skill.enabled = false;
      persistState();
    }
  }

  function getEnabled(): Skill[] {
    return skills.value.filter((s) => s.enabled);
  }

  function getById(id: string): Skill | undefined {
    return skills.value.find((s) => s.id === id);
  }

  /**
   * Build a system prompt appendix describing enabled skills.
   * Injects capability awareness into the AI.
   */
  function buildSkillsPrompt(): string {
    const enabled = getEnabled();
    if (enabled.length === 0) return "";

    let lines = [
      "",
      "===== 已启用的技能 =====",
      "以下是你当前可以使用的功能和能力：",
      "",
    ];

    for (const s of enabled) {
      lines.push(`- [${s.icon}] ${s.name}: ${s.description}`);
    }

    lines.push(
      "",
      "你可以根据用户的需求主动使用这些技能。",
      "对于文件写入等敏感操作，系统会弹出授权确认框，等待用户批准后再执行。",
      "========================",
    );

    return lines.join("\n");
  }

  return {
    skills,
    loaded,
    init,
    toggle,
    enable,
    disable,
    getEnabled,
    getById,
    buildSkillsPrompt,
  };
}
