"""
测试永中 Office MCP Server — 模拟 WorkBuddy 的 MCP 调用

这将测试：
1. 连接永中文字 (WPS)
2. 创建新文档
3. 插入文本
4. 另存为 C:\\test.docx
"""
import json
import subprocess
import sys
import io

# 设置 stdout 编码为 UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def send_mcp_request(process, request):
    """发送 MCP 请求并接收响应"""
    # 发送请求
    request_str = json.dumps(request, ensure_ascii=False) + "\n"
    process.stdin.write(request_str.encode('utf-8'))
    process.stdin.flush()
    
    # 读取响应
    response_line = process.stdout.readline().decode('utf-8').strip()
    if not response_line:
        return None
    
    return json.loads(response_line)


def test_yozo_mcp():
    """测试永中 Office MCP Server"""
    print("=" * 60)
    print("永中 Office MCP Server 测试")
    print("=" * 60)
    
    # 启动 MCP Server (永中 Office)
    print("\n[1/5] 启动 MCP Server (永中 Office)...")
    env = os.environ.copy()
    env["OFFICE_PROVIDER"] = "yozo"
    
    process = subprocess.Popen(
        ["C:\\Users\\user1963\\.workbuddy\\binaries\\python\\versions\\3.13.12\\python.exe", 
         "E:\\office\\MCP\\server.py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        cwd="E:\\office\\MCP"
    )
    
    print("   ✓ Server 已启动 (PID: {})".format(process.pid))
    
    # 测试 1: 列出工具
    print("\n[2/5] 测试列出工具...")
    request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/list"
    }
    response = send_mcp_request(process, request)
    
    if response and "result" in response:
        tools = response["result"].get("tools", [])
        print("   ✓ 获取到 {} 个工具".format(len(tools)))
        print("   可用的工具：")
        for tool in tools[:5]:  # 只显示前5个
            print("     - {}".format(tool["name"]))
        if len(tools) > 5:
            print("     ... 还有 {} 个工具".format(len(tools) - 5))
    else:
        print("   ✗ 列出工具失败")
        print("   Response: {}".format(response))
        process.terminate()
        return
    
    # 测试 2: 连接永中文字
    print("\n[3/5] 测试连接永中文字...")
    request = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "office_connect",
            "arguments": {
                "app": "word"
            }
        }
    }
    response = send_mcp_request(process, request)
    
    if response and "result" in response:
        result_text = response["result"][0]["text"]
        result_data = json.loads(result_text)
        print("   Response: {}".format(json.dumps(result_data, ensure_ascii=False, indent=2)))
        
        if not result_data.get("connected"):
            print("   ✗ 连接失败，请确认永中 Office 已安装")
            process.terminate()
            return
    else:
        print("   ✗ 调用失败")
        print("   Response: {}".format(response))
        process.terminate()
        return
    
    # 测试 3: 创建新文档
    print("\n[4/5] 测试创建新文档...")
    request = {
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {
            "name": "word_create_new_document",
            "arguments": {}
        }
    }
    response = send_mcp_request(process, request)
    
    if response and "result" in response:
        result_text = response["result"][0]["text"]
        result_data = json.loads(result_text)
        print("   Response: {}".format(json.dumps(result_data, ensure_ascii=False, indent=2)))
    else:
        print("   ✗ 调用失败")
        print("   Response: {}".format(response))
    
    # 测试 4: 插入文本
    print("\n[5/5] 测试插入文本...")
    request = {
        "jsonrpc": "2.0",
        "id": 4,
        "method": "tools/call",
        "params": {
            "name": "word_insert_text",
            "arguments": {
                "text": "这是通过 MCP 创建的内容",
                "position": "cursor"
            }
        }
    }
    response = send_mcp_request(process, request)
    
    if response and "result" in response:
        result_text = response["result"][0]["text"]
        result_data = json.loads(result_text)
        print("   Response: {}".format(json.dumps(result_data, ensure_ascii=False, indent=2)))
    else:
        print("   ✗ 调用失败")
        print("   Response: {}".format(response))
    
    # 测试 5: 另存为
    print("\n[额外] 测试另存为...")
    request = {
        "jsonrpc": "2.0",
        "id": 5,
        "method": "tools/call",
        "params": {
            "name": "word_save_document_as",
            "arguments": {
                "file_path": "C:\\test.docx"
            }
        }
    }
    response = send_mcp_request(process, request)
    
    if response and "result" in response:
        result_text = response["result"][0]["text"]
        result_data = json.loads(result_text)
        print("   Response: {}".format(json.dumps(result_data, ensure_ascii=False, indent=2)))
    else:
        print("   ✗ 调用失败")
        print("   Response: {}".format(response))
    
    # 断开连接
    print("\n[清理] 断开连接...")
    request = {
        "jsonrpc": "2.0",
        "id": 6,
        "method": "tools/call",
        "params": {
            "name": "office_disconnect",
            "arguments": {
                "app": "word"
            }
        }
    }
    # 注意：我们需要先添加 disconnect 工具，或者直接使用桥接层的 disconnect 方法
    # 这里暂时跳过
    
    # 终止 Server
    print("\n" + "=" * 60)
    print("测试完成！")
    print("=" * 60)
    print("\n请检查以下文件是否生成：")
    print("  - C:\\test.docx")
    print("\n正在终止 Server...")
    
    process.terminate()
    process.wait()
    
    print("   ✓ Server 已终止")


if __name__ == "__main__":
    import os
    test_yozo_mcp()
