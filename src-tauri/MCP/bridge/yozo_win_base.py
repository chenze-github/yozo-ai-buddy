"""
永中 Office Windows COM 桥接层 - 基础类
支持永中文字(WPS)、永中表格(ET)、永中简报(WPP)
"""

import win32com.client
import pythoncom
from typing import Dict, Any, Optional


class YozoWinBaseBridge:
    """永中 Office Windows COM 桥接层基类"""
    
    def __init__(self, app_name: str, prog_id: str):
        """
        初始化桥接层
        
        Args:
            app_name: 应用名称 (如 "WPS", "ET", "WPP")
            prog_id: COM ProgID (需要根据永中Office实际调整)
        """
        self.app_name = app_name
        self.prog_id = prog_id
        self.app = None
        self.connected = False
    
    def connect(self) -> Dict[str, Any]:
        """连接到永中 Office 应用"""
        try:
            # 方法1：尝试连接到已运行的应用实例（推荐）
            # 注意：GetActiveObject 是获取正在运行实例的正确方法
            self.app = win32com.client.GetActiveObject(self.prog_id)
            self.app.Visible = True  # 确保可见
            self.connected = True
            return {
                "success": True,
                "message": f"已连接到运行的 {self.app_name}",
                "version": self._get_version()
            }
        except Exception as e1:
            try:
                # 方法2：尝试 GetObject（某些应用可能需要）
                self.app = win32com.client.GetObject(f"{self.prog_id}")
                self.app.Visible = True
                self.connected = True
                return {
                    "success": True,
                    "message": f"已连接到运行的 {self.app_name} (GetObject)",
                    "version": self._get_version()
                }
            except Exception as e2:
                try:
                    # 方法3：启动新的应用实例
                    self.app = win32com.client.Dispatch(self.prog_id)
                    self.app.Visible = True
                    self.connected = True
                    return {
                        "success": True,
                        "message": f"已启动 {self.app_name}",
                        "version": self._get_version()
                    }
                except Exception as e3:
                    return {
                        "success": False,
                        "error": f"无法连接到 {self.app_name}: {str(e3)}",
                        "hint": "请确认永中 Office 已正确安装，并检查 ProgID 配置"
                    }
    
    def disconnect(self) -> Dict[str, Any]:
        """断开连接"""
        if self.app and self.connected:
            try:
                # 不退出应用，只断开 COM 连接
                self.app = None
                self.connected = False
                return {"success": True, "message": "已断开连接"}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": True, "message": "未连接"}
    
    def _get_version(self) -> str:
        """获取应用版本（需要根据永中Office实际API调整）"""
        try:
            # 永中 Office 可能有不同的版本属性
            # 常见属性: Version, Build, ProductVersion
            if hasattr(self.app, "Version"):
                return self.app.Version
            elif hasattr(self.app, "Build"):
                return self.app.Build
            else:
                return "Unknown"
        except Exception:
            return "Unknown"
    
    def check_connection(self) -> bool:
        """检查连接状态"""
        if not self.connected or not self.app:
            raise Exception(f"未连接到 {self.app_name}，请先调用 connect()")
        return True


# ==================== 永中 Office ProgID 配置 ====================
# 已验证可用的 ProgID (2026-06-23 测试确认)

YOZO_PROG_IDS = {
    "wps": "YozoWP.Application",        # 永中文字 ✓ 已验证
    "et": "YozoSS.Application",          # 永中表格 ✓ 已验证
    "wpp": "YozoPG.Application",         # 永中简报 ✓ 已验证
}

# 备用 ProgID (部分功能可用)
# "wps_doc": "YozoWP.Document",      # 不可用 (无 Documents 属性)
# "et_sheet": "YozoSS.Worksheet",    # 不可用 (无 Workbooks 属性)
# "wpp_slide": "YozoPG.Slide",       # 不可用 (服务器运行失败)
