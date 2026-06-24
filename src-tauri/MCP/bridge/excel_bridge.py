"""
Excel COM Bridge — 通过 Windows COM 自动化操作 Microsoft Excel
"""

import pythoncom
import win32com.client
from typing import Optional, List, Dict, Any


class ExcelBridge:
    """Microsoft Excel COM 自动化桥接层"""

    def __init__(self):
        self._app = None

    # ==================== 连接管理 ====================

    def connect(self) -> bool:
        """连接到正在运行的 Excel 实例"""
        try:
            pythoncom.CoInitialize()
            self._app = win32com.client.GetActiveObject("Excel.Application")
            return True
        except Exception:
            try:
                self._app = win32com.client.Dispatch("Excel.Application")
                self._app.Visible = True
                return True
            except Exception:
                return False

    @property
    def app(self):
        if self._app is None:
            if not self.connect():
                raise RuntimeError("无法连接到 Microsoft Excel。请确认 Excel 已安装且正在运行。")
        return self._app

    @property
    def is_connected(self) -> bool:
        return self._app is not None and self._app.Workbooks.Count > 0

    # ==================== 工作簿/工作表信息 ====================

    def get_active_workbook_info(self) -> Dict[str, Any]:
        """获取当前活动工作簿信息"""
        wb = self.app.ActiveWorkbook
        ws = self.app.ActiveSheet
        used = ws.UsedRange
        return {
            "workbook_name": wb.Name,
            "workbook_full_name": wb.FullName,
            "workbook_path": wb.Path,
            "saved": wb.Saved,
            "sheets_count": wb.Sheets.Count,
            "active_sheet": ws.Name,
            "used_rows": used.Rows.Count,
            "used_columns": used.Columns.Count,
        }

    def get_sheet_names(self) -> List[str]:
        """获取所有工作表名称"""
        wb = self.app.ActiveWorkbook
        return [wb.Sheets(i).Name for i in range(1, wb.Sheets.Count + 1)]

    def activate_sheet(self, sheet_name: str) -> bool:
        """激活指定工作表"""
        wb = self.app.ActiveWorkbook
        for i in range(1, wb.Sheets.Count + 1):
            if wb.Sheets(i).Name == sheet_name:
                wb.Sheets(i).Activate()
                return True
        return False

    # ==================== 数据读取 ====================

    def get_range_data(
        self, 
        range_address: str, 
        sheet_name: Optional[str] = None,
        max_rows: int = 500
    ) -> Dict[str, Any]:
        """读取指定区域的数据

        Args:
            range_address: Excel 区域地址，如 "A1:D10" 或 "A:A"
            sheet_name: 工作表名，不指定则使用当前活动表
            max_rows: 最大行数限制
        """
        if sheet_name:
            ws = self.app.ActiveWorkbook.Sheets(sheet_name)
        else:
            ws = self.app.ActiveSheet

        rng = ws.Range(range_address)
        data = rng.Value

        if data is None:
            return {"range": range_address, "data": [], "rows": 0, "columns": 0}

        # 处理单个值的情况
        if not isinstance(data, tuple):
            data = [[data]]

        # 转换为二维列表
        result = []
        rows = len(data)
        cols = len(data[0]) if isinstance(data[0], tuple) else 1

        for row_idx, row in enumerate(data[:max_rows]):
            if isinstance(row, tuple):
                result.append([cell if cell is not None else "" for cell in row])
            else:
                result.append([row if row is not None else ""])

        return {
            "range": range_address,
            "rows": rows,
            "columns": cols,
            "data": result,
        }

    def get_selected_data(self) -> Dict[str, Any]:
        """获取当前选中的单元格数据"""
        sel = self.app.Selection
        if hasattr(sel, 'Value'):
            data = sel.Value
            rows = sel.Rows.Count
            cols = sel.Columns.Count
            address = sel.Address

            if data is None:
                return {"range": address, "data": [], "rows": 0, "columns": 0}

            result = []
            if rows == 1 and cols == 1:
                result = [[data]]
            elif rows == 1:
                result = [[data[0][c] if data[0][c] is not None else "" for c in range(cols)]]
            elif cols == 1:
                result = [[data[r][0] if data[r][0] is not None else ""] for r in range(rows)]
            else:
                result = [[data[r][c] if data[r][c] is not None else "" for c in range(cols)] for r in range(rows)]

            return {
                "range": address,
                "rows": rows,
                "columns": cols,
                "data": result,
            }
        return {"range": "", "data": [], "rows": 0, "columns": 0}

    def get_cell_value(self, cell_address: str, sheet_name: Optional[str] = None) -> Any:
        """读取单个单元格的值"""
        if sheet_name:
            ws = self.app.ActiveWorkbook.Sheets(sheet_name)
        else:
            ws = self.app.ActiveSheet
        return ws.Range(cell_address).Value

    # ==================== 数据写入 ====================

    def write_cell(
        self, 
        cell_address: str, 
        value: Any, 
        sheet_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """写入单个单元格"""
        if sheet_name:
            ws = self.app.ActiveWorkbook.Sheets(sheet_name)
        else:
            ws = self.app.ActiveSheet
        ws.Range(cell_address).Value = value
        return {"written": True, "cell": cell_address, "value": value}

    def write_range(
        self,
        range_address: str,
        data: List[List[Any]],
        sheet_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """批量写入区域数据"""
        if sheet_name:
            ws = self.app.ActiveWorkbook.Sheets(sheet_name)
        else:
            ws = self.app.ActiveSheet

        rows = len(data)
        cols = max(len(row) for row in data) if data else 1

        rng = ws.Range(range_address).Resize(rows, cols)
        rng.Value = data
        return {"written": True, "range": range_address, "rows": rows, "columns": cols}

    def write_formula(
        self,
        cell_address: str,
        formula: str,
        sheet_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """写入公式"""
        if sheet_name:
            ws = self.app.ActiveWorkbook.Sheets(sheet_name)
        else:
            ws = self.app.ActiveSheet
        ws.Range(cell_address).Formula = formula
        return {"written": True, "cell": cell_address, "formula": formula}

    # ==================== 格式设置 ====================

    def format_range(
        self,
        range_address: str,
        bold: Optional[bool] = None,
        font_size: Optional[int] = None,
        font_name: Optional[str] = None,
        number_format: Optional[str] = None,
        background_color: Optional[int] = None,
        sheet_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """设置区域格式"""
        if sheet_name:
            ws = self.app.ActiveWorkbook.Sheets(sheet_name)
        else:
            ws = self.app.ActiveSheet

        rng = ws.Range(range_address)
        changes = {}

        if bold is not None:
            rng.Font.Bold = bold
            changes["bold"] = bold
        if font_size is not None:
            rng.Font.Size = font_size
            changes["font_size"] = font_size
        if font_name is not None:
            rng.Font.Name = font_name
            changes["font_name"] = font_name
        if number_format is not None:
            rng.NumberFormat = number_format
            changes["number_format"] = number_format
        if background_color is not None:
            rng.Interior.Color = background_color
            changes["background_color"] = background_color

        return {"formatted": True, "range": range_address, "changes": changes}

    # ==================== 数据操作 ====================

    def apply_autofilter(self, range_address: str) -> Dict[str, Any]:
        """应用自动筛选"""
        ws = self.app.ActiveSheet
        ws.Range(range_address).AutoFilter()
        return {"autofilter": True, "range": range_address}

    def sort_range(
        self,
        range_address: str,
        key_column: int,
        ascending: bool = True
    ) -> Dict[str, Any]:
        """排序区域"""
        ws = self.app.ActiveSheet
        rng = ws.Range(range_address)
        rng.Sort(
            Key1=ws.Range(range_address).Columns(key_column),
            Order1=1 if ascending else 2,  # 1=ascending, 2=descending
            Header=1,  # xlYes
        )
        return {"sorted": True, "range": range_address, "key_column": key_column}

    # ==================== 工作簿操作 ====================

    def save_workbook(self) -> Dict[str, Any]:
        """保存当前工作簿"""
        wb = self.app.ActiveWorkbook
        wb.Save()
        return {"saved": True, "name": wb.Name}

    def save_workbook_as(self, file_path: str) -> Dict[str, Any]:
        """将当前工作簿另存为指定路径"""
        wb = self.app.ActiveWorkbook
        wb.SaveAs(file_path)
        return {"saved": True, "name": wb.Name, "full_name": wb.FullName}

    def create_new_workbook(self) -> Dict[str, Any]:
        """创建新工作簿"""
        wb = self.app.Workbooks.Add()
        return {"created": True, "name": wb.Name}
