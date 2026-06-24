#!/usr/bin/env python3
"""简单测试 MCP Office Server 启动"""

import subprocess
import time
import sys
import os

# 设置 UTF-8 编码
os.environ['PYTHONIOENCODING'] = 'utf-8'
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

print("Test MCP Office Server startup...")
print("-" * 60)

python_exe = r"C:\Users\user1963\.workbuddy\binaries\python\versions\3.13.12\python.exe"
server_script = r"E:\office\MCP\server.py"

print(f"Python: {python_exe}")
print(f"Server: {server_script}")
print("-" * 60)

try:
    # 启动服务器（它会在等待 MCP 协议输入时阻塞）
    print("\nStarting server...")
    
    process = subprocess.Popen(
        [python_exe, server_script],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding='utf-8'
    )
    
    print(f"[OK] Server started (PID: {process.pid})")
    
    # 等待 3 秒让服务器初始化
    time.sleep(3)
    
    # 检查进程是否还在运行
    if process.poll() is None:
        print("[OK] Server is running (waiting for MCP protocol input)")
        print("\nServer is ready to receive MCP requests!")
        
        # 终止进程
        print("\nStopping server...")
        process.terminate()
        process.wait(timeout=5)
        print("[OK] Server stopped")
        
        print("\n" + "=" * 60)
        print("[SUCCESS] Test passed! MCP Office Server is configured correctly")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Restart WorkBuddy to activate the MCP Server")
        print("2. Test Office operation commands in WorkBuddy")
        
    else:
        # 进程已退出，检查错误
        print("[FAIL] Server failed to start")
        stderr = process.stderr.read()
        if stderr:
            print(f"\nError output:\n{stderr}")
        sys.exit(1)
        
except FileNotFoundError as e:
    print(f"[FAIL] File not found: {e}")
    sys.exit(1)
except Exception as e:
    print(f"[FAIL] Test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
