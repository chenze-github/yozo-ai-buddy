"""
测试永中 Office Windows COM 桥接层
"""
import json
import traceback
import sys
import io

# 设置 stdout 编码为 UTF-8 以解决 Windows 控制台编码问题
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def test_word():
    """测试永中文字 (WPS)"""
    print("\n1. 测试永中文字 (WPS)...")
    print("-" * 60)
    try:
        from bridge.yozo_win_word_bridge import YozoWinWordBridge
        
        word = YozoWinWordBridge()
        print(f"   ✓ 初始化成功: {word.app_name}")
        print(f"   ProgID: {word.prog_id}")
        
        # 连接
        result = word.connect()
        print(f"   Connect: {json.dumps(result, ensure_ascii=False)}")
        
        if result["success"]:
            # 创建文档
            result = word.create_new_document()
            print(f"   Create: {json.dumps(result, ensure_ascii=False)}")
            
            # 插入文本
            result = word.insert_text("这是一个测试文档，使用永中文字创建。")
            print(f"   Insert: {json.dumps(result, ensure_ascii=False)}")
            
            # 保存
            result = word.save_document_as(r"E:\office\MCP\test_yozo_word.docx")
            print(f"   Save As: {json.dumps(result, ensure_ascii=False)}")
            
            # 断开连接
            result = word.disconnect()
            print(f"   Disconnect: {json.dumps(result, ensure_ascii=False)}")
        
        print("   ✓ 永中文字测试完成")
        return True
        
    except Exception as e:
        print(f"   ✗ 测试失败: {e}")
        traceback.print_exc()
        return False


def test_excel():
    """测试永中表格 (ET)"""
    print("\n2. 测试永中表格 (ET)...")
    print("-" * 60)
    try:
        from bridge.yozo_win_excel_bridge import YozoWinExcelBridge
        
        excel = YozoWinExcelBridge()
        print(f"   ✓ 初始化成功: {excel.app_name}")
        print(f"   ProgID: {excel.prog_id}")
        
        # 连接
        result = excel.connect()
        print(f"   Connect: {json.dumps(result, ensure_ascii=False)}")
        
        if result["success"]:
            # 创建工作簿
            result = excel.create_new_workbook()
            print(f"   Create: {json.dumps(result, ensure_ascii=False)}")
            
            # 写入数据
            result = excel.write_cell("A1", "姓名")
            print(f"   Write A1: {json.dumps(result, ensure_ascii=False)}")
            
            result = excel.write_cell("B1", "年龄")
            print(f"   Write B1: {json.dumps(result, ensure_ascii=False)}")
            
            result = excel.write_cell("A2", "张三")
            print(f"   Write A2: {json.dumps(result, ensure_ascii=False)}")
            
            result = excel.write_cell("B2", 25)
            print(f"   Write B2: {json.dumps(result, ensure_ascii=False)}")
            
            # 保存
            result = excel.save_workbook_as(r"E:\office\MCP\test_yozo_excel.xlsx")
            print(f"   Save As: {json.dumps(result, ensure_ascii=False)}")
            
            # 断开连接
            result = excel.disconnect()
            print(f"   Disconnect: {json.dumps(result, ensure_ascii=False)}")
        
        print("   ✓ 永中表格测试完成")
        return True
        
    except Exception as e:
        print(f"   ✗ 测试失败: {e}")
        traceback.print_exc()
        return False


def test_powerpoint():
    """测试永中简报 (WPP)"""
    print("\n3. 测试永中简报 (WPP)...")
    print("-" * 60)
    try:
        from bridge.yozo_win_ppt_bridge import YozoWinPowerPointBridge
        
        ppt = YozoWinPowerPointBridge()
        print(f"   ✓ 初始化成功: {ppt.app_name}")
        print(f"   ProgID: {ppt.prog_id}")
        
        # 连接
        result = ppt.connect()
        print(f"   Connect: {json.dumps(result, ensure_ascii=False)}")
        
        if result["success"]:
            # 创建演示文稿
            result = ppt.create_new_presentation()
            print(f"   Create: {json.dumps(result, ensure_ascii=False)}")
            
            # 添加幻灯片
            result = ppt.add_slide()
            print(f"   Add Slide: {json.dumps(result, ensure_ascii=False)}")
            
            # 添加文本框
            result = ppt.add_text_box("这是一个测试演示文稿，使用永中简报创建。")
            print(f"   Add TextBox: {json.dumps(result, ensure_ascii=False)}")
            
            # 保存
            result = ppt.save_presentation_as(r"E:\office\MCP\test_yozo_ppt.pptx")
            print(f"   Save As: {json.dumps(result, ensure_ascii=False)}")
            
            # 断开连接
            result = ppt.disconnect()
            print(f"   Disconnect: {json.dumps(result, ensure_ascii=False)}")
        
        print("   ✓ 永中简报测试完成")
        return True
        
    except Exception as e:
        print(f"   ✗ 测试失败: {e}")
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("永中 Office Windows COM 桥接层测试")
    print("=" * 60)
    
    results = []
    results.append(test_word())
    results.append(test_excel())
    results.append(test_powerpoint())
    
    print("\n" + "=" * 60)
    print("测试完成！")
    print("=" * 60)
    print(f"\n成功: {sum(results)}/{len(results)}")
    print("\n请检查以下文件是否生成：")
    print("  - E:\\office\\MCP\\test_yozo_word.docx")
    print("  - E:\\office\\MCP\\test_yozo_excel.xlsx")
    print("  - E:\\office\\MCP\\test_yozo_ppt.pptx")
    print("\n按 Enter 键退出...")
    input()
