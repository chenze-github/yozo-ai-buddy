"""
在 Excel Sheet1 A11 插入红色文字"你好MCP"
用法：请先手动打开永中表格，然后运行此脚本
"""
import sys, io, json, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 60)
print("在 Excel Sheet1 的 A11 插入红色文字'你好MCP'")
print("=" * 60)

import win32com.client

# 步骤 1：连接（优先连接已运行实例）
print("\n[1] 连接 Excel...")
app = None
methods_tried = []

# 方法A：GetActiveObject
try:
    app = win32com.client.GetActiveObject("YozoSS.Application")
    methods_tried.append("GetActiveObject ✓")
except Exception as e:
    methods_tried.append(f"GetActiveObject ✗ ({e})")

# 方法B：GetObject(None)
if app is None:
    try:
        app = win32com.client.GetObject(None, "YozoSS.Application")
        methods_tried.append("GetObject(None) ✓")
    except Exception as e:
        methods_tried.append(f"GetObject(None) ✗ ({e})")

# 方法C：Dispatch（启动新实例）
if app is None:
    try:
        app = win32com.client.Dispatch("YozoSS.Application")
        app.Visible = True
        methods_tried.append("Dispatch ✓ (新实例)")
    except Exception as e:
        methods_tried.append(f"Dispatch ✗ ({e})")

for m in methods_tried:
    print(f"   {m}")

if app is None:
    print("\n✗ 无法连接 Excel，请确认永中表格已安装")
    sys.exit(1)

# 步骤 2：检查/创建工作簿
print("\n[2] 检查工作簿...")
try:
    wb = app.ActiveWorkbook
    print(f"   ✓ 当前工作簿: {wb.Name}")
except Exception:
    print("   ⚠️ 无活动工作簿，创建新工作簿...")
    wb = app.Workbooks.Add()
    print(f"   ✓ 已创建: {wb.Name}")

# 步骤 3：激活 Sheet1
print("\n[3] 激活 Sheet1...")
try:
    sheet = wb.Worksheets("Sheet1")
    sheet.Activate()
    print("   ✓ Sheet1 已激活")
except Exception:
    # 如果 Sheet1 名称不同，使用第一个工作表
    sheet = wb.Worksheets(1)
    sheet.Activate()
    print(f"   ⚠️ Sheet1 不存在，使用: {sheet.Name}")

# 步骤 4：在 A11 写入"你好MCP"
print("\n[4] 在 A11 写入'你好MCP'...")
sheet.Range("A11").Value = "你好MCP"
print("   ✓ 已写入")

# 步骤 5：设置字体颜色为红色
print("\n[5] 设置 A11 字体为红色...")
sheet.Range("A11").Font.Color = 255  # 红色 = 0x0000FF
print("   ✓ 已设置为红色")

# 步骤 6：验证
print("\n[6] 验证结果...")
value = sheet.Range("A11").Value
color = sheet.Range("A11").Font.Color
print(f"   A11 内容: '{value}'")
print(f"   A11 颜色: {color} (红={color==255})")

print("\n" + "=" * 60)
print("✓ 操作完成！")
print("=" * 60)
print(f"   单元格: A11")
print(f"   内容: '你好MCP'")
print(f"   颜色: 红色 🔴")
print(f"   工作表: {sheet.Name}")
print(f"   工作簿: {wb.Name}")
print(f"\n请切换到 Excel 查看结果")
