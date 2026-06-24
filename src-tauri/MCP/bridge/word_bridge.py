"""
Word COM Bridge — 通过 Windows COM 自动化操作 Microsoft Word
"""

import pythoncom
import win32com.client
from typing import Optional, Union, List, Dict, Any


class WordBridge:
    """Microsoft Word COM 自动化桥接层"""

    def __init__(self):
        self._app = None

    # ==================== 连接管理 ====================

    def connect(self) -> bool:
        """连接到正在运行的 Word 实例，如果不存在则新建"""
        try:
            pythoncom.CoInitialize()
            self._app = win32com.client.GetActiveObject("Word.Application")
            self._app.Visible = True
            return True
        except Exception:
            try:
                self._app = win32com.client.Dispatch("Word.Application")
                self._app.Visible = True
                return True
            except Exception:
                return False

    @property
    def app(self):
        if self._app is None:
            if not self.connect():
                raise RuntimeError("无法连接到 Microsoft Word。请确认 Word 已安装且正在运行。")
        return self._app

    @property
    def is_connected(self) -> bool:
        return self._app is not None and self._app.Documents.Count > 0

    # ==================== 文档信息 ====================

    def get_document_count(self) -> int:
        """获取打开的文档数量"""
        return self.app.Documents.Count

    def get_active_document_info(self) -> Dict[str, Any]:
        """获取当前活动文档的元数据"""
        doc = self.app.ActiveDocument
        return {
            "name": doc.Name,
            "full_name": doc.FullName,
            "path": doc.Path,
            "saved": doc.Saved,
            "paragraphs_count": doc.Paragraphs.Count,
            "words_count": doc.Words.Count,
            "characters_count": doc.Characters.Count,
            "pages_count": doc.ComputeStatistics(2),  # wdStatisticPages
            "sections_count": doc.Sections.Count,
            "tables_count": doc.Tables.Count,
        }

    def list_open_documents(self) -> List[Dict[str, str]]:
        """列出所有打开的文档"""
        docs = []
        for i in range(1, self.app.Documents.Count + 1):
            doc = self.app.Documents(i)
            docs.append({
                "index": i,
                "name": doc.Name,
                "full_name": doc.FullName,
                "saved": doc.Saved,
            })
        return docs

    def activate_document(self, document_name: str) -> bool:
        """激活指定名称的文档"""
        for i in range(1, self.app.Documents.Count + 1):
            doc = self.app.Documents(i)
            if doc.Name == document_name:
                doc.Activate()
                return True
        return False

    # ==================== 内容读取 ====================

    def get_full_content(self) -> str:
        """获取活动文档的全部文本内容"""
        return self.app.ActiveDocument.Content.Text

    def get_content_range(self, start: int = 0, end: int = 2000) -> str:
        """获取指定范围的文本内容"""
        content = self.app.ActiveDocument.Content.Text
        return content[start:end]

    def get_paragraph(self, index: int) -> Dict[str, Any]:
        """获取指定索引的段落"""
        doc = self.app.ActiveDocument
        para = doc.Paragraphs(index)
        return {
            "index": index,
            "text": para.Range.Text.strip(),
            "style": para.Style.NameLocal,
            "alignment": para.Alignment,
            "is_bold": para.Range.Bold,
            "font_size": para.Range.Font.Size,
        }

    def get_all_paragraphs(self, max_count: int = 100) -> List[Dict[str, Any]]:
        """获取所有段落"""
        doc = self.app.ActiveDocument
        paragraphs = []
        count = min(doc.Paragraphs.Count, max_count)
        for i in range(1, count + 1):
            para = doc.Paragraphs(i)
            paragraphs.append({
                "index": i,
                "text": para.Range.Text.strip(),
                "style": para.Style.NameLocal,
            })
        return paragraphs

    def get_selected_text(self) -> Optional[str]:
        """获取当前选中的文本"""
        sel = self.app.Selection
        if sel and sel.Text:
            return sel.Text.strip()
        return None

    # ==================== 格式信息 ====================

    def get_selection_format(self) -> Dict[str, Any]:
        """获取选中文本的格式信息"""
        sel = self.app.Selection
        font = sel.Font
        para = sel.ParagraphFormat
        return {
            "text": sel.Text.strip() if sel.Text else "",
            "font_name": font.Name,
            "font_size": font.Size,
            "bold": font.Bold,
            "italic": font.Italic,
            "underline": font.Underline,
            "color": font.Color,
            "alignment": para.Alignment,
            "style": sel.Style.NameLocal if sel.Style else "",
        }

    # ==================== 内容写入 ====================

    def insert_text_at_cursor(self, text: str) -> Dict[str, Any]:
        """在光标位置插入文本"""
        sel = self.app.Selection
        sel.TypeText(text)
        return {"inserted": True, "text": text}

    def insert_text_at_end(self, text: str) -> Dict[str, Any]:
        """在文档末尾插入文本"""
        doc = self.app.ActiveDocument
        end_range = doc.Content
        end_range.Collapse(Direction=0)  # wdCollapseEnd
        end_range.Text = "\n" + text
        return {"inserted": True, "text": text, "position": "end"}

    def insert_paragraph(self, text: str) -> Dict[str, Any]:
        """插入一个新段落"""
        sel = self.app.Selection
        if sel.Text.strip():
            # 在选中后插入
            sel.Collapse(Direction=0)  # wdCollapseEnd
        sel.TypeParagraph()
        sel.TypeText(text)
        return {"inserted": True, "text": text}

    def replace_text(self, find_text: str, replace_text: str) -> Dict[str, Any]:
        """查找并替换文本"""
        doc = self.app.ActiveDocument
        find = doc.Content.Find
        find.Text = find_text
        find.Replacement.Text = replace_text
        find.Forward = True
        find.Wrap = 1  # wdFindContinue
        find.Format = False
        find.MatchCase = False
        find.MatchWholeWord = False

        count = 0
        while find.Execute():
            count += 1
        return {"replaced": True, "find": find_text, "replace": replace_text, "count": count}

    def set_selection_format(
        self,
        bold: Optional[bool] = None,
        italic: Optional[bool] = None,
        font_size: Optional[int] = None,
        font_name: Optional[str] = None,
        color: Optional[int] = None,
    ) -> Dict[str, Any]:
        """设置选中文本的格式"""
        sel = self.app.Selection
        font = sel.Font
        changes = {}
        if bold is not None:
            font.Bold = bold
            changes["bold"] = bold
        if italic is not None:
            font.Italic = italic
            changes["italic"] = italic
        if font_size is not None:
            font.Size = font_size
            changes["font_size"] = font_size
        if font_name is not None:
            font.Name = font_name
            changes["font_name"] = font_name
        if color is not None:
            font.Color = color
            changes["color"] = color
        return {"formatted": True, "changes": changes}

    # ==================== 表格操作 ====================

    def get_table_count(self) -> int:
        """获取文档中表格数量"""
        return self.app.ActiveDocument.Tables.Count

    def get_table_data(self, index: int) -> Dict[str, Any]:
        """获取指定表格的数据"""
        table = self.app.ActiveDocument.Tables(index)
        rows_count = table.Rows.Count
        cols_count = table.Columns.Count
        data = []
        for r in range(1, rows_count + 1):
            row_data = []
            for c in range(1, cols_count + 1):
                cell_text = table.Cell(Row=r, Column=c).Range.Text
                # 去除单元格末尾的换行符
                cell_text = cell_text.replace("\r", "").replace("\x07", "").strip()
                row_data.append(cell_text)
            data.append(row_data)
        return {
            "index": index,
            "rows": rows_count,
            "columns": cols_count,
            "data": data,
        }

    # ==================== 文档操作 ====================

    def save_document(self) -> Dict[str, Any]:
        """保存当前文档"""
        doc = self.app.ActiveDocument
        doc.Save()
        return {"saved": True, "name": doc.Name, "full_name": doc.FullName}

    def save_document_as(self, file_path: str) -> Dict[str, Any]:
        """将当前文档另存为指定路径"""
        doc = self.app.ActiveDocument
        doc.SaveAs(file_path)
        return {"saved": True, "name": doc.Name, "full_name": doc.FullName}

    def create_new_document(self) -> Dict[str, Any]:
        """创建新文档"""
        doc = self.app.Documents.Add()
        doc.Activate()
        return {"created": True, "name": doc.Name}

    def go_to_page(self, page_number: int) -> Dict[str, Any]:
        """跳转到指定页"""
        self.app.Selection.GoTo(What=1, Which=1, Count=page_number)  # wdGoToPage
        return {"page": page_number, "jumped": True}
