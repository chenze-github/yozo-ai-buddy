"""
调试：测试连接到已运行的永中表格 (ET) 的各种方法
"""
import sys
import io
import win32com.client
import pythoncom

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 70)
print("调试：连接到已运行的永中表格")
print("=" * 70)

# 请先手动打开永中表格 (ET)，然后运行此脚本

prog_id = "YozoSS.Application"

# 方法 1: GetActiveObject
print("\n【方法 1】win32com.client.GetActiveObject()...")
try:
    app = win32com.client.GetActiveObject(prog_id)
    print("   ✓ 成功！")
    print(f"   类型: {type(app)}")
    if hasattr(app, "Version"):
        print(f"   版本: {app.Version}")
    if hasattr(app, "ActiveWorkbook"):
        wb = app.ActiveWorkbook
        print(f"   当前工作簿: {wb.Name}")
except Exception as e:
    print(f"   ✗ 失败: {e}")

# 方法 2: GetObject (无文件名)
print("\n【方法 2】win32com.client.GetObject(None, ...)...")
try:
    app = win32com.client.GetObject(None, prog_id)
    print("   ✓ 成功！")
    print(f"   类型: {type(app)}")
except Exception as e:
    print(f"   ✗ 失败: {e}")

# 方法 3: GetObject (带 ProgID)
print("\n【方法 3】win32com.client.GetObject(ProgID)...")
try:
    app = win32com.client.GetObject(f"{prog_id}")
    print("   ✓ 成功！")
    print(f"   类型: {type(app)}")
except Exception as e:
    print(f"   ✗ 失败: {e}")

# 方法 4: Dispatch (会启动新实例)
print("\n【方法 4】win32com.client.Dispatch() (将启动新实例)...")
try:
    app = win32com.client.Dispatch(prog_id)
    print("   ✓ 成功 (新实例已启动)！")
    print(f"   类型: {type(app)}")
    app.Quit()  # 退出新实例
except Exception as e:
    print(f"   ✗ 失败: {e}")

# 方法 5: 尝试使用不同的 ProgID 格式
print("\n【方法 5】尝试不同的 ProgID 格式...")
prog_ids = [
    "YozoSS.Application",
    "YozoSS.Application.16",  # 带版本号
    "YozoSS",  # 不带 .Application
]

for pid in prog_ids:
    print(f"\n   测试: {pid}")
    try:
        app = win32com.client.GetActiveObject(pid)
        print(f"   ✓ GetActiveObject 成功！")
        break
    except Exception as e1:
        try:
            app = win32com.client.GetObject(None, pid)
            print(f"   ✓ GetObject 成功！")
            break
        except Exception as e2:
            print(f"   ✗ 都失败了")

print("\n" + "=" * 70)
print("调试完成")
print("=" * 70)
print("\n如果所有方法都失败，可能的原因：")
print("  1. 永中表格未运行")
print("  2. 永中 Office 的 COM 注册有问题")
print("  3. 永中 Office 不支持 GetActiveObject()")
print("\n建议：")
print("  1. 请先手动打开永中表格 (ET)")
print("  2. 然后立即运行此脚本")
print("  3. 如果还是失败，可能需要使用进程间通信的其他方式")
