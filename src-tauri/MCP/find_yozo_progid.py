#!/usr/bin/env python3
"""
从 CLSID 查找 ProgID
根据 CLSID_Application_V24 查找对应的 ProgID
"""

import winreg
import sys


def find_progid_from_clsid(clsid_name: str):
    """
    根据 CLSID 名称查找 ProgID
    
    Args:
        clsid_name: CLSID 名称（如 "CLSID_Application_V24"）
    
    Returns:
        找到的 ProgID 列表
    """
    
    print(f"查找 CLSID: {clsid_name}")
    print("=" * 60)
    
    results = []
    
    # 可能的 CLSID 路径
    clsid_paths = [
        (winreg.HKEY_CLASSES_ROOT, f"CLSID\\{clsid_name}"),
        (winreg.HKEY_CLASSES_ROOT, f"WOW6432Node\\CLSID\\{clsid_name}"),
    ]
    
    for hkey, path in clsid_paths:
        try:
            key = winreg.OpenKey(hkey, path)
            
            # 读取默认值（通常是 ProgID）
            try:
                default_value = winreg.QueryValue(key, "")
                if default_value:
                    print(f"✓ 找到 ProgID: {default_value}")
                    results.append(default_value)
            except Exception:
                pass
            
            # 查找 ProgID 子键
            try:
                progid_key = winreg.OpenKey(key, "ProgID")
                progid_value = winreg.QueryValue(progid_key, "")
                if progid_value:
                    print(f"✓ 找到 ProgID (子键): {progid_value}")
                    results.append(progid_value)
            except Exception:
                pass
            
            # 列出所有子键
            print(f"\n注册表路径: {path}")
            print("子键:")
            try:
                i = 0
                while True:
                    subkey_name = winreg.EnumKey(key, i)
                    print(f"  - {subkey_name}")
                    
                    # 检查是否是 ProgID
                    if "Application" in subkey_name or "application" in subkey_name:
                        results.append(subkey_name)
                    
                    i += 1
            except Exception:
                pass
            
            winreg.CloseKey(key)
            
        except Exception as e:
            print(f"✗ 未找到: {path} - {e}")
    
    return results


def list_office_progids():
    """列出所有 Office 相关的 ProgID"""
    
    print("=" * 60)
    print("列出所有 Office 相关的 ProgID...")
    print("=" * 60)
    
    # 常见 Office 应用的 ProgID 关键词
    keywords = ["office", "word", "excel", "powerpoint", 
                "wps", "et", "wpp", "yozo", "kingsoft"]
    
    found = []
    
    try:
        # 遍历 HKEY_CLASSES_ROOT 下的所有键
        key = winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "")
        
        i = 0
        while True:
            try:
                subkey_name = winreg.EnumKey(key, i)
                
                # 检查是否包含关键词
                for keyword in keywords:
                    if keyword in subkey_name.lower():
                        # 检查是否有 CLSID 子键（确认是 COM 类）
                        try:
                            subkey = winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, subkey_name)
                            try:
                                clsid = winreg.QueryValue(subkey, "CLSID")
                                print(f"✓ {subkey_name} (CLSID: {clsid})")
                                found.append((subkey_name, clsid))
                            except Exception:
                                # 也可能是 ProgID 本身
                                if "application" in subkey_name.lower():
                                    print(f"? {subkey_name}")
                                    found.append((subkey_name, None))
                            winreg.CloseKey(subkey)
                        except Exception:
                            pass
                        break
                
                i += 1
            except Exception:
                break
        
        winreg.CloseKey(key)
        
    except Exception as e:
        print(f"搜索失败: {e}")
    
    return found


def test_progid(prog_id: str):
    """测试 ProgID 是否可连接"""
    
    print("=" * 60)
    print(f"测试 ProgID: {prog_id}")
    print("-" * 60)
    
    try:
        import win32com.client
        
        # 尝试连接
        try:
            app = win32com.client.GetObject(f"{prog_id}.Application")
            print(f"✓ GetObject 成功！")
            _print_app_details(app)
            return True
        except Exception as e1:
            print(f"✗ GetObject 失败: {e1}")
        
        try:
            app = win32com.client.Dispatch(prog_id)
            print(f"✓ Dispatch 成功！")
            _print_app_details(app)
            return True
        except Exception as e2:
            print(f"✗ Dispatch 失败: {e2}")
        
        return False
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        return False


def _print_app_details(app):
    """打印应用详细信息"""
    try:
        print(f"\n应用对象信息:")
        print(f"  类型: {type(app)}")
        
        # 尝试获取版本
        for attr in ["Version", "Build", "ProductVersion", "VersionNumber"]:
            if hasattr(app, attr):
                print(f"  {attr}: {getattr(app, attr)}")
        
        # 设置为可见
        if hasattr(app, "Visible"):
            app.Visible = True
            print(f"  已设置为可见")
        
    except Exception as e:
        print(f"  获取详情失败: {e}")


if __name__ == "__main__":
    print("永中 Office COM 信息查找工具")
    print("=" * 60)
    
    # 方式1：根据 CLSID 名称查找
    if len(sys.argv) > 1:
        clsid_name = sys.argv[1]
        progids = find_progid_from_clsid(clsid_name)
    else:
        # 使用用户提供的信息
        progids = find_progid_from_clsid("CLSID_Application_V24")
    
    # 方式2：列出所有 Office 相关的 ProgID
    if not progids:
        print("=" * 60)
        print("未找到明确的 ProgID，进行更广泛的搜索...")
        office_progids = list_office_progids()
        
        if office_progids:
            print(f"\n找到 {len(office_progids)} 个可能的 ProgID:")
            for i, (prog_id, clsid) in enumerate(office_progids):
                print(f"  {i+1}. {prog_id}")
            
            choice = input(f"\n是否测试所有找到的 ProgID？(y/n): ")
            if choice.lower() == 'y':
                for prog_id, _ in office_progids:
                    test_progid(prog_id)
    
    # 测试找到的 ProgID
    if progids:
        print("=" * 60)
        print(f"找到 {len(progids)} 个可能的 ProgID，开始测试...")
        
        for prog_id in progids:
            test_progid(prog_id)
    
    print("=" * 60)
    print("查找完成！")
