#!/usr/bin/env python3
"""
Yozo AI Buddy - 默认 MCP 服务器
提供文件操作、系统信息等基础工具
"""
import sys
import json
import os
import io
from typing import Any, Dict, List

# 设置 stdout 编码为 UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# MCP 协议版本
PROTOCOL_VERSION = "2024-11-05"

def send_response(response: Dict[str, Any]):
    """发送 JSON-RPC 响应"""
    line = json.dumps(response, ensure_ascii=False) + "\n"
    sys.stdout.write(line)
    sys.stdout.flush()

def send_error(id: Any, code: int, message: str):
    """发送错误响应"""
    send_response({
        "jsonrpc": "2.0",
        "id": id,
        "error": {
            "code": code,
            "message": message
        }
    })

def get_tools() -> List[Dict[str, Any]]:
    """返回工具列表"""
    return [
        {
            "name": "get_system_info",
            "description": "获取系统基本信息（操作系统、Python 版本等）",
            "inputSchema": {
                "type": "object",
                "properties": {}
            }
        },
        {
            "name": "list_directory",
            "description": "列出指定目录下的文件和文件夹",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "要列出的目录路径，默认为当前目录"
                    }
                },
                "required": []
            }
        },
        {
            "name": "read_file",
            "description": "读取文本文件的内容",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "要读取的文件路径"
                    }
                },
                "required": ["path"]
            }
        },
        {
            "name": "write_file",
            "description": "写入内容到文本文件（会覆盖已存在的文件）",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "要写入的文件路径"
                    },
                    "content": {
                        "type": "string",
                        "description": "要写入的内容"
                    }
                },
                "required": ["path", "content"]
            }
        }
    ]

def handle_initialize(id: Any, params: Dict[str, Any]) -> Dict[str, Any]:
    """处理 initialize 请求"""
    return {
        "jsonrpc": "2.0",
        "id": id,
        "result": {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {
                "tools": {}
            },
            "serverInfo": {
                "name": "yozo-ai-buddy-default",
                "version": "1.0.0"
            }
        }
    }

def handle_tools_list(id: Any) -> Dict[str, Any]:
    """处理 tools/list 请求"""
    return {
        "jsonrpc": "2.0",
        "id": id,
        "result": {
            "tools": get_tools()
        }
    }

def handle_tools_call(id: Any, params: Dict[str, Any]) -> Dict[str, Any]:
    """处理 tools/call 请求"""
    tool_name = params.get("name")
    arguments = params.get("arguments", {})
    
    try:
        if tool_name == "get_system_info":
            import platform
            import datetime
            result = {
                "platform": platform.system(),
                "platform_version": platform.version(),
                "python_version": sys.version,
                "cwd": os.getcwd(),
                "timestamp": datetime.datetime.now().isoformat()
            }
            return {
                "jsonrpc": "2.0",
                "id": id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(result, ensure_ascii=False, indent=2)
                        }
                    ]
                }
            }
        
        elif tool_name == "list_directory":
            path = arguments.get("path", ".")
            if not os.path.exists(path):
                raise Exception(f"路径不存在: {path}")
            
            items = []
            for item in os.listdir(path):
                item_path = os.path.join(path, item)
                is_dir = os.path.isdir(item_path)
                items.append({
                    "name": item,
                    "type": "directory" if is_dir else "file",
                    "path": item_path
                })
            
            return {
                "jsonrpc": "2.0",
                "id": id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(items, ensure_ascii=False, indent=2)
                        }
                    ]
                }
            }
        
        elif tool_name == "read_file":
            path = arguments.get("path")
            if not path:
                raise Exception("缺少参数: path")
            if not os.path.exists(path):
                raise Exception(f"文件不存在: {path}")
            
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            return {
                "jsonrpc": "2.0",
                "id": id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": content
                        }
                    ]
                }
            }
        
        elif tool_name == "write_file":
            path = arguments.get("path")
            content = arguments.get("content")
            if not path:
                raise Exception("缺少参数: path")
            if content is None:
                raise Exception("缺少参数: content")
            
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            return {
                "jsonrpc": "2.0",
                "id": id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": f"成功写入文件: {path}"
                        }
                    ]
                }
            }
        
        else:
            raise Exception(f"未知工具: {tool_name}")
    
    except Exception as e:
        return {
            "jsonrpc": "2.0",
            "id": id,
            "error": {
                "code": -32603,
                "message": str(e)
            }
        }

def main():
    """主循环：读取 stdin，处理 JSON-RPC 请求"""
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        
        try:
            request = json.loads(line)
        except json.JSONDecodeError as e:
            send_error(None, -32700, f"JSON parse error: {e}")
            continue
        
        method = request.get("method")
        params = request.get("params", {})
        id = request.get("id")
        
        # 处理通知（没有 id）
        if method == "notifications/initialized":
            continue
        
        # 处理请求
        if method == "initialize":
            response = handle_initialize(id, params)
        elif method == "tools/list":
            response = handle_tools_list(id)
        elif method == "tools/call":
            response = handle_tools_call(id, params)
        else:
            send_error(id, -32601, f"Method not found: {method}")
            continue
        
        send_response(response)

if __name__ == "__main__":
    main()
