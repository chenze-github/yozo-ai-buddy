"""
永中文字 (Writer) Linux 桥接层
通过 Java 适配器调用永中 Office
"""

from typing import Dict, Any, Optional
from .yozo_linux_base import YozoLinuxBaseBridge


class YozoLinuxWordBridge(YozoLinuxBaseBridge):
    """永中文字 (Writer) Linux 桥接层"""
    
    def __init__(self, java_adapter_path: Optional[str] = None):
        super().__init__(app_name="永中文字 (Writer)", java_adapter_path=java_adapter_path)
    
    # ==================== 文档操作 ====================
    
    def create_new_document(self) -> Dict[str, Any]:
        """创建新文档"""
        self.check_connection()
        try:
            response = self._send_command("wps.create_new_document", {})
            return {
                "success": True,
                "name": response.get("name", ""),
                "path": response.get("path", "")
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def open_document(self, file_path: str) -> Dict[str, Any]:
        """打开文档"""
        self.check_connection()
        try:
            response = self._send_command("wps.open_document", {"file_path": file_path})
            return {
                "success": True,
                "name": response.get("name", ""),
                "path": response.get("path", "")
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def save_document(self) -> Dict[str, Any]:
        """保存文档"""
        self.check_connection()
        try:
            response = self._send_command("wps.save_document", {})
            return {
                "success": True,
                "name": response.get("name", ""),
                "full_name": response.get("full_name", "")
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def save_document_as(self, file_path: str) -> Dict[str, Any]:
        """另存为"""
        self.check_connection()
        try:
            response = self._send_command("wps.save_document_as", {"file_path": file_path})
            return {
                "success": True,
                "name": response.get("name", ""),
                "full_name": file_path
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ==================== 内容操作 ====================
    
    def insert_text(self, text: str) -> Dict[str, Any]:
        """插入文本"""
        self.check_connection()
        try:
            response = self._send_command("wps.insert_text", {"text": text})
            return {
                "success": True,
                "inserted": text
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_full_content(self) -> Dict[str, Any]:
        """获取文档全部内容"""
        self.check_connection()
        try:
            response = self._send_command("wps.get_full_content", {})
            return {
                "success": True,
                "content": response.get("content", ""),
                "length": response.get("length", 0)
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_selected_text(self) -> Dict[str, Any]:
        """获取选中文本"""
        self.check_connection()
        try:
            response = self._send_command("wps.get_selected_text", {})
            return {
                "success": True,
                "text": response.get("text", "")
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ==================== 格式设置 ====================
    
    def set_selection_format(self,
                            bold: Optional[bool] = None,
                            italic: Optional[bool] = None,
                            font_size: Optional[int] = None,
                            font_name: Optional[str] = None,
                            color: Optional[str] = None) -> Dict[str, Any]:
        """设置选中内容的格式"""
        self.check_connection()
        try:
            params = {}
            if bold is not None:
                params["bold"] = bold
            if italic is not None:
                params["italic"] = italic
            if font_size is not None:
                params["font_size"] = font_size
            if font_name is not None:
                params["font_name"] = font_name
            if color is not None:
                params["color"] = color
            
            response = self._send_command("wps.set_selection_format", params)
            return {
                "success": True,
                "applied": response.get("applied", False)
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ==================== 表格操作 ====================
    
    def get_table_count(self) -> Dict[str, Any]:
        """获取文档中表格数量"""
        self.check_connection()
        try:
            response = self._send_command("wps.get_table_count", {})
            return {
                "success": True,
                "count": response.get("count", 0)
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_table_data(self, table_index: int) -> Dict[str, Any]:
        """获取指定表格的数据"""
        self.check_connection()
        try:
            response = self._send_command("wps.get_table_data", {"table_index": table_index})
            return {
                "success": True,
                "data": response.get("data", []),
                "rows": response.get("rows", 0),
                "cols": response.get("cols", 0)
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ==================== 文档管理 ====================
    
    def list_open_documents(self) -> Dict[str, Any]:
        """列出所有打开的文档"""
        self.check_connection()
        try:
            response = self._send_command("wps.list_open_documents", {})
            return {
                "success": True,
                "documents": response.get("documents", []),
                "count": response.get("count", 0)
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def activate_document(self, name: str) -> Dict[str, Any]:
        """激活指定文档"""
        self.check_connection()
        try:
            response = self._send_command("wps.activate_document", {"name": name})
            return {
                "success": True,
                "activated": name
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ==================== 连接管理 ====================
    
    def connect_to_app(self) -> Dict[str, Any]:
        """连接到永中文字"""
        return self.connect("wps")
    
    def disconnect_from_app(self) -> Dict[str, Any]:
        """断开连接"""
        return self.disconnect("wps")
