#!/usr/bin/env python3
"""
精确测试永中 Office COM ProgID
"""

import win32com.client
import sys

# 从注册表搜索结果中找到的永中 Office ProgID
YOZO_PROG_IDS = [
    # 永中文字 (WPS)
    "YozoWP.Application",
    "YozoWP.Document",
    "YozoWP.RongEx",
    
    # 永中表格 (ET)  
    "YozoSS.Application",
    "YozoSS.RongEx",
    "YozoSS.Worksheet",
    
    # 永中简报 (WPP)
    "YozoPG.Application",
    "YozoPG.RongEx",
    "YozoPG.Slide",
    
    # 通用应用对象
    "YoZoffice.Application",
    "YOZOfficeServer.Application",
    "YoZoOAServer.Application",
]

def test_yozo_progids():
    """测试所有永中 Office ProgID"""
    
    print("开始测试永中 Office ProgID...")
    print("=" * 60)
    
    results = {
        "success": [],
        "failed": []
    }
    
    for prog_id in YOZO_PROG_IDS:
        print(f"\n尝试: {prog_id}")
        
        # 方式1: GetObject (连接到已运行实例)
        try:
            app = win32com.client.GetObject(f"{prog_id}.Application")
            print(f"  ✓ GetObject 成功！")
            result = _get_app_details(app, prog_id)
            results["success"].append(result)
            continue
        except Exception as e:
            print(f"  ✗ GetObject 失败: {e}")
        
        # 方式2: Dispatch (启动新实例)
        try:
            app = win32com.client.Dispatch(prog_id)
            print(f"  ✓ Dispatch 成功！")
            result = _get_app_details(app, prog_id)
            results["success"].append(result)
            continue
        except Exception as e:
            print(f"  ✗ Dispatch 失败: {e}")
        
        results["failed"].append(prog_id)
    
    # 总结
    print("\n" + "="*60)
    print(f"测试完成！")
    print(f"成功: {len(results['success'])} 个")
    print(f"失败: {len(results['failed'])} 个")
    
    if results["success"]:
        print(f"\n✅ 成功的 ProgID：")
        for r in results["success"]:
            print(f"  - {r['prog_id']}")
            print(f"    类型: {r['type']}")
            if r.get('version'):
                print(f"    版本: {r['version']}")
        
        print(f"\n📋 下一步：")
        print(f"1. 选择上述一个 ProgID (推荐: {results['success'][0]['prog_id']})")
        print(f"2. 修改 bridge/yozo_win_base.py 中的 ProgID")
        print(f"3. 运行 test_yozo_api.py 测试 API")
    else:
        print(f"\n❌ 未能连接到永中 Office")
        print(f"可能原因：")
        print(f"1. 永中 Office 未安装")
        print(f"2. 永中 Office 不支持 COM 自动化")
        print(f"3. ProgID 格式不正确")
    
    return results


def _get_app_details(app, prog_id: str) -> dict:
    """获取应用详细信息"""
    result = {
        "prog_id": prog_id,
        "app": app,
        "type": str(type(app)),
        "version": None
    }
    
    try:
        # 尝试获取版本信息
        for attr in ["Version", "Build", "ProductVersion", "VersionNumber"]:
            if hasattr(app, attr):
                version = getattr(app, attr)
                result["version"] = version
                print(f"    版本: {version}")
                break
        
        # 尝试设置为可见
        if hasattr(app, "Visible"):
            app.Visible = True
            print(f"    已设置为可见")
        
        # 尝试获取文档/工作簿/演示文稿集合
        collections = ["Documents", "Workbooks", "Presentations", "Documents"]
        for coll in collections:
            if hasattr(app, coll):
                print(f"    找到集合: {coll}")
                break
        
    except Exception as e:
        print(f"    获取详情失败: {e}")
    
    return result


def test_yozo_api(app, prog_id: str):
    """测试永中 Office API"""
    
    print(f"\n测试 {prog_id} 的 API...")
    print("-" * 60)
    
    try:
        # 永中文字
        if "WP" in prog_id or "Word" in prog_id:
            print("检测到永中文字 (WPS)")
            
            # 尝试创建新文档
            if hasattr(app, "Documents"):
                doc = app.Documents.Add()
                print(f"  ✓ 创建文档成功: {doc.Name}")
                
                # 插入文本
                if hasattr(app, "Selection"):
                    app.Selection.TypeText("永中 Office COM 测试")
                    print(f"  ✓ 插入文本成功")
                
                return True
            else:
                print(f"  ? 未找到 Documents 属性")
        
        # 永中表格
        elif "SS" in prog_id or "Excel" in prog_id:
            print("检测到永中表格 (ET)")
            
            # 尝试创建新工作簿
            if hasattr(app, "Workbooks"):
                wb = app.Workbooks.Add()
                print(f"  ✓ 创建工作簿成功: {wb.Name}")
                
                # 写入数据
                if hasattr(app, "ActiveSheet"):
                    sheet = app.ActiveSheet
                    sheet.Range("A1").Value = "永中 Office COM 测试"
                    print(f"  ✓ 写入数据成功")
                
                return True
            else:
                print(f"  ? 未找到 Workbooks 属性")
        
        # 永中简报
        elif "PG" in prog_id or "PowerPoint" in prog_id:
            print("检测到永中简报 (WPP)")
            
            # 尝试创建新演示文稿
            if hasattr(app, "Presentations"):
                pres = app.Presentations.Add()
                print(f"  ✓ 创建演示文稿成功: {pres.Name}")
                return True
            else:
                print(f"  ? 未找到 Presentations 属性")
        
        else:
            print(f"未知应用类型，尝试通用 API...")
            # 尝试列出所有属性
            _list_app_properties(app)
            
    except Exception as e:
        print(f"  ✗ API 调用失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def _list_app_properties(app):
    """列出应用对象的所有属性（用于调试）"""
    print(f"\n应用对象的属性：")
    try:
        for attr in dir(app):
            if not attr.startswith("_"):
                try:
                    value = getattr(app, attr)
                    if not callable(value):
                        print(f"  {attr}: {value}")
                except Exception:
                    pass
    except Exception as e:
        print(f"  列出属性失败: {e}")


if __name__ == "__main__":
    print("永中 Office COM ProgID 精确测试工具")
    print("=" * 60)
    
    results = test_yozo_progids()
    
    # 如果连接成功，测试 API
    if results["success"]:
        print(f"\n{'='*60}")
        choice = input("是否测试 API 调用？(y/n): ")
        
        if choice.lower() == 'y':
            for r in results["success"]:
                test_yozo_api(r["app"], r["prog_id"])
            
            # 保持应用打开
            input(f"\n按 Enter 键退出（应用将关闭）...")
