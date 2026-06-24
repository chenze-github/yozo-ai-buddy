//! MCP (Model Context Protocol) connector.
//!
//! Manages MCP server subprocesses (stdio transport) and exposes their
//! tools so the LLM can call them during chat.
//!
//! Protocol: JSON-RPC 2.0, line-delimited JSON over stdio.

use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::io::{BufRead, BufReader, Write};
use std::process::{Child, ChildStdin, ChildStdout, Command, Stdio};
use std::sync::{LazyLock, Mutex};
use tauri::command;

// ── Public data types ──────────────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct McpServerConfig {
    pub id: String,
    pub name: String,
    pub command: String,
    pub args: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct McpTool {
    pub name: String,
    pub description: String,
    pub input_schema: serde_json::Value,
}

// ── Internal types ─────────────────────────────────────────────────────

#[derive(Serialize)]
struct JsonRpcReq {
    jsonrpc: String,
    id: u64,
    method: String,
    #[serde(skip_serializing_if = "serde_json::Value::is_null")]
    params: serde_json::Value,
}

#[derive(Deserialize)]
struct JsonRpcResp {
    #[allow(dead_code)]
    id: u64,
    result: Option<serde_json::Value>,
    error: Option<JsonRpcErr>,
}

#[derive(Deserialize)]
struct JsonRpcErr {
    #[allow(dead_code)]
    code: i64,
    message: String,
    #[allow(dead_code)]
    data: Option<serde_json::Value>,
}

#[derive(Deserialize)]
struct ToolsListResult {
    tools: Vec<McpTool>,
}

// ── Server process state ───────────────────────────────────────────────

struct McpIo {
    stdin: ChildStdin,
    reader: BufReader<ChildStdout>,
    next_id: u64,
}

struct McpServerState {
    config: McpServerConfig,
    process: Child,
    io: McpIo,
    tools: Vec<McpTool>,
    connected: bool,
}

static MCP_SERVERS: LazyLock<Mutex<HashMap<String, McpServerState>>> =
    LazyLock::new(|| Mutex::new(HashMap::new()));

impl McpIo {
    /// Send a JSON-RPC request and read the response line.
    fn send(&mut self, method: &str, params: serde_json::Value) -> Result<serde_json::Value, String> {
        let id = self.next_id;
        self.next_id += 1;

        let req = JsonRpcReq {
            jsonrpc: "2.0".into(),
            id,
            method: method.into(),
            params,
        };
        let mut json = serde_json::to_string(&req).map_err(|e| e.to_string())?;
        json.push('\n');

        self.stdin
            .write_all(json.as_bytes())
            .map_err(|e| format!("写入 MCP 请求失败: {}", e))?;
        self.stdin
            .flush()
            .map_err(|e| format!("刷新 MCP stdin 失败: {}", e))?;

        let mut line = String::new();
        self.reader
            .read_line(&mut line)
            .map_err(|e| format!("读取 MCP 响应失败: {}", e))?;

        if line.is_empty() {
            return Err("MCP 服务器连接已关闭".into());
        }

        let resp: JsonRpcResp =
            serde_json::from_str(&line).map_err(|e| format!("解析 MCP 响应失败: {} (raw: {})", e, line.trim()))?;

        if let Some(err) = resp.error {
            return Err(format!("MCP 错误 ({}): {}", err.code, err.message));
        }

        resp.result.ok_or_else(|| format!("MCP '{}' 返回空结果", method))
    }
}

// ── Connect / spawn ────────────────────────────────────────────────────

fn spawn_server(config: &McpServerConfig) -> Result<McpServerState, String> {
    let mut process = Command::new(&config.command)
        .args(&config.args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped()) // keep for debugging
        .spawn()
        .map_err(|e| format!("无法启动 MCP 服务器 '{}': {}", config.name, e))?;

    let stdin = process.stdin.take().ok_or("无法获取 stdin")?;
    let stdout = process.stdout.take().ok_or("无法获取 stdout")?;
    let reader = BufReader::new(stdout);

    let mut io = McpIo {
        stdin,
        reader,
        next_id: 1,
    };

    // MCP initialize handshake
    io.send(
        "initialize",
        serde_json::json!({
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": { "name": "yozo-ai-buddy", "version": "0.1.0" }
        }),
    )?;

    // List tools
    let tools_result: ToolsListResult = serde_json::from_value(
        io.send("tools/list", serde_json::Value::Null)?,
    )
    .map_err(|e| format!("解析工具列表失败: {}", e))?;

    Ok(McpServerState {
        config: config.clone(),
        process,
        io,
        tools: tools_result.tools,
        connected: true,
    })
}

// ── Commands ───────────────────────────────────────────────────────────

