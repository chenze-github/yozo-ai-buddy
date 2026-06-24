/**
 * 确保默认 MCP 服务器已加载
 * 如果尚未添加，则自动添加项目默认的 MCP 服务器
 */
async function ensureDefaultMcpServer() {
  // 默认 MCP 服务器配置
  const DEFAULT_MCP_ID = "yozo-default";
  const DEFAULT_MCP_NAME = "Yozo 默认工具";
  const DEFAULT_MCP_COMMAND = "python";
  const DEFAULT_MCP_ARGS = [
    "src-tauri/MCP/server.py"
  ];
  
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
