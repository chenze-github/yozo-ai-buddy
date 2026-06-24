"""
LibreOffice Calc 桥接层 — 通过 UNO API 操作 LibreOffice Calc（相当于 Microsoft Excel）
"""

import uno
from com.sun.star.beans import PropertyValue
from .libreoffice_base import LibreOfficeBase


class CalcBridge(LibreOfficeBase):
    """LibreOffice Calc UNO 自动化桥接层"""
    
    def __init__(self):
        super().__init__()
        self._document = None
    
    # ==================== 工作簿操作 ====================
    
    def create_new_workbook(self) -> dict:
        """创建新工作簿"""
        desktop = self.get_desktop()
        self._document = desktop.loadComponentFromURL(
            "private:factory/calc",
            "_blank",
            0,
            ()
        )
        return {"created": True, "name": self._document.getTitle()}
    
    def open_workbook(self, file_path: str) -> dict:
        """打开已有工作簿"""
        desktop = self.get_desktop()
        url = self._path_to_url(file_path)
        
        self._document = desktop.loadComponentFromURL(
            url,
            "_blank",
            0,
            ()
        )
        return {"opened": True, "name": self._document.getTitle()}
    
    def save_workbook(self) -> dict:
        """保存当前工作簿"""
        if self._document:
            self._document.store()
            return {"saved": True, "name": self._document.getTitle()}
        return {"saved": False, "error": "没有打开的工作簿"}
    
    def save_workbook_as(self, file_path: str) -> dict:
        """将当前工作簿另存为指定路径"""
        if self._document:
            url = self._path_to_url(file_path)
            self._document.storeToURL(url, ())
            return {"saved": True, "name": self._document.getTitle(), "path": file_path}
        return {"saved": False, "error": "没有打开的工作簿"}
    
    def get_workbook_info(self) -> dict:
        """获取当前工作簿信息"""
        if not self._document:
            return {"error": "没有打开的工作簿"}
        
        sheets = self._document.getSheets()
        
        return {
            "name": self._document.getTitle(),
            "path": self._document.getLocation(),
            "saved": not self._document.isModified(),
            "sheets_count": sheets.getCount(),
            "active_sheet": self._get_active_sheet_name(),
        }
    
    def get_sheet_names(self) -> list:
        """获取所有工作表名称"""
        if not self._document:
            return []
        
        sheets = self._document.getSheets()
        names = []
        for i in range(sheets.getCount()):
            sheet = sheets.getByIndex(i)
            names.append(sheet.getName())
        return names
    
    def activate_sheet(self, sheet_name: str) -> bool:
        """激活指定工作表"""
        if not self._document:
            return False
        
        try:
            sheets = self._document.getSheets()
            sheet = sheets.getByName(sheet_name)
            self._document.getCurrentController().setActiveSheet(sheet)
            return True
        except Exception:
            return False
    
    # ==================== 数据读取 ====================
    
    def get_cell_value(self, cell_address: str, sheet_name: str = None) -> any:
        """读取单个单元格的值"""
        sheet = self._get_sheet(sheet_name)
        if not sheet:
            return None
        
        # 解析单元格地址（如 "A1", "B5"）
        cell = self._get_cell(sheet, cell_address)
        if cell:
            return cell.getValue() if cell.getType() == 1 else cell.getFormula()
        return None
    
    def get_range_data(self, range_address: str, sheet_name: str = None) -> dict:
        """读取指定区域的数据"""
        sheet = self._get_sheet(sheet_name)
        if not sheet:
            return {"error": "工作表不存在"}
        
        try:
            # 获取区域
            range_obj = sheet.getCellRangeByName(range_address)
            
            # 获取数据
            data = []
            rows = range_obj.getRows().getCount()
            cols = range_obj.getColumns().getCount()
            
            for r in range(rows):
                row_data = []
                for c in range(cols):
                    cell = range_obj.getCellByPosition(c, r)
                    value = cell.getValue() if cell.getType() == 1 else cell.getFormula()
                    row_data.append(value if value else "")
                data.append(row_data)
            
            return {
                "range": range_address,
                "rows": rows,
                "columns": cols,
                "data": data,
            }
        except Exception as e:
            return {"error": str(e)}
    
    def get_selected_data(self) -> dict:
        """获取当前选中的单元格数据"""
        if not self._document:
            return {"error": "没有打开的工作簿"}
        
        controller = self._document.getCurrentController()
        selection = controller.getSelection()
        
        if selection:
            rows = selection.getRows().getCount()
            cols = selection.getColumns().getCount()
            
            data = []
            for r in range(rows):
                row_data = []
                for c in range(cols):
                    cell = selection.getCellByPosition(c, r)
                    value = cell.getValue() if cell.getType() == 1 else cell.getFormula()
                    row_data.append(value if value else "")
                data.append(row_data)
            
            return {
                "range": "selected",
                "rows": rows,
                "columns": cols,
                "data": data,
            }
        
        return {"error": "没有选中的单元格"}
    
    # ==================== 数据写入 ====================
    
    def write_cell(self, cell_address: str, value: any, sheet_name: str = None) -> dict:
        """写入单个单元格"""
        sheet = self._get_sheet(sheet_name)
        if not sheet:
            return {"written": False, "error": "工作表不存在"}
        
        try:
            cell = self._get_cell(sheet, cell_address)
            if cell:
                if isinstance(value, (int, float)):
                    cell.setValue(value)
                elif isinstance(value, str) and value.startswith("="):
                    # 公式
                    cell.setFormula(value)
                else:
                    cell.setFormula(str(value))
                
                return {"written": True, "cell": cell_address, "value": value}
        except Exception as e:
            return {"written": False, "error": str(e)}
        
        return {"written": False, "error": "无法写入单元格"}
    
    def write_range(self, range_address: str, data: list, sheet_name: str = None) -> dict:
        """批量写入区域数据"""
        sheet = self._get_sheet(sheet_name)
        if not sheet:
            return {"written": False, "error": "工作表不存在"}
        
        try:
            range_obj = sheet.getCellRangeByName(range_address)
            rows = len(data)
            cols = max(len(row) for row in data) if data else 1
            
            # 调整区域大小
            range_obj = sheet.getCellRangeByPosition(0, 0, cols-1, rows-1)
            
            for r in range(rows):
                for c in range(len(data[r])):
                    cell = range_obj.getCellByPosition(c, r)
                    value = data[r][c]
                    
                    if isinstance(value, (int, float)):
                        cell.setValue(value)
                    elif isinstance(value, str) and value.startswith("="):
                        cell.setFormula(value)
                    else:
                        cell.setFormula(str(value) if value else "")
            
            return {"written": True, "range": range_address, "rows": rows, "columns": cols}
        except Exception as e:
            return {"written": False, "error": str(e)}
    
    def write_formula(self, cell_address: str, formula: str, sheet_name: str = None) -> dict:
        """写入公式"""
        return self.write_cell(cell_address, formula, sheet_name)
    
    # ==================== 格式设置 ====================
    
    def format_range(self, range_address: str, bold: bool = None,
                     font_size: int = None, font_name: str = None,
                     number_format: str = None, background_color: int = None,
                     sheet_name: str = None) -> dict:
        """设置区域格式"""
        sheet = self._get_sheet(sheet_name)
        if not sheet:
            return {"formatted": False, "error": "工作表不存在"}
        
        try:
            range_obj = sheet.getCellRangeByName(range_address)
            changes = {}
            
            if bold is not None:
                range_obj.setPropertyValue("CharWeight", 150 if bold else 100)
                changes["bold"] = bold
            
            if font_size is not None:
                range_obj.setPropertyValue("CharHeight", font_size)
                changes["font_size"] = font_size
            
            if font_name is not None:
                range_obj.setPropertyValue("CharFontName", font_name)
                changes["font_name"] = font_name
            
            if number_format is not None:
                # LibreOffice 的数字格式设置较复杂
                # 这里提供简化实现
                changes["number_format"] = number_format
            
            if background_color is not None:
                range_obj.setPropertyValue("CellBackColor", background_color)
                changes["background_color"] = background_color
            
            return {"formatted": True, "range": range_address, "changes": changes}
        except Exception as e:
            return {"formatted": False, "error": str(e)}
    
    # ==================== 辅助方法 ====================
    
    def _get_sheet(self, sheet_name: str = None):
        """获取工作表对象"""
        if not self._document:
            return None
        
        if sheet_name:
            sheets = self._document.getSheets()
            try:
                return sheets.getByName(sheet_name)
            except Exception:
                return None
        else:
            # 返回当前活动工作表
            return self._document.getCurrentController().getActiveSheet()
    
    def _get_cell(self, sheet, cell_address: str):
        """根据地址获取单元格对象"""
        try:
            return sheet.getCellRangeByName(cell_address)
        except Exception:
            return None
    
    def _get_active_sheet_name(self) -> str:
        """获取当前活动工作表名称"""
        if not self._document:
            return ""
        
        try:
            sheet = self._document.getCurrentController().getActiveSheet()
            return sheet.getName()
        except Exception:
            return ""
    
    def _path_to_url(self, path: str) -> str:
        """将文件路径转换为 URL 格式"""
        import os
        path = os.path.abspath(path)
        return "file://" + path.replace("\\", "/")
