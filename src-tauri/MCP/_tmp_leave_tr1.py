#!/usr/bin/env python3
"""生成标准请假申请文档 — 方正小标宋_GBK / 三号标题 / 四号正文 / 1.5倍行距"""

import sys

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

import pythoncom
import win32com.client

FONT_NAME = "方正小标宋_GBK"
TITLE_SIZE = 16
BODY_SIZE = 14

WD_ALIGN_LEFT = 0
WD_ALIGN_CENTER = 1
WD_LINE_SPACE_1PT5 = 1
WD_FORMAT_XML = 12


def main():
    pythoncom.CoInitialize()
    app = None
    try:
        try:
            app = win32com.client.GetActiveObject("Word.Application")
            print("[1/4] 已连接到运行中的文字处理应用")
        except Exception:
            app = win32com.client.Dispatch("Word.Application")
            print("[1/4] 已启动新的文字处理应用")
        app.Visible = True

        doc = app.Documents.Add()
        print("[2/4] 已创建新文档")

        sel = app.Selection

        sel.ParagraphFormat.Alignment = WD_ALIGN_CENTER
        sel.ParagraphFormat.LineSpacingRule = WD_LINE_SPACE_1PT5
        sel.Font.Name = FONT_NAME
        sel.Font.Size = TITLE_SIZE
        sel.Font.Bold = True
        sel.TypeText("请假申请")
        sel.TypeParagraph()

        sel.ParagraphFormat.Alignment = WD_ALIGN_LEFT
        sel.ParagraphFormat.LineSpacingRule = WD_LINE_SPACE_1PT5
        sel.Font.Name = FONT_NAME
        sel.Font.Size = BODY_SIZE
        sel.Font.Bold = False

        body_lines = [
            "尊敬的领导：",
            "",
            "\u3000\u3000您好！本人因个人事务需要处理，特申请事假3天，请假时间为2026年6月24日至2026年6月26日。请假期间的相关工作已与同事做好交接安排，确保各项业务正常进行。恳请领导予以批准。",
            "",
            "\u3000\u3000此致",
            "敬礼！",
            "",
            "\u3000\u3000申请人：张三",
            "\u3000\u30002026年6月23日",
        ]
        for line in body_lines:
            sel.TypeText(line)
            sel.TypeParagraph()

        print("[3/4] 已写入请假申请内容（方正小标宋_GBK / 三号标题 / 四号正文 / 1.5倍行距）")

        save_path = r"C:\test-tr1.docx"
        doc.SaveAs(FileName=save_path, FileFormat=WD_FORMAT_XML)
        print(f"[4/4] 文档已另存为: {save_path}")

    except Exception as e:
        print(f"执行失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        pythoncom.CoUninitialize()


if __name__ == "__main__":
    main()
