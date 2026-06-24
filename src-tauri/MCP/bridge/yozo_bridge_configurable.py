"""
永中 Office 桥接层 - 配置驱动版本
通过配置文件定义 API 调用，支持 Windows COM 和 Linux Java
"""

import json
import os
from typing import Dict, Any, Optional


class YozoOfficeBridge:
    """
    永中 Office 桥接层 - 配置驱动
    
    配置文件格式 (yozo_config.json):
    {
        "platform": "windows",  // 或 "linux"
        "apps": {
            "word": {
                "connect": {
                    "method": "com_dispatch",
                    "prog_id": "Yozo.WPS.Application",
                    "startup": ["Visible", "True"]
                },
                "create_new_document": {
                    "method": "call_object",
                    "object": "app",
                    "property": "Documents",
                    "call": "Add"
                }
            }
        }
    }
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        初始化桥接层
        
        Args:
            config_path: 配置文件路径
        """
        self.config = self._load_config(config_path)
        self.platform = self.config.get("platform", "windows")
        self.apps = {}
        
        # 加载配置
        self._init_Apps()
    
    def _load_config(self, config_path: Optional[str]) -> Dict[str, Any]:
        """加载配置文件"""
        if config_path is None:
            # 默认路径
            possible_paths = [
                "yozo_config.json",
                os.path.join(os.path.dirname(__file__), "../yozo_config.json"),
                os.path.join(os.path.dirname(__file__), "../config/yozo_config.json")
            ]
            
            for path in possible_paths:
                if os.path.exists(path):
                    config_path = path
                    break
            
            if config_path is None:
                # 使用默认配置
                return self._default_config()
        
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _default_config(self) -> Dict[str, Any]:
        """默认配置（示例）"""
        return {
            "platform": "windows",
            "apps": {
                "word": {
                    "connect": {
                        "method": "com_dispatch",
                        "prog_id": "Yozo.WPS.Application",
                        "visible": True
                    },
                    "create_new_document": {
                        "method": "call_property_method",
                        "object_path": ["app", "Documents"],
                        "call": "Add"
                    },
                    "insert_text": {
                        "method": "call_property_method",
                        "object_path": ["app", "Selection"],
                        "call": "TypeText",
                        "args": ["{text}"]
                    }
                }
            }
        }
    
    def _init_Apps(self):
        """初始化应用控制器"""
        if self.platform == "windows":
            from .yozo_win_dynamic import YozoWinDynamicBridge
            for app_name in self.config.get("apps", {}):
                self.apps[app_name] = YozoWinDynamicBridge(
                    app_name, 
                    self.config["apps"][app_name]
                )
        else:
            from .yozo_linux_dynamic import YozoLinuxDynamicBridge
            for app_name in self.config.get("apps", {}):
                self.apps[app_name] = YozoLinuxDynamicBridge(
                    app_name,
                    self.config["apps"][app_name]
                )
    
    def call(self, app: str, action: str, **kwargs) -> Dict[str, Any]:
        """
        调用永中 Office 操作
        
        Args:
            app: 应用名称 (word/excel/powerpoint)
            action: 操作名称
            **kwargs: 参数
        
        Returns:
            执行结果
        """
        if app not in self.apps:
            return {
                "success": False,
                "error": f"未知应用: {app}"
            }
        
        return self.apps[app].execute(action, **kwargs)
    
    def get_available_apps(self) -> list:
        """获取可用的应用列表"""
        return list(self.apps.keys())


# ==================== 使用示例 ====================

def example_usage():
    """使用示例"""
    
    # 方式1：使用默认配置
    bridge = YozoOfficeBridge()
    
    # 方式2：使用自定义配置
    # bridge = YozoOfficeBridge("my_yozo_config.json")
    
    # 连接应用
    result = bridge.call("word", "connect")
    print(result)
    
    if result["success"]:
        # 创建新文档
        result = bridge.call("word", "create_new_document")
        print(result)
        
        # 插入文本
        result = bridge.call("word", "insert_text", text="Hello Yozo Office!")
        print(result)


if __name__ == "__main__":
    example_usage()
