"""
永中表格 (ET) Windows COM 桥接层
"""

from typing import Dict, Any, List, Optional
from .yozo_win_base import YozoWinBaseBridge


class YozoWinExcelBridge(YozoWinBaseBridge):
    """永中表格 (ET) Windows COM 桥接层"""
    
    def __init__(self):
        # 使用正确的永中表格 ProgID
        super().__init__(app_name="永中表格 (ET)", prog_id="YozoSS.Application")
    
    # ==================== 工作簿操作 ====================
    
    def create_new_workbook(self) -> Dict[str, Any]:
        """创建新工作簿"""
        self.check_connection()
        try:
            wb = self.app.Workbooks.Add()
            return {
                "success": True,
                "name": wb.Name,
                "path": wb.Path if hasattr(wb, "Path") else ""
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def open_workbook(self, file_path: str) -> Dict[str, Any]:
        """打开工作簿"""
        self.check_connection()
        try:
            wb = self.app.Workbooks.Open(file_path)
            return {
                "success": True,
                "name": wb.Name,
                "path": wb.Path
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def save_workbook(self) -> Dict[str, Any]:
        """保存工作簿"""
        self.check_connection()
        try:
            wb = self.app.ActiveWorkbook
            wb.Save()
            return {
                "success": True,
                "name": wb.Name,
                "full_name": wb.FullName if hasattr(wb, "FullName") else ""
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def save_workbook_as(self, file_path: str) -> Dict[str, Any]:
        """另存为"""
        self.check_connection()
        try:
            wb = self.app.ActiveWorkbook
            wb.SaveAs(file_path)
            return {
                "success": True,
                "name": wb.Name,
                "full_name": file_path
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ==================== 数据操作 ====================
    
    def write_cell(self, cell: str, value: Any) -> Dict[str, Any]:
        """写入单元格"""
        self.check_connection()
        try:
            sheet = self.app.ActiveSheet
            sheet.Range(cell).Value = value
            return {
                "success": True,
                "cell": cell,
                "value": value
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_cell_value(self, cell: str) -> Dict[str, Any]:
        """读取单元格"""
        self.check_connection()
        try:
            sheet = self.app.ActiveSheet
            value = sheet.Range(cell).Value
            return {
                "success": True,
                "cell": cell,
                "value": value
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_range_data(self, range_addr: str) -> Dict[str, Any]:
        """读取范围数据"""
        self.check_connection()
        try:
            sheet = self.app.ActiveSheet
            data = sheet.Range(range_addr).Value
            
            # 转换数据为列表格式
            if data:
                if isinstance(data, tuple):
                    # 多单元格
                    result = []
                    for row in data:
                        if isinstance(row, tuple):
                            result.append(list(row))
                        else:
                            result.append([row])
                    return {
                        "success": True,
                        "data": result,
                        "rows": len(result),
                        "cols": len(result[0]) if result else 0
                    }
                else:
                    # 单单元格
                    return {
                        "success": True,
                        "data": [[data]],
                        "rows": 1,
                        "cols": 1
                    }
            else:
                return {
                    "success": True,
                    "data": [],
                    "rows": 0,
                    "cols": 0
                }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def write_range(self, range_addr: str, data: List[List[Any]]) -> Dict[str, Any]:
        """批量写入范围数据"""
        self.check_connection()
        try:
            sheet = self.app.ActiveSheet
            # 将数据转换为 COM 需要的格式
            # 注意：数据应该是二维数组
            sheet.Range(range_addr).Value = data
            return {
                "success": True,
                "range": range_addr,
                "rows": len(data),
                "cols": len(data[0]) if data else 0
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def write_formula(self, cell: str, formula: str) -> Dict[str, Any]:
        """写入公式"""
        self.check_connection()
        try:
            sheet = self.app.ActiveSheet
            sheet.Range(cell).Formula = formula
            return {
                "success": True,
                "cell": cell,
                "formula": formula
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ==================== 格式设置 ====================
    
    def format_range(self,
                     range_addr: str,
                     bold: Optional[bool] = None,
                     italic: Optional[bool] = None,
                     font_size: Optional[int] = None,
                     font_name: Optional[str] = None,
                     color: Optional[str] = None,
                     bg_color: Optional[str] = None,
                     number_format: Optional[str] = None) -> Dict[str, Any]:
        """设置范围格式"""
        self.check_connection()
        try:
            sheet = self.app.ActiveSheet
            rng = sheet.Range(range_addr)
            font = rng.Font
            
            if bold is not None:
                font.Bold = bold
            if italic is not None:
                font.Italic = italic
            if font_size is not None:
                font.Size = font_size
            if font_name is not None:
                font.Name = font_name
            if color is not None:
                font.Color = self._parse_color(color)
            
            if bg_color is not None:
                rng.Interior.Color = self._parse_color(bg_color)
            
            if number_format is not None:
                rng.NumberFormat = number_format
            
            return {"success": True, "formatted": range_addr}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _parse_color(self, color: str) -> int:
        """解析颜色值"""
        color_map = {
            "red": 255,
            "green": 32768,
            "blue": 16711680,
            "black": 0,
            "white": 16777215,
            "yellow": 65535
        }
        if color.lower() in color_map:
            return color_map[color.lower()]
        
        try:
            if color.startswith("#"):
                color = color[1:]
            return int(color, 16)
        except ValueError:
            return 0
    
    # ==================== 工作表管理 ====================
    
    def get_sheet_names(self) -> Dict[str, Any]:
        """获取所有工作表名称"""
        self.check_connection()
        try:
            wb = self.app.ActiveWorkbook
            sheets = []
            for i in range(1, wb.Worksheets.Count + 1):
                sheets.append(wb.Worksheets(i).Name)
            return {"success": True, "sheets": sheets, "count": len(sheets)}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def activate_sheet(self, sheet_name: str) -> Dict[str, Any]:
        """激活指定工作表"""
        self.check_connection()
        try:
            sheet = self.app.ActiveWorkbook.Worksheets(sheet_name)
            sheet.Activate()
            return {"success": True, "activated": sheet_name}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ==================== 工作簿信息 ====================
    
    def get_workbook_info(self) -> Dict[str, Any]:
        """获取当前工作簿信息"""
        self.check_connection()
        try:
            wb = self.app.ActiveWorkbook
            return {
                "success": True,
                "name": wb.Name,
                "path": wb.Path,
                "full_name": wb.FullName if hasattr(wb, "FullName") else "",
                "sheet_count": wb.Worksheets.Count
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
