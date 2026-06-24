/**
 * MCP (Model Context Protocol) composable.
 * Manages MCP server connections and tool registration.
 */
import { ref } from "vue";
import { invoke } from "@tauri-apps/api/core";

export interface McpServerConfig {
  id: string;
  name: string;
  command: string;
  args: string[];
}

export interface McpTool {
  name: string;
  description: string;
  input_schema: any;
}

/** Reactive servers list */
const servers = ref<McpServerConfig[]>([]);
const allTools = ref<[string, McpTool][]>([]); // [serverId, tool]
const loading = ref(false);

export function useMcp() {
  async function refreshServers() {
    try {
      servers.value = await invoke<McpServerConfig[]>("mcp_list_servers");
    } catch { /* ignore */ }
  }

  async function refreshTools() {
    try {
      allTools.value = await invoke<[string, McpTool][]>("mcp_list_all_tools");
    } catch { /* ignore */ }
  }

  async function addServer(id: string, name: string, command: string, args: string[]) {
    loading.value = true;
    try {
      const msg = await invoke<string>("mcp_add_server", { id, name, command, args });
      await refreshServers();
      await refreshTools();
      return { success: true, message: msg };
    } catch (e: any) {
      return { success: false, message: e?.message || String(e) };
    } finally {
      loading.value = false;
    }
  }

  async function removeServer(id: string) {
    try {
      await invoke<boolean>("mcp_remove_server", { id });
      await refreshServers();
      await refreshTools();
    } catch { /* ignore */ }
  }

  async function refreshServerTools(serverId: string) {
    try {
      await invoke<McpTool[]>("mcp_refresh_tools", { serverId });
      await refreshTools();
    } catch { /* ignore */ }
  }

  /** Build a prompt snippet describing all connected MCP tools */
  async function buildMcpPrompt(): Promise<string> {
    try {
      return await invoke<string>("mcp_build_tools_prompt");
    } catch {
      return "";
    }
  }

  return {
    servers,
    allTools,
    loading,
    refreshServers,
    refreshTools,
    addServer,
    removeServer,
    refreshServerTools,
    buildMcpPrompt,
  };
}
