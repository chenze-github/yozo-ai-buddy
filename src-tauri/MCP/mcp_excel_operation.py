"""
通过 MCP 操作已打开的 Excel：
1. 连接到已运行的永中表格 (ET)
2. 激活 Sheet1
3. 在 A11 单元格写入"你好MCP"
4. 设置字体颜色为红色
"""
import sys
import io
import json

# 设置 stdout 编码为 UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 70)
print("通过 MCP 操作 Excel：在 Sheet1 的 A11 插入红色文字")
print("=" * 70)

try:
    # 导入永中表格桥接层
    print("\n【1/6】导入桥接层...")
    from bridge.yozo_win_excel_bridge import YozoWinExcelBridge
    print("   ✓ 导入成功")
    
    # 初始化
    print("\n【2/6】初始化桥接层...")
    excel = YozoWinExcelBridge()
    print(f"   应用: {excel.app_name}")
    print(f"   ProgID: {excel.prog_id}")
    
    # 连接到 Excel（会自动连接到已运行的实例）
    print("\n【3/6】连接到 Excel...")
    result = excel.connect()
    print(f"   结果: {json.dumps(result, ensure_ascii=False)}")
    
    if not result.get("success"):
        print("\n   ✗ 连接失败，退出")
        sys.exit(1)
    
    print("   ✓ 连接成功")
    
    # 检查当前工作簿
    print("\n【4/6】检查当前工作簿...")
    wb_info = excel.get_workbook_info()
    if wb_info.get("success"):
        print(f"   工作簿: {wb_info.get('name')}")
        print(f"   路径: {wb_info.get('path')}")
        print(f"   工作表数: {wb_info.get('sheet_count')}")
    else:
        print(f"   ✗ 获取工作簿信息失败")
        excel.disconnect()
        sys.exit(1)
    
    # 激活 Sheet1
    print("\n【5/6】激活 Sheet1...")
    result = excel.activate_sheet("Sheet1")
    if result.get("success"):
        print("   ✓ 已激活 Sheet1")
    else:
        print(f"   ⚠️ 激活失败: {result.get('error')}")
        print("   (可能工作表名称不是 'Sheet1'，尝试继续使用当前工作表)")
    
    # 在 A11 写入"你好MCP"
    print("\n【6/6】在 A11 写入'你好MCP'...")
    result = excel.write_cell("A11", "你好MCP")
    if result.get("success"):
        print("   ✓ 已写入: A11 = '你好MCP'")
    else:
        print(f"   ✗ 写入失败: {result}")
        excel.disconnect()
        sys.exit(1)
    
    # 设置 A11 字体颜色为红色
    print("\n【额外】设置 A11 字体颜色为红色...")
    result = excel.format_range("A11", color="red")
    if result.get("success"):
        print("   ✓ 已设置: A11 字体颜色 = 红色")
    else:
        print(f"   ✗ 设置格式失败: {result}")
        excel.disconnect()
        sys.exit(1)
    
    # 验证结果
    print("\n【验证】读取 A11 的值...")
    result = excel.get_cell_value("A11")
    if result.get("success"):
        print(f"   A11 = '{result.get('value')}'")
        print("   ✓ 操作成功！")
    else:
        print(f"   ⚠️ 验证失败: {result}")
    
    # 断开连接（保持 Excel 打开）
    print("\n【完成】断开连接...")
    print("   (保持 Excel 打开，你可以继续手动操作)")
    # excel.disconnect()  # 可选：如果需要关闭 Excel，取消注释
    
    print("\n" + "=" * 70)
    print("✓ 所有操作完成！")
    print("=" * 70)
    print("\n请检查 Excel 中的 Sheet1，A11 单元格应为：")
    print("  - 内容: '你好MCP'")
    print("  - 颜色: 红色 🔴")
    
except Exception as e:
    print(f"\n✗ 操作失败: {e}")
    import traceback
    traceback.print_exc()
