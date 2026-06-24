"""
LibreOffice Writer 桥接层 — 通过 UNO API 操作 LibreOffice Writer（相当于 Microsoft Word）
"""

import uno
from com.sun.star.beans import PropertyValue
from .libreoffice_base import LibreOfficeBase


class WriterBridge(LibreOfficeBase):
    """LibreOffice Writer UNO 自动化桥接层"""
    
    def __init__(self):
        super().__init__()
        self._document = None
    
    # ==================== 文档操作 ====================
    
    def create_new_document(self) -> dict:
        """创建新文档"""
        desktop = self.get_desktop()
        self._document = desktop.loadComponentFromURL(
            "private:factory/swriter",
            "_blank",
            0,
            ()
        )
        return {"created": True, "name": self._document.getTitle()}
    
    def open_document(self, file_path: str) -> dict:
        """打开已有文档"""
        desktop = self.get_desktop()
        url = self._path_to_url(file_path)
        
        self._document = desktop.loadComponentFromURL(
            url,
            "_blank",
            0,
            ()
        )
        return {"opened": True, "name": self._document.getTitle()}
    
    def save_document(self) -> dict:
        """保存当前文档"""
        if self._document:
            self._document.store()
            return {"saved": True, "name": self._document.getTitle()}
        return {"saved": False, "error": "没有打开的文档"}
    
    def save_document_as(self, file_path: str) -> dict:
        """将当前文档另存为指定路径"""
        if self._document:
            url = self._path_to_url(file_path)
            self._document.storeToURL(url, ())
            return {"saved": True, "name": self._document.getTitle(), "path": file_path}
        return {"saved": False, "error": "没有打开的文档"}
    
    def get_document_info(self) -> dict:
        """获取当前文档的元数据"""
        if not self._document:
            return {"error": "没有打开的文档"}
        
        # 获取文档统计信息
        stats = self._document.getDocumentProperties()
        
        return {
            "name": self._document.getTitle(),
            "path": self._document.getLocation(),
            "saved": not self._document.isModified(),
            "word_count": self._get_word_count(),
            "page_count": self._get_page_count(),
            "paragraph_count": self._get_paragraph_count(),
        }
    
    # ==================== 内容读取 ====================
    
    def get_full_content(self) -> str:
        """获取文档的全部文本内容"""
        if not self._document:
            return ""
        
        text = self._document.getText()
        return text.getString()
    
    def get_paragraphs(self, max_count: int = 100) -> list:
        """获取所有段落"""
        if not self._document:
            return []
        
        text = self._document.getText()
        cursor = text.createTextCursor()
        
        paragraphs = []
        # 遍历段落
        # 注意：UNO API 的段落遍历较复杂，这里提供简化版本
        try:
            enum = text.createEnumeration()
            count = 0
            while enum.hasMoreElements() and count < max_count:
                elem = enum.nextElement()
                if elem.supportsService("com.sun.star.text.Paragraph"):
                    paragraphs.append({
                        "index": count + 1,
                        "text": elem.getString(),
                    })
                    count += 1
        except Exception:
            pass
        
        return paragraphs
    
    def get_selected_text(self) -> str:
        """获取当前选中的文本"""
        if not self._document:
            return ""
        
        controller = self._document.getCurrentController()
        selection = controller.getSelection()
        
        if selection:
            return selection.getString()
        return ""
    
    # ==================== 内容写入 ====================
    
    def insert_text(self, text: str, position: str = "cursor") -> dict:
        """
        插入文本
        position: cursor=光标处, end=文档末尾, new_paragraph=新段落
        """
        if not self._document:
            return {"inserted": False, "error": "没有打开的文档"}
        
        text_obj = self._document.getText()
        
        if position == "end":
            cursor = text_obj.createTextCursor()
            cursor.gotoEnd(False)
            cursor.setString(text)
        elif position == "new_paragraph":
            text_obj.insertString(text_obj.getEnd(), "\n" + text, 0)
        else:  # cursor
            controller = self._document.getCurrentController()
            selection = controller.getSelection()
            if selection:
                selection.getString()  # 获取当前选择
                # 插入文本
                if hasattr(selection, 'setString'):
                    selection.setString(text)
                else:
                    text_obj.insertString(selection.getRange(), text, 0)
        
        return {"inserted": True, "text": text, "position": position}
    
    def replace_text(self, find_text: str, replace_text: str) -> dict:
        """查找并替换文本"""
        if not self._document:
            return {"replaced": False, "error": "没有打开的文档"}
        
        # 使用搜索描述符
        search_desc = self._document.createSearchDescriptor()
        search_desc.setSearchString(find_text)
        
        # 执行搜索
        found = self._document.findFirst(search_desc)
        count = 0
        
        while found:
            found.setString(replace_text)
            count += 1
            found = self._document.findNext(found.getEnd(), search_desc)
        
        return {"replaced": True, "find": find_text, "replace": replace_text, "count": count}
    
    def set_text_format(self, bold: bool = None, italic: bool = None, 
                       font_size: int = None, font_name: str = None) -> dict:
        """设置选中文本的格式"""
        if not self._document:
            return {"formatted": False, "error": "没有打开的文档"}
        
        controller = self._document.getCurrentController()
        selection = controller.getSelection()
        
        if not selection:
            return {"formatted": False, "error": "没有选中的文本"}
        
        changes = {}
        
        try:
            char_props = selection.CharProperties if hasattr(selection, 'CharProperties') else None
            
            if bold is not None:
                selection.setPropertyValue("CharWeight", 150 if bold else 100)
                changes["bold"] = bold
            
            if italic is not None:
                selection.setPropertyValue("CharPosture", 1 if italic else 0)
                changes["italic"] = italic
            
            if font_size is not None:
                selection.setPropertyValue("CharHeight", font_size)
                changes["font_size"] = font_size
            
            if font_name is not None:
                selection.setPropertyValue("CharFontName", font_name)
                changes["font_name"] = font_name
                
        except Exception as e:
            return {"formatted": False, "error": str(e)}
        
        return {"formatted": True, "changes": changes}
    
    # ==================== 表格操作 ====================
    
    def get_table_count(self) -> int:
        """获取文档中表格数量"""
        if not self._document:
            return 0
        
        tables = self._document.getTextTables()
        return tables.getCount()
    
    def get_table_data(self, index: int) -> dict:
        """获取指定表格的数据"""
        if not self._document:
            return {"error": "没有打开的文档"}
        
        tables = self._document.getTextTables()
        if index < 0 or index >= tables.getCount():
            return {"error": "表格索引超出范围"}
        
        table = tables.getByIndex(index)
        rows = table.getRows().getCount()
        cols = table.getColumns().getCount()
        
        data = []
        for r in range(rows):
            row_data = []
            for c in range(cols):
                cell = table.getCellByPosition(c, r)
                row_data.append(cell.getString())
            data.append(row_data)
        
        return {
            "index": index,
            "rows": rows,
            "columns": cols,
            "data": data,
        }
    
    # ==================== 辅助方法 ====================
    
    def _path_to_url(self, path: str) -> str:
        """将文件路径转换为 URL 格式"""
        import os
        path = os.path.abspath(path)
        return "file://" + path.replace("\\", "/")
    
    def _get_word_count(self) -> int:
        """获取字数统计（简化版本）"""
        try:
            stats = self._document.getDocumentProperties()
            # LibreOffice 的统计信息存储在文档属性中
            # 这里提供一个简化实现
            text = self.get_full_content()
            return len(text.split())
        except Exception:
            return 0
    
    def _get_page_count(self) -> int:
        """获取页数（简化版本）"""
        try:
            # 需要访问文档的页面设置
            # 这里提供简化实现
            return 1
        except Exception:
            return 0
    
    def _get_paragraph_count(self) -> int:
        """获取段落数"""
        try:
            paragraphs = self.get_paragraphs(max_count=10000)
            return len(paragraphs)
        except Exception:
            return 0
