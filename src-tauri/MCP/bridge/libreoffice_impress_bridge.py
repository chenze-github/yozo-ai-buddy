"""
LibreOffice Impress 桥接层 — 通过 UNO API 操作 LibreOffice Impress（相当于 Microsoft PowerPoint）
"""

import uno
from com.sun.star.beans import PropertyValue
from .libreoffice_base import LibreOfficeBase


class ImpressBridge(LibreOfficeBase):
    """LibreOffice Impress UNO 自动化桥接层"""
    
    def __init__(self):
        super().__init__()
        self._document = None
    
    # ==================== 演示文稿操作 ====================
    
    def create_new_presentation(self) -> dict:
        """创建新演示文稿"""
        desktop = self.get_desktop()
        self._document = desktop.loadComponentFromURL(
            "private:factory/impress",
            "_blank",
            0,
            ()
        )
        return {"created": True, "name": self._document.getTitle()}
    
    def open_presentation(self, file_path: str) -> dict:
        """打开已有演示文稿"""
        desktop = self.get_desktop()
        url = self._path_to_url(file_path)
        
        self._document = desktop.loadComponentFromURL(
            url,
            "_blank",
            0,
            ()
        )
        return {"opened": True, "name": self._document.getTitle()}
    
    def save_presentation(self) -> dict:
        """保存当前演示文稿"""
        if self._document:
            self._document.store()
            return {"saved": True, "name": self._document.getTitle()}
        return {"saved": False, "error": "没有打开的演示文稿"}
    
    def save_presentation_as(self, file_path: str) -> dict:
        """将当前演示文稿另存为指定路径"""
        if self._document:
            url = self._path_to_url(file_path)
            self._document.storeToURL(url, ())
            return {"saved": True, "name": self._document.getTitle(), "path": file_path}
        return {"saved": False, "error": "没有打开的演示文稿"}
    
    def get_presentation_info(self) -> dict:
        """获取当前演示文稿信息"""
        if not self._document:
            return {"error": "没有打开的演示文稿"}
        
        return {
            "name": self._document.getTitle(),
            "path": self._document.getLocation(),
            "saved": not self._document.isModified(),
            "slides_count": self._get_slide_count(),
        }
    
    def get_slide_count(self) -> int:
        """获取幻灯片数量"""
        if not self._document:
            return 0
        
        return self._get_slide_count()
    
    def get_current_slide_index(self) -> int:
        """获取当前幻灯片索引"""
        if not self._document:
            return 0
        
        try:
            controller = self._document.getCurrentController()
            slide = controller.getCurrentSlide()
            # 获取幻灯片索引
            slides = self._document.getDrawPages()
            for i in range(slides.getCount()):
                if slides.getByIndex(i) == slide:
                    return i + 1
            return 1
        except Exception:
            return 1
    
    # ==================== 内容读取 ====================
    
    def get_slide_content(self, slide_index: int = None) -> dict:
        """获取指定幻灯片的内容"""
        if not self._document:
            return {"error": "没有打开的演示文稿"}
        
        if slide_index is None:
            slide_index = self.get_current_slide_index()
        
        try:
            slides = self._document.getDrawPages()
            if slide_index < 1 or slide_index > slides.getCount():
                return {"error": "幻灯片索引超出范围"}
            
            slide = slides.getByIndex(slide_index - 1)
            
            shapes_info = []
            shapes = slide.getShapes()
            
            for i in range(shapes.getCount()):
                shape = shapes.getByIndex(i)
                info = {
                    "index": i + 1,
                    "name": shape.getName(),
                    "type": shape.getShapeType(),
                }
                
                # 获取文本内容
                if shape.supportsService("com.sun.star.drawing.TextShape"):
                    text = shape.getString()
                    info["text"] = text.strip() if text else ""
                
                shapes_info.append(info)
            
            return {
                "slide_index": slide_index,
                "shapes_count": shapes.getCount(),
                "shapes": shapes_info,
            }
        except Exception as e:
            return {"error": str(e)}
    
    def get_all_slides_text(self) -> list:
        """获取所有幻灯片的文本内容"""
        if not self._document:
            return []
        
        slides = self._document.getDrawPages()
        slides_text = []
        
        for i in range(slides.getCount()):
            slide = slides.getByIndex(i)
            all_text = []
            
            shapes = slide.getShapes()
            for j in range(shapes.getCount()):
                shape = shapes.getByIndex(j)
                if shape.supportsService("com.sun.star.drawing.TextShape"):
                    text = shape.getString()
                    if text:
                        all_text.append(text.strip())
            
            slides_text.append({
                "index": i + 1,
                "text_content": "\n".join(all_text),
            })
        
        return slides_text
    
    def get_slide_notes(self, slide_index: int = None) -> dict:
        """获取幻灯片备注"""
        if not self._document:
            return {"error": "没有打开的演示文稿"}
        
        if slide_index is None:
            slide_index = self.get_current_slide_index()
        
        try:
            slides = self._document.getDrawPages()
            if slide_index < 1 or slide_index > slides.getCount():
                return {"error": "幻灯片索引超出范围"}
            
            slide = slides.getByIndex(slide_index - 1)
            
            # 获取备注页
            notes = ""
            if hasattr(slide, 'getNotesPage'):
                notes_page = slide.getNotesPage()
                shapes = notes_page.getShapes()
                
                for i in range(shapes.getCount()):
                    shape = shapes.getByIndex(i)
                    if shape.supportsService("com.sun.star.drawing.TextShape"):
                        text = shape.getString()
                        if text:
                            notes = text.strip()
                            break
            
            return {"slide_index": slide_index, "notes": notes}
        except Exception as e:
            return {"error": str(e)}
    
    # ==================== 内容写入 ====================
    
    def add_text_box(self, text: str, left: float = 50, top: float = 50,
                     width: float = 600, height: float = 100, 
                     font_size: int = 18, slide_index: int = None) -> dict:
        """在幻灯片上添加文本框"""
        if not self._document:
            return {"added": False, "error": "没有打开的演示文稿"}
        
        if slide_index is None:
            slide_index = self.get_current_slide_index()
        
        try:
            slides = self._document.getDrawPages()
            if slide_index < 1 or slide_index > slides.getCount():
                return {"added": False, "error": "幻灯片索引超出范围"}
            
            slide = slides.getByIndex(slide_index - 1)
            
            # 创建文本框
            shape = slide.createInstance("com.sun.star.drawing.TextShape")
            slide.add(shape)
            
            # 设置位置和大小
            shape.setPosition(uno.createUnoStruct("com.sun.star.awt.Point", left, top))
            shape.setSize(uno.createUnoStruct("com.sun.star.awt.Size", width, height))
            
            # 设置文本
            shape.setString(text)
            
            # 设置字体大小
            if font_size:
                shape.setPropertyValue("CharHeight", font_size)
            
            return {"added": True, "shape_name": shape.getName(), "text": text}
        except Exception as e:
            return {"added": False, "error": str(e)}
    
    def set_slide_text(self, text: str, shape_index: int, slide_index: int = None) -> dict:
        """修改指定形状的文本"""
        if not self._document:
            return {"updated": False, "error": "没有打开的演示文稿"}
        
        if slide_index is None:
            slide_index = self.get_current_slide_index()
        
        try:
            slides = self._document.getDrawPages()
            if slide_index < 1 or slide_index > slides.getCount():
                return {"updated": False, "error": "幻灯片索引超出范围"}
            
            slide = slides.getByIndex(slide_index - 1)
            shapes = slide.getShapes()
            
            if shape_index < 1 or shape_index > shapes.getCount():
                return {"updated": False, "error": "形状索引超出范围"}
            
            shape = shapes.getByIndex(shape_index - 1)
            
            if shape.supportsService("com.sun.star.drawing.TextShape"):
                shape.setString(text)
                return {"updated": True, "shape_index": shape_index, "text": text}
            
            return {"updated": False, "error": "形状不包含文本框"}
        except Exception as e:
            return {"updated": False, "error": str(e)}
    
    def set_slide_notes(self, text: str, slide_index: int = None) -> dict:
        """设置幻灯片备注"""
        if not self._document:
            return {"updated": False, "error": "没有打开的演示文稿"}
        
        if slide_index is None:
            slide_index = self.get_current_slide_index()
        
        try:
            slides = self._document.getDrawPages()
            if slide_index < 1 or slide_index > slides.getCount():
                return {"updated": False, "error": "幻灯片索引超出范围"}
            
            slide = slides.getByIndex(slide_index - 1)
            
            # 获取或创建备注页
            if hasattr(slide, 'getNotesPage'):
                notes_page = slide.getNotesPage()
                shapes = notes_page.getShapes()
                
                for i in range(shapes.getCount()):
                    shape = shapes.getByIndex(i)
                    if shape.supportsService("com.sun.star.drawing.TextShape"):
                        shape.setString(text)
                        return {"updated": True, "slide_index": slide_index, "notes": text}
            
            return {"updated": False, "error": "未找到备注文本框"}
        except Exception as e:
            return {"updated": False, "error": str(e)}
    
    # ==================== 演示文稿导航 ====================
    
    def go_to_slide(self, slide_index: int) -> dict:
        """跳转到指定幻灯片"""
        if not self._document:
            return {"jumped": False, "error": "没有打开的演示文稿"}
        
        try:
            controller = self._document.getCurrentController()
            slides = self._document.getDrawPages()
            
            if slide_index < 1 or slide_index > slides.getCount():
                return {"jumped": False, "error": "幻灯片索引超出范围"}
            
            slide = slides.getByIndex(slide_index - 1)
            controller.setCurrentSlide(slide)
            
            return {"slide_index": slide_index, "jumped": True}
        except Exception as e:
            return {"jumped": False, "error": str(e)}
    
    # ==================== 辅助方法 ====================
    
    def _get_slide_count(self) -> int:
        """获取幻灯片数量"""
        if not self._document:
            return 0
        
        try:
            slides = self._document.getDrawPages()
            return slides.getCount()
        except Exception:
            return 0
    
    def _path_to_url(self, path: str) -> str:
        """将文件路径转换为 URL 格式"""
        import os
        path = os.path.abspath(path)
        return "file://" + path.replace("\\", "/")