/// Add and connect a new MCP server.
#[command]
pub async fn mcp_add_server(
    id: String,
    name: String,
    command: String,
    args: Vec<String>,
) -> Result<String, String> {
    let config = McpServerConfig {
        id: id.clone(),
        name,
        command,
        args,
    };

    let state = spawn_server(&config)?;
    let tool_count = state.tools.len();

    let mut servers = MCP_SERVERS.lock().map_err(|e| e.to_string())?;
    // Close existing if same id
    if let Some(old) = servers.remove(&id) {
        let _ = std::fs::write(
            format!("mcp_{}.log", id),
            format!("Replaced by new instance\n"),
        );
        drop(old);
    }
    servers.insert(id.clone(), state);

    Ok(format!(
        "MCP 服务器 '{}' 已连接 ({} 个工具)",
        config.name, tool_count
    ))
}

/// Get all tools from all connected MCP servers.
#[command]
pub async fn mcp_list_all_tools() -> Result<Vec<(String, McpTool)>, String> {
    let servers = MCP_SERVERS.lock().map_err(|e| e.to_string())?;
    let mut all = Vec::new();
    for (sid, state) in servers.iter() {
        for tool in &state.tools {
            all.push((sid.clone(), tool.clone()));
        }
    }
    Ok(all)
}

/// Call a tool on a specific MCP server.
#[command]
pub async fn mcp_call_tool(
    server_id: String,
    tool: String,
    arguments: serde_json::Value,
) -> Result<serde_json::Value, String> {
    let mut servers = MCP_SERVERS.lock().map_err(|e| e.to_string())?;
    let state = servers
        .get_mut(&server_id)
        .ok_or_else(|| format!("MCP 服务器 '{}' 未连接", server_id))?;

    if !state.connected {
        return Err(format!("MCP 服务器 '{}' 已断开", state.config.name));
    }

    let result = state.io.send(
        "tools/call",
        serde_json::json!({
            "name": tool,
            "arguments": arguments,
        }),
    )?;

    Ok(result)
}

/// Refresh tools from a connected server.
#[command]
pub async fn mcp_refresh_tools(server_id: String) -> Result<Vec<McpTool>, String> {
    let mut servers = MCP_SERVERS.lock().map_err(|e| e.to_string())?;
    let state = servers
        .get_mut(&server_id)
        .ok_or_else(|| format!("MCP 服务器 '{}' 未连接", server_id))?;

    let result: ToolsListResult = serde_json::from_value(
        state.io.send("tools/list", serde_json::Value::Null)?,
    )
    .map_err(|e| format!("解析工具列表失败: {}", e))?;

    state.tools = result.tools.clone();
    Ok(result.tools)
}

/// Remove and kill a server.
#[command]
pub async fn mcp_remove_server(id: String) -> Result<bool, String> {
    let mut servers = MCP_SERVERS.lock().map_err(|e| e.to_string())?;
    if let Some(mut state) = servers.remove(&id) {
        let _ = state.process.kill();
        let _ = state.process.wait();
        // Drop the state (closes stdin/stdout automatically)
        drop(state);
        Ok(true)
    } else {
        Ok(false)
    }
}

/// List all configured MCP servers.
#[command]
pub async fn mcp_list_servers() -> Result<Vec<McpServerConfig>, String> {
    let servers = MCP_SERVERS.lock().map_err(|e| e.to_string())?;
    Ok(servers.iter().map(|(_, s)| s.config.clone()).collect())
}

/// Get a human-readable summary of connected MCP tools for system prompt
/// injection.
/// Get the MCP tools prompt for system message injection.
#[command]
pub async fn mcp_build_tools_prompt() -> Result<String, String> {
    Ok(build_mcp_tools_prompt())
}

fn build_mcp_tools_prompt() -> String {
    let servers = match MCP_SERVERS.lock() {
        Ok(s) => s,
        Err(_) => return String::new(),
    };
    if servers.is_empty() {
        return String::new();
    }
    let mut lines = Vec::new();
    lines.push("\n\n===== MCP 外部工具 =====".into());
    for (sid, state) in servers.iter() {
        if state.tools.is_empty() {
            continue;
        }
        lines.push(format!("[{}] {}:", sid, state.config.name));
        for tool in &state.tools {
            lines.push(format!(
                "  - {}: {}",
                tool.name, tool.description
            ));
            // Include input schema briefly
            if let Some(obj) = tool.input_schema.as_object() {
                if let Some(props) = obj.get("properties") {
                    if let Some(pobj) = props.as_object() {
                        lines.push(format!("    参数: {}", pobj.keys().map(|k| k.as_str()).collect::<Vec<&str>>().join(", ")));
                    }
                }
            }
        }
    }
    lines.push("使用方式：如需调用 MCP 工具，回复 JSON 格式：{\"mcp_tool\": \"工具名\", \"arguments\": {...}}。系统会自动执行并将结果返回。".into());
    lines.push("========================".into());
    lines.join("\n")
}
