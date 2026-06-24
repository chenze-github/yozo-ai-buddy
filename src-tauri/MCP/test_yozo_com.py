#!/usr/bin/env python3
"""
最小可测试原型 - Windows COM 连接测试
测试是否能连接到永中 Office
"""

import win32com.client
import sys


def test_yozo_com_connection():
    """
    测试永中 Office COM 连接
    
    功能：
    1. 尝试多个可能的 ProgID
    2. 返回成功连接的 ProgID
    3. 获取应用版本信息
    """
    
    # 可能的永中 Office ProgID 列表
    # 注意：需要根据实际安装调整
    possible_prog_ids = [
        # 永中 Office 可能的 ProgID
        "Yozo.WPS.Application",      # 永中文字
        "Yozo.ET.Application",       # 永中表格
        "Yozo.WPP.Application",       # 永中简报
        
        # 备选 ProgID（如果上述不正确）
        "WPS.Application",
        "ET.Application", 
        "WPP.Application",
        
        # 万能表格/文字/简报（旧名）
        "Kingsoft.WPS.Application",
        "Kingsoft.ET.Application",
        
        # OpenOffice 兼容（如果永中基于 OO）
        "OpenOffice.Writer",
        "OpenOffice.Calc",
        "OpenOffice.Impress",
    ]
    
    print("开始测试永中 Office COM 连接...")
    print("=" * 60)
    
    results = {
        "success": [],
        "failed": []
    }
    
    for prog_id in possible_prog_ids:
        print(f"\n尝试 ProgID: {prog_id}")
        
        try:
            # 方式1：连接到已运行的应用
            try:
                app = win32com.client.GetObject(f"{prog_id}.Application")
                print(f"  ✓ 成功连接到已运行的应用")
                results["success"].append({
                    "prog_id": prog_id,
                    "method": "GetObject",
                    "app": app
                })
                _print_app_info(app, prog_id)
                continue
            except Exception as e1:
                print(f"  ✗ GetObject 失败: {e1}")
            
            # 方式2：启动新应用
            try:
                app = win32com.client.Dispatch(prog_id)
                print(f"  ✓ 成功启动新应用")
                results["success"].append({
                    "prog_id": prog_id,
                    "method": "Dispatch",
                    "app": app
                })
                _print_app_info(app, prog_id)
                continue
            except Exception as e2:
                print(f"  ✗ Dispatch 失败: {e2}")
            
            results["failed"].append(prog_id)
            
        except Exception as e:
            print(f"  ✗ 未知错误: {e}")
            results["failed"].append(prog_id)
    
    # 总结
    print("\n" + "=" * 60)
    print(f"测试完成！")
    print(f"成功: {len(results['success'])} 个")
    print(f"失败: {len(results['failed'])} 个")
    
    if results["success"]:
        print("\n成功的 ProgID：")
        for item in results["success"]:
            print(f"  - {item['prog_id']} (通过 {item['method']})")
        
        print("\n下一步：")
        print("1. 选择上述一个 ProgID")
        print("2. 修改 `bridge/yozo_win_base.py` 中的 ProgID")
        print("3. 运行 `test_yozo_com_api.py` 测试 API")
    else:
        print("\n未能连接到永中 Office。")
        print("可能原因：")
        print("1. 永中 Office 未安装")
        print("2. ProgID 不正确")
        print("3. 永中 Office 不支持 COM 自动化")
        print("\n建议：")
        print("1. 打开注册表编辑器 (regedit)")
        print("2. 搜索 'Yozo' 或 'WPS'")
        print("3. 找到正确的 ProgID")
    
    return results


def _print_app_info(app, prog_id: str):
    """打印应用信息"""
    try:
        # 尝试获取版本信息
        version_attrs = ["Version", "Build", "ProductVersion", "VersionNumber"]
        
        for attr in version_attrs:
            if hasattr(app, attr):
                version = getattr(app, attr)
                print(f"    版本: {version}")
                break
        else:
            print(f"    版本: (无法获取)")
        
        # 尝试设置可见
        if hasattr(app, "Visible"):
            app.Visible = True
            print(f"    已设置为可见")
        
    except Exception as e:
        print(f"    获取信息失败: {e}")


def test_yozo_api(app, prog_id: str):
    """
    测试永中 Office API
    
    在成功连接后，测试基本 API 调用
    """
    print(f"\n测试 {prog_id} 的 API...")
    print("-" * 60)
    
    # 测试创建新文档
    try:
        if "WPS" in prog_id or "Writer" in prog_id:
            # 文字处理
            if hasattr(app, "Documents"):
                doc = app.Documents.Add()
                print(f"  ✓ 创建文档成功: {doc.Name}")
            else:
                print(f"  ? 未找到 Documents 属性")
        
        elif "ET" in prog_id or "Calc" in prog_id:
            # 电子表格
            if hasattr(app, "Workbooks"):
                wb = app.Workbooks.Add()
                print(f"  ✓ 创建工作簿成功: {wb.Name}")
            else:
                print(f"  ? 未找到 Workbooks 属性")
        
        elif "WPP" in prog_id or "Impress" in prog_id:
            # 演示文稿
            if hasattr(app, "Presentations"):
                pres = app.Presentations.Add()
                print(f"  ✓ 创建演示文稿成功: {pres.Name}")
            else:
                print(f"  ? 未找到 Presentations 属性")
                
    except Exception as e:
        print(f"  ✗ API 调用失败: {e}")
        print(f"    可能需要调整 API 调用方式")


if __name__ == "__main__":
    results = test_yozo_com_connection()
    
    # 如果连接成功，测试 API
    if results["success"]:
        print("\n" + "=" * 60)
        choice = input("是否测试 API 调用？(y/n): ")
        
        if choice.lower() == 'y':
            for item in results["success"]:
                test_yozo_api(item["app"], item["prog_id"])
