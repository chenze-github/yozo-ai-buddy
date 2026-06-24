"""
永中 Office Linux 桥接层 - 基础类
通过 subprocess 调用 Java 适配器
"""

import subprocess
import json
import threading
from typing import Dict, Any, Optional


class YozoLinuxBaseBridge:
    """永中 Office Linux 桥接层基类 - 通过 Java 适配器调用"""
    
    def __init__(self, app_name: str, java_adapter_path: Optional[str] = None):
        """
        初始化桥接层
        
        Args:
            app_name: 应用名称
            java_adapter_path: Java 适配器 JAR 文件路径
        """
        self.app_name = app_name
        self.java_adapter_path = java_adapter_path or self._find_java_adapter()
        self.java_process = None
        self.connected = False
        
        # 用于线程安全通信
        self._lock = threading.Lock()
    
    def _find_java_adapter(self) -> str:
        """查找 Java 适配器 JAR 文件"""
        import os
        
        # 可能路径
        possible_paths = [
            "java_adapter/target/yozo-office-adapter-1.0.0.jar",
            "/opt/yozo/java_adapter/target/yozo-office-adapter-1.0.0.jar",
            os.path.join(os.path.dirname(__file__), "../../java_adapter/target/yozo-office-adapter-1.0.0.jar")
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                return path
        
        raise FileNotFoundError(
            f"未找到 Java 适配器 JAR 文件。请先编译 Java 项目：\n"
            f"cd java_adapter && mvn package\n"
            f"搜索路径：{possible_paths}"
        )
    
    def _start_java_adapter(self) -> None:
        """启动 Java 适配器进程"""
        if self.java_process and self.java_process.poll() is None:
            return  # 已经在运行
        
        try:
            # 启动 Java 进程
            self.java_process = subprocess.Popen(
                ["java", "-jar", self.java_adapter_path],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1  # 行缓冲
            )
            
            # 检查是否成功启动
            if self.java_process.poll() is not None:
                raise RuntimeError("Java 适配器启动失败")
            
            print(f"[YozoLinux] Java 适配器已启动 (PID: {self.java_process.pid})")
            
        except Exception as e:
            raise RuntimeError(f"无法启动 Java 适配器：{str(e)}")
    
    def _stop_java_adapter(self) -> None:
        """停止 Java 适配器进程"""
        if self.java_process and self.java_process.poll() is None:
            try:
                # 发送 exit 命令
                self._send_command("exit", {})
                
                # 等待进程结束
                self.java_process.wait(timeout=5)
                
            except Exception:
                # 强制终止
                self.java_process.terminate()
                self.java_process.wait(timeout=5)
            
            self.java_process = None
            print("[YozoLinux] Java 适配器已停止")
    
    def _send_command(self, action: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        发送命令到 Java 适配器并接收响应
        
        Args:
            action: 操作名称
            params: 参数
        
        Returns:
            JSON 响应
        """
        with self._lock:
            # 确保 Java 适配器已启动
            if not self.java_process or self.java_process.poll() is not None:
                self._start_java_adapter()
            
            # 构造请求
            request = {
                "action": action,
                "params": params
            }
            
            # 发送请求
            request_json = json.dumps(request)
            self.java_process.stdin.write(request_json + "\n")
            self.java_process.stdin.flush()
            
            # 读取响应
            response_line = self.java_process.stdout.readline()
            if not response_line:
                raise RuntimeError("Java 适配器未返回响应")
            
            response = json.loads(response_line)
            
            # 检查错误
            if response.get("status") == "error":
                raise RuntimeError(response.get("error", "未知错误"))
            
            return response
    
    def connect(self, app: str) -> Dict[str, Any]:
        """连接到永中 Office 应用"""
        try:
            response = self._send_command("connect", {"app": app})
            self.connected = True
            return response
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def disconnect(self, app: str) -> Dict[str, Any]:
        """断开连接"""
        try:
            response = self._send_command("disconnect", {"app": app})
            self.connected = False
            return response
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def check_connection(self) -> bool:
        """检查连接状态"""
        if not self.connected:
            raise Exception(f"未连接到 {self.app_name}，请先调用 connect()")
        return True
    
    def __del__(self):
        """析构函数 - 确保 Java 适配器被停止"""
        self._stop_java_adapter()
