"""
简化测试 — 直接测试永中文字 (WPS) 的 MCP 功能

这将测试：
1. 连接永中文字
2. 创建新文档
3. 插入文本
4. 另存为 C:\\test.docx
"""
import sys
import io
import json

# 设置 stdout 编码为 UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 60)
print("永中文字 (WPS) 功能测试")
print("=" * 60)

try:
    # 导入永中文字桥接层
    print("\n[1/6] 导入桥接层...")
    from bridge.yozo_win_word_bridge import YozoWinWordBridge
    print("   ✓ 导入成功")
    
    # 初始化
    print("\n[2/6] 初始化桥接层...")
    word = YozoWinWordBridge()
    print("   ✓ 初始化成功: {}".format(word.app_name))
    print("   ProgID: {}".format(word.prog_id))
    
    # 连接
    print("\n[3/6] 连接到永中文字...")
    result = word.connect()
    print("   Response: {}".format(json.dumps(result, ensure_ascii=False, indent=2)))
    
    if not result.get("success"):
        print("\n   ✗ 连接失败，测试终止")
        print("   请确认永中 Office 已正确安装")
        sys.exit(1)
    
    print("   ✓ 连接成功")
    
    # 创建文档
    print("\n[4/6] 创建新文档...")
    result = word.create_new_document()
    print("   Response: {}".format(json.dumps(result, ensure_ascii=False, indent=2)))
    
    if not result.get("success"):
        print("\n   ✗ 创建文档失败")
    else:
        print("   ✓ 文档已创建: {}".format(result.get("name")))
    
    # 插入文本
    print("\n[5/6] 插入文本...")
    text = "这是通过 MCP 创建的内容"
    result = word.insert_text(text)
    print("   Response: {}".format(json.dumps(result, ensure_ascii=False, indent=2)))
    
    if not result.get("success"):
        print("\n   ✗ 插入文本失败")
    else:
        print("   ✓ 文本已插入: {}".format(text))
    
    # 另存为
    print("\n[6/6] 另存为...")
    file_path = "C:\\test.docx"
    result = word.save_document_as(file_path)
    print("   Response: {}".format(json.dumps(result, ensure_ascii=False, indent=2)))
    
    if not result.get("success"):
        print("\n   ✗ 保存失败")
    else:
        print("   ✓ 文档已保存: {}".format(file_path))
    
    # 断开连接
    print("\n[清理] 断开连接...")
    result = word.disconnect()
    print("   Response: {}".format(json.dumps(result, ensure_ascii=False, indent=2)))
    
    print("\n" + "=" * 60)
    print("测试完成！")
    print("=" * 60)
    print("\n请检查以下文件是否生成：")
    print("  - C:\\test.docx")
    print("\n如果文件已生成，说明永中 Office MCP 集成工作正常！")
    
except Exception as e:
    print("\n" + "=" * 60)
    print("测试失败！")
    print("=" * 60)
    print("\n错误: {}".format(e))
    import traceback
    traceback.print_exc()
