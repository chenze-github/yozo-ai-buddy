"""
永中简报 (WPP) Windows COM 桥接层
"""

from typing import Dict, Any, List, Optional
from .yozo_win_base import YozoWinBaseBridge


class YozoWinPowerPointBridge(YozoWinBaseBridge):
    """永中简报 (WPP) Windows COM 桥接层"""
    
    def __init__(self):
        # 使用正确的永中简报 ProgID
        super().__init__(app_name="永中简报 (WPP)", prog_id="YozoPG.Application")
    
    # ==================== 演示文稿操作 ====================
    
    def create_new_presentation(self) -> Dict[str, Any]:
        """创建新演示文稿"""
        self.check_connection()
        try:
            pres = self.app.Presentations.Add()
            return {
                "success": True,
                "name": pres.Name,
                "path": pres.Path if hasattr(pres, "Path") else ""
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def open_presentation(self, file_path: str) -> Dict[str, Any]:
        """打开演示文稿"""
        self.check_connection()
        try:
            pres = self.app.Presentations.Open(file_path)
            return {
                "success": True,
                "name": pres.Name,
                "path": pres.Path
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def save_presentation(self) -> Dict[str, Any]:
        """保存演示文稿"""
        self.check_connection()
        try:
            pres = self.app.ActivePresentation
            pres.Save()
            return {
                "success": True,
                "name": pres.Name,
                "full_name": pres.FullName if hasattr(pres, "FullName") else ""
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def save_presentation_as(self, file_path: str) -> Dict[str, Any]:
        """另存为"""
        self.check_connection()
        try:
            pres = self.app.ActivePresentation
            pres.SaveAs(file_path)
            return {
                "success": True,
                "name": pres.Name,
                "full_name": file_path
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ==================== 幻灯片操作 ====================
    
    def add_slide(self, layout: Optional[int] = None) -> Dict[str, Any]:
        """添加幻灯片"""
        self.check_connection()
        try:
            pres = self.app.ActivePresentation
            # 布局常量可能需要调整
            # 常见布局: 1=标题幻灯片, 2=标题和内容, etc.
            if layout is None:
                layout = 2  # 默认标题和内容
            
            slide = pres.Slides.Add(pres.Slides.Count + 1, layout)
            return {
                "success": True,
                "slide_index": slide.SlideIndex,
                "slide_id": slide.SlideID
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def go_to_slide(self, slide_index: int) -> Dict[str, Any]:
        """跳转到指定幻灯片"""
        self.check_connection()
        try:
            pres = self.app.ActivePresentation
            slide = pres.Slides(slide_index)
            slide.Select()
            return {
                "success": True,
                "current_slide": slide_index
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ==================== 内容操作 ====================
    
    def add_text_box(self, text: str, 
                     left: Optional[float] = None,
                     top: Optional[float] = None,
                     width: Optional[float] = None,
                     height: Optional[float] = None) -> Dict[str, Any]:
        """添加文本框"""
        self.check_connection()
        try:
            slide = self.app.ActiveWindow.View.Slide
            
            # 默认位置和大小
            if left is None:
                left = 100
            if top is None:
                top = 100
            if width is None:
                width = 400
            if height is None:
                height = 50
            
            # 添加文本框
            shape = slide.Shapes.AddTextbox(1, left, top, width, height)  # 1=msoTextOrientationHorizontal
            shape.TextFrame.TextRange.Text = text
            
            return {
                "success": True,
                "shape_name": shape.Name,
                "shape_id": shape.Id
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def set_slide_notes(self, text: str, slide_index: Optional[int] = None) -> Dict[str, Any]:
        """设置幻灯片备注"""
        self.check_connection()
        try:
            pres = self.app.ActivePresentation
            
            if slide_index is None:
                slide = self.app.ActiveWindow.View.Slide
            else:
                slide = pres.Slides(slide_index)
            
            slide.NotesPage.Shapes(1).TextFrame.TextRange.Text = text
            
            return {
                "success": True,
                "slide_index": slide.SlideIndex,
                "notes": text
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_slide_content(self, slide_index: Optional[int] = None) -> Dict[str, Any]:
        """获取幻灯片内容"""
        self.check_connection()
        try:
            pres = self.app.ActivePresentation
            
            if slide_index is None:
                slide = self.app.ActiveWindow.View.Slide
            else:
                slide = pres.Slides(slide_index)
            
            # 提取所有文本
            texts = []
            for shape in slide.Shapes:
                if shape.HasTextFrame:
                    if shape.TextFrame.HasText:
                        texts.append(shape.TextFrame.TextRange.Text)
            
            return {
                "success": True,
                "slide_index": slide.SlideIndex,
                "texts": texts,
                "shape_count": slide.Shapes.Count
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ==================== 演示文稿信息 ====================
    
    def get_presentation_info(self) -> Dict[str, Any]:
        """获取当前演示文稿信息"""
        self.check_connection()
        try:
            pres = self.app.ActivePresentation
            return {
                "success": True,
                "name": pres.Name,
                "path": pres.Path,
                "full_name": pres.FullName if hasattr(pres, "FullName") else "",
                "slide_count": pres.Slides.Count
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
