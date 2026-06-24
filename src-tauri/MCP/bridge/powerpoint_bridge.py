"""
PowerPoint COM Bridge — 通过 Windows COM 自动化操作 Microsoft PowerPoint
"""

import pythoncom
import win32com.client
from typing import Optional, List, Dict, Any


class PowerPointBridge:
    """Microsoft PowerPoint COM 自动化桥接层"""

    def __init__(self):
        self._app = None

    # ==================== 连接管理 ====================

    def connect(self) -> bool:
        """连接到正在运行的 PowerPoint 实例"""
        try:
            pythoncom.CoInitialize()
            self._app = win32com.client.GetActiveObject("PowerPoint.Application")
            return True
        except Exception:
            try:
                self._app = win32com.client.Dispatch("PowerPoint.Application")
                self._app.Visible = True
                return True
            except Exception:
                return False

    @property
    def app(self):
        if self._app is None:
            if not self.connect():
                raise RuntimeError("无法连接到 Microsoft PowerPoint。请确认 PowerPoint 已安装且正在运行。")
        return self._app

    @property
    def is_connected(self) -> bool:
        return self._app is not None and self._app.Presentations.Count > 0

    # ==================== 演示文稿信息 ====================

    def get_active_presentation_info(self) -> Dict[str, Any]:
        """获取当前活动演示文稿信息"""
        pres = self.app.ActivePresentation
        return {
            "name": pres.Name,
            "full_name": pres.FullName,
            "path": pres.Path,
            "saved": pres.Saved,
            "slides_count": pres.Slides.Count,
            "slide_width": pres.PageSetup.SlideWidth,
            "slide_height": pres.PageSetup.SlideHeight,
        }

    def get_slide_count(self) -> int:
        """获取幻灯片数量"""
        return self.app.ActivePresentation.Slides.Count

    def get_current_slide_index(self) -> int:
        """获取当前幻灯片索引"""
        view = self.app.ActiveWindow.View
        return view.Slide.SlideIndex

    # ==================== 内容读取 ====================

    def get_slide_content(self, slide_index: Optional[int] = None) -> Dict[str, Any]:
        """获取指定幻灯片的内容

        Args:
            slide_index: 幻灯片索引（可选，不指定则获取当前幻灯片）
        """
        pres = self.app.ActivePresentation
        if slide_index is None:
            slide = self.app.ActiveWindow.View.Slide
        else:
            slide = pres.Slides(slide_index)

        shapes_info = []
        for i in range(1, slide.Shapes.Count + 1):
            shape = slide.Shapes(i)
            info = {
                "index": i,
                "name": shape.Name,
                "type": shape.Type,  # 1=AutoShape, 14=Placeholder, 17=TextBox, etc.
                "left": shape.Left,
                "top": shape.Top,
                "width": shape.Width,
                "height": shape.Height,
            }

            # 获取文本内容
            if shape.HasTextFrame and shape.TextFrame.HasText:
                info["text"] = shape.TextFrame.TextRange.Text.strip()

            shapes_info.append(info)

        return {
            "slide_index": slide.SlideIndex if hasattr(slide, 'SlideIndex') else slide_index,
            "shapes_count": slide.Shapes.Count,
            "shapes": shapes_info,
        }

    def get_all_slides_text(self) -> List[Dict[str, Any]]:
        """获取所有幻灯片的基本文本内容"""
        pres = self.app.ActivePresentation
        slides_text = []
        for i in range(1, pres.Slides.Count + 1):
            slide = pres.Slides(i)
            all_text = []
            for j in range(1, slide.Shapes.Count + 1):
                shape = slide.Shapes(j)
                if shape.HasTextFrame and shape.TextFrame.HasText:
                    all_text.append(shape.TextFrame.TextRange.Text.strip())

            slides_text.append({
                "index": i,
                "text_content": "\n".join(all_text),
            })
        return slides_text

    def get_slide_notes(self, slide_index: Optional[int] = None) -> Dict[str, Any]:
        """获取幻灯片备注"""
        pres = self.app.ActivePresentation
        if slide_index is None:
            slide = self.app.ActiveWindow.View.Slide
            slide_index = slide.SlideIndex
        else:
            slide = pres.Slides(slide_index)

        notes = ""
        if slide.HasNotesPage:
            notes_page = slide.NotesPage
            for i in range(1, notes_page.Shapes.Count + 1):
                shape = notes_page.Shapes(i)
                if shape.HasTextFrame and shape.TextFrame.HasText:
                    notes = shape.TextFrame.TextRange.Text.strip()
                    break

        return {"slide_index": slide_index, "notes": notes}

    # ==================== 内容写入 ====================

    def add_text_box(
        self,
        text: str,
        left: float = 50,
        top: float = 50,
        width: float = 600,
        height: float = 100,
        font_size: int = 18,
        slide_index: Optional[int] = None,
    ) -> Dict[str, Any]:
        """在当前幻灯片上添加文本框"""
        pres = self.app.ActivePresentation
        if slide_index is None:
            slide = self.app.ActiveWindow.View.Slide
        else:
            slide = pres.Slides(slide_index)

        shape = slide.Shapes.AddTextbox(
            Orientation=1,  # msoTextOrientationHorizontal
            Left=left,
            Top=top,
            Width=width,
            Height=height,
        )
        shape.TextFrame.TextRange.Text = text
        shape.TextFrame.TextRange.Font.Size = font_size

        return {"added": True, "shape_name": shape.Name, "text": text}

    def set_slide_text(
        self,
        text: str,
        shape_index: int,
        slide_index: Optional[int] = None,
    ) -> Dict[str, Any]:
        """修改指定形状的文本"""
        pres = self.app.ActivePresentation
        if slide_index is None:
            slide = self.app.ActiveWindow.View.Slide
        else:
            slide = pres.Slides(slide_index)

        shape = slide.Shapes(shape_index)
        if shape.HasTextFrame:
            shape.TextFrame.TextRange.Text = text
            return {"updated": True, "shape_index": shape_index, "text": text}

        return {"updated": False, "error": "形状不包含文本框"}

    def set_slide_notes(
        self,
        text: str,
        slide_index: Optional[int] = None,
    ) -> Dict[str, Any]:
        """设置幻灯片备注"""
        pres = self.app.ActivePresentation
        if slide_index is None:
            slide = self.app.ActiveWindow.View.Slide
            slide_index = slide.SlideIndex
        else:
            slide = pres.Slides(slide_index)

        notes_page = slide.NotesPage
        for i in range(1, notes_page.Shapes.Count + 1):
            shape = notes_page.Shapes(i)
            if shape.HasTextFrame and shape.TextFrame.HasText:
                shape.TextFrame.TextRange.Text = text
                return {"updated": True, "slide_index": slide_index, "notes": text}

        return {"updated": False, "error": "未找到备注文本框"}

    # ==================== 演示文稿操作 ====================

    def go_to_slide(self, slide_index: int) -> Dict[str, Any]:
        """跳转到指定幻灯片"""
        self.app.ActiveWindow.View.GotoSlide(slide_index)
        return {"slide_index": slide_index, "jumped": True}

    def next_slide(self) -> Dict[str, Any]:
        """跳转到下一张幻灯片"""
        self.app.ActiveWindow.View.Next()
        idx = self.app.ActiveWindow.View.Slide.SlideIndex
        return {"slide_index": idx}

    def previous_slide(self) -> Dict[str, Any]:
        """跳转到上一张幻灯片"""
        self.app.ActiveWindow.View.Previous()
        idx = self.app.ActiveWindow.View.Slide.SlideIndex
        return {"slide_index": idx}

    def save_presentation(self) -> Dict[str, Any]:
        """保存当前演示文稿"""
        pres = self.app.ActivePresentation
        pres.Save()
        return {"saved": True, "name": pres.Name}

    def save_presentation_as(self, file_path: str) -> Dict[str, Any]:
        """将当前演示文稿另存为指定路径"""
        pres = self.app.ActivePresentation
        pres.SaveAs(file_path)
        return {"saved": True, "name": pres.Name, "full_name": pres.FullName}

    def create_new_presentation(self) -> Dict[str, Any]:
        """创建新的演示文稿"""
        pres = self.app.Presentations.Add()
        return {"created": True, "name": pres.Name}
