"""
永中文字 (WPS) Windows COM 桥接层
"""

from typing import Dict, Any, List, Optional
from .yozo_win_base import YozoWinBaseBridge


class YozoWinWordBridge(YozoWinBaseBridge):
    """永中文字 (WPS) Windows COM 桥接层"""
    
    def __init__(self):
        # 使用正确的永中文字 ProgID
        super().__init__(app_name="永中文字 (WPS)", prog_id="YozoWP.Application")
    
    # ==================== 文档操作 ====================
    
    def create_new_document(self) -> Dict[str, Any]:
        """创建新文档"""
        self.check_connection()
        try:
            # 永中 Office 的 COM API 可能类似于 Microsoft Word
            # 需要根据实际 API 调整
            doc = self.app.Documents.Add()
            return {
                "success": True,
                "name": doc.Name,
                "path": doc.Path if hasattr(doc, "Path") else ""
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"创建文档失败: {str(e)}",
                "hint": "请参考永中 Office VBA 文档调整 API 调用"
            }
    
    def open_document(self, file_path: str) -> Dict[str, Any]:
        """打开文档"""
        self.check_connection()
        try:
            doc = self.app.Documents.Open(file_path)
            return {
                "success": True,
                "name": doc.Name,
                "path": doc.Path
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def save_document(self) -> Dict[str, Any]:
        """保存文档"""
        self.check_connection()
        try:
            doc = self.app.ActiveDocument
            doc.Save()
            return {
                "success": True,
                "name": doc.Name,
                "full_name": doc.FullName if hasattr(doc, "FullName") else ""
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def save_document_as(self, file_path: str) -> Dict[str, Any]:
        """另存为"""
        self.check_connection()
        try:
            doc = self.app.ActiveDocument
            # 永中 Office 可能使用 SaveAs 或 SaveAs2 方法
            doc.SaveAs(file_path)
            return {
                "success": True,
                "name": doc.Name,
                "full_name": file_path
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ==================== 内容操作 ====================
    
    def insert_text(self, text: str) -> Dict[str, Any]:
        """插入文本（光标位置）"""
        self.check_connection()
        try:
            selection = self.app.Selection
            selection.TypeText(text)
            return {"success": True, "inserted": text}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def insert_text_at_cursor(self, text: str) -> Dict[str, Any]:
        """插入文本（光标位置）- 兼容方法名"""
        return self.insert_text(text)
    
    def insert_text_at_end(self, text: str) -> Dict[str, Any]:
        """在文档末尾插入文本"""
        self.check_connection()
        try:
            doc = self.app.ActiveDocument
            rng = doc.Content
            rng.Collapse(0)  # 折叠到末尾 (wdCollapseEnd=0)
            rng.Text = text
            return {"success": True, "inserted": text}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def insert_paragraph(self, text: str) -> Dict[str, Any]:
        """插入新段落"""
        self.check_connection()
        try:
            sel = self.app.Selection
            sel.TypeParagraph()
            sel.TypeText(text)
            return {"success": True, "inserted": text}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_active_document_info(self) -> Dict[str, Any]:
        """获取活动文档信息"""
        self.check_connection()
        try:
            doc = self.app.ActiveDocument
            return {
                "success": True,
                "name": doc.Name,
                "path": doc.Path if hasattr(doc, "Path") else "",
                "full_name": doc.FullName if hasattr(doc, "FullName") else "",
                "page_count": doc.ComputeStatistics(2) if hasattr(doc, "ComputeStatistics") else 0,
                "word_count": doc.ComputeStatistics(0) if hasattr(doc, "ComputeStatistics") else 0,
                "paragraph_count": doc.Paragraphs.Count if hasattr(doc, "Paragraphs") else 0,
                "table_count": doc.Tables.Count if hasattr(doc, "Tables") else 0,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_content_range(self, start: int, end: int) -> str:
        """获取指定范围的文本"""
        self.check_connection()
        try:
            doc = self.app.ActiveDocument
            rng = doc.Range(start, end)
            return rng.Text
        except Exception as e:
            return f"Error: {str(e)}"
    
    def get_all_paragraphs(self, max_count: int = 100) -> list:
        """获取所有段落"""
        self.check_connection()
        try:
            doc = self.app.ActiveDocument
            paragraphs = []
            for i in range(1, min(doc.Paragraphs.Count, max_count) + 1):
                para = doc.Paragraphs(i)
                text = para.Range.Text.rstrip("\r\n")
                paragraphs.append({
                    "index": i,
                    "text": text,
                    "style": para.Style.NameLocal if hasattr(para.Style, "NameLocal") else str(para.Style),
                })
            return paragraphs
        except Exception as e:
            return [{"error": str(e)}]
    
    def get_selection_format(self) -> Dict[str, Any]:
        """获取选中文本的格式"""
        self.check_connection()
        try:
            sel = self.app.Selection
            font = sel.Font
            return {
                "success": True,
                "bold": font.Bold,
                "italic": font.Italic,
                "font_size": font.Size,
                "font_name": font.Name,
                "color": font.Color if hasattr(font, "Color") else 0,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def replace_text(self, find_text: str, replace_text: str) -> Dict[str, Any]:
        """查找并替换文本"""
        self.check_connection()
        try:
            find_obj = self.app.Selection.Find
            find_obj.ClearFormatting()
            find_obj.Text = find_text
            find_obj.Replacement.ClearFormatting()
            find_obj.Replacement.Text = replace_text
            find_obj.Execute(Replace=2)  # wdReplaceAll=2
            return {"success": True, "find": find_text, "replace": replace_text}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_full_content(self) -> Dict[str, Any]:
        """获取文档全部内容"""
        self.check_connection()
        try:
            doc = self.app.ActiveDocument
            # 永中 Office 可能使用 Content 或 Range 对象
            content = doc.Content.Text
            return {
                "success": True,
                "content": content,
                "length": len(content)
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_selected_text(self) -> Dict[str, Any]:
        """获取选中文本"""
        self.check_connection()
        try:
            selection = self.app.Selection
            text = selection.Text
            return {"success": True, "text": text}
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
            selection = self.app.Selection
            font = selection.Font
            
            if bold is not None:
                font.Bold = bold
            if italic is not None:
                font.Italic = italic
            if font_size is not None:
                font.Size = font_size
            if font_name is not None:
                font.Name = font_name
            if color is not None:
                # 颜色格式可能需要调整 (RGB, hex, 或预定义常量)
                font.Color = self._parse_color(color)
            
            return {"success": True, "applied": True}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _parse_color(self, color: str) -> int:
        """解析颜色值（需要根据永中Office实际调整）"""
        # Microsoft Word 使用 RGB 整数值
        # 永中 Office 可能使用相同格式或其他格式
        color_map = {
            "red": 255,
            "green": 32768,
            "blue": 16711680,
            "black": 0,
            "white": 16777215
        }
        if color.lower() in color_map:
            return color_map[color.lower()]
        
        # 尝试解析十六进制颜色
        try:
            if color.startswith("#"):
                color = color[1:]
            return int(color, 16)
        except ValueError:
            return 0  # 默认黑色
    
    # ==================== 表格操作 ====================
    
    def get_table_count(self) -> Dict[str, Any]:
        """获取文档中表格数量"""
        self.check_connection()
        try:
            doc = self.app.ActiveDocument
            count = doc.Tables.Count
            return {"success": True, "count": count}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_table_data(self, table_index: int) -> Dict[str, Any]:
        """获取指定表格的数据"""
        self.check_connection()
        try:
            doc = self.app.ActiveDocument
            table = doc.Tables(table_index)
            
            row_count = table.Rows.Count
            col_count = table.Columns.Count
            
            data = []
            for i in range(1, row_count + 1):
                row = []
                for j in range(1, col_count + 1):
                    cell_text = table.Cell(i, j).Range.Text
                    # 移除单元格末尾的特殊字符
                    cell_text = cell_text.rstrip("\r\a")
                    row.append(cell_text)
                data.append(row)
            
            return {
                "success": True,
                "data": data,
                "rows": row_count,
                "cols": col_count
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ==================== 文档管理 ====================
    
    def list_open_documents(self) -> Dict[str, Any]:
        """列出所有打开的文档"""
        self.check_connection()
        try:
            docs = []
            for i in range(1, self.app.Documents.Count + 1):
                doc = self.app.Documents(i)
                docs.append({
                    "name": doc.Name,
                    "path": doc.Path,
                    "full_name": doc.FullName if hasattr(doc, "FullName") else ""
                })
            return {"success": True, "documents": docs, "count": len(docs)}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def activate_document(self, name: str) -> Dict[str, Any]:
        """激活指定文档"""
        self.check_connection()
        try:
            doc = self.app.Documents(name)
            doc.Activate()
            return {"success": True, "activated": name}
        except Exception as e:
            return {"success": False, "error": str(e)}
