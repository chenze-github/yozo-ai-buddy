"""
LibreOffice UNO 基础连接管理
提供跨平台的 LibreOffice 连接和文档操作基础功能
"""

import os
import subprocess
import time
import uno
from com.sun.star.beans import PropertyValue
from com.sun.star.connection import NoConnectException
from com.sun.star.uno import Exception as UnoException

# 尝试导入 uno 相关模块
try:
    from com.sun.star.bridge.UnoUrlResolver import impl_getImplementationFactory
except ImportError:
    pass


class LibreOfficeBase:
    """LibreOffice UNO API 基础类"""
    
    def __init__(self):
        self._ctx = None
        self._desktop = None
        self._process = None
        
    def connect(self, host="localhost", port=2002) -> bool:
        """
        连接到 LibreOffice 实例
        如果没有运行中的实例，则启动一个新的
        """
        try:
            # 尝试连接到已有的 LibreOffice 实例
            self._ctx = self._get_context(host, port)
            self._desktop = self._ctx.ServiceManager.createInstanceWithContext(
                "com.sun.star.frame.Desktop", self._ctx
            )
            return True
        except Exception:
            try:
                # 启动新的 LibreOffice 实例
                self._start_libreoffice(port)
                time.sleep(3)  # 等待 LibreOffice 启动
                
                # 重新连接
                self._ctx = self._get_context(host, port)
                self._desktop = self._ctx.ServiceManager.createInstanceWithContext(
                    "com.sun.star.frame.Desktop", self._ctx
                )
                return True
            except Exception as e:
                print(f"无法连接到 LibreOffice: {e}")
                return False
    
    def _get_context(self, host, port):
        """获取 UNO 上下文"""
        # 创建解析器
        resolver = uno.getComponentContext().ServiceManager.createInstanceWithContext(
            "com.sun.star.bridge.UnoUrlResolver", uno.getComponentContext()
        )
        
        # 连接到 LibreOffice
        url = f"uno:socket,host={host},port={port};urp;StarOffice.ComponentContext"
        ctx = resolver.resolve(url)
        return ctx
    
    def _start_libreoffice(self, port=2002):
        """启动 LibreOffice 进程（监听 UNO 连接）"""
        # 查找 LibreOffice 可执行文件
        soffice_paths = [
            "libreoffice",
            "/usr/bin/libreoffice",
            "/opt/libreoffice/program/soffice",
            "soffice",
        ]
        
        soffice = None
        for path in soffice_paths:
            try:
                subprocess.run([path, "--version"], capture_output=True, check=True)
                soffice = path
                break
            except (subprocess.CalledProcessError, FileNotFoundError):
                continue
                
        if not soffice:
            raise RuntimeError("未找到 LibreOffice，请确认已安装")
        
        # 启动 LibreOffice（监听 UNO 连接）
        cmd = [
            soffice,
            "--accept=socket,host=localhost,port={};urp;StarOffice.ServiceManager".format(port),
            "--norestore",
            "--nologo",
            "--headless",  # 无界面模式（可选）
        ]
        
        self._process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
    def get_desktop(self):
        """获取 Desktop 对象"""
        if self._desktop is None:
            raise RuntimeError("未连接到 LibreOffice，请先调用 connect()")
        return self._desktop
    
    def create_property(self, name, value):
        """创建 PropertyValue 对象"""
        prop = PropertyValue()
        prop.Name = name
        prop.Value = value
        return prop
    
    def create_properties(self, **kwargs):
        """批量创建 PropertyValue 对象"""
        return [self.create_property(k, v) for k, v in kwargs.items()]
    
    def close(self):
        """关闭连接"""
        if self._process:
            self._process.terminate()
            self._process = None
        self._ctx = None
        self._desktop = None
