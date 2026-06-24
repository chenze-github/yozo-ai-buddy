"""
快速测试 MCP Server 是否能够导入和初始化
"""
import os
import sys
import io

# 设置 stdout 编码为 UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 设置环境变量以使用永中 Office
os.environ["OFFICE_PROVIDER"] = "yozo"

print("=" * 60)
print("测试 MCP Server 导入和初始化")
print("=" * 60)

try:
    print("\n1. 导入 server 模块...")
    import server
    print("   ✓ 导入成功")
    
    print("\n2. 检查桥接层...")
    print(f"   Word Bridge: {type(server.word).__name__}")
    print(f"   Excel Bridge: {type(server.excel).__name__}")
    print(f"   PowerPoint Bridge: {type(server.powerpoint).__name__}")
    
    print("\n3. 测试桥接层初始化...")
    print(f"   Word: {server.word.app_name}")
    print(f"   Excel: {server.excel.app_name}")
    print(f"   PowerPoint: {server.powerpoint.app_name}")
    
    print("\n" + "=" * 60)
    print("✓ 所有检查通过！")
    print("=" * 60)
    
except Exception as e:
    print(f"\n✗ 测试失败: {e}")
    import traceback
    traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("请检查错误信息")
    print("=" * 60)
