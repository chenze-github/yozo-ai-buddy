"""
永中文字：创建标准请假申请文档
- 标题：三号(16pt) 方正小标宋_GBK 加粗居中
- 正文：四号(14pt) 方正小标宋_GBK
- 行距：1.5倍
"""
import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 70)
print("永中文字：创建请假申请文档")
print("=" * 70)

import win32com.client
from datetime import datetime, timedelta

# ==================== 步骤 1：连接永中文字 ====================
print("\n【步骤 1】连接永中文字...")
try:
    app = win32com.client.GetActiveObject("YozoWP.Application")
    print("   ✓ 已连接到运行中的永中文字")
except:
    try:
        app = win32com.client.GetObject(None, "YozoWP.Application")
    except:
        app = win32com.client.Dispatch("YozoWP.Application")
        app.Visible = True
        print("   ✓ 已启动新实例 v" + app.Version)

# ==================== 步骤 2：创建新文档 ====================
print("\n【步骤 2】创建新文档...")
doc = app.Documents.Add()
print(f"   ✓ 已创建: {doc.Name}")

# ==================== 步骤 3：写入请假申请 ====================
print("\n【步骤 3】写入请假申请...")

sel = app.Selection
font_name = "方正小标宋_GBK"
TITLE_SIZE = 16   # 三号 = 16pt
BODY_SIZE = 14    # 四号 = 14pt

today = datetime.now()
leave_start = today + timedelta(days=1)
leave_end = today + timedelta(days=2)

# 辅助函数：设置当前段落格式
def set_para_format(font_size, bold=False, alignment=0, line_spacing_rule=1):
    """
    alignment: 0=左对齐, 1=居中, 2=右对齐
    line_spacing_rule: 0=未定义, 1=1.5倍行距, 2=双倍行距, 3=最小值, 4=固定值, 5=多倍行距
    """
    sel.Font.Name = font_name
    sel.Font.Size = font_size
    sel.Font.Bold = bold
    para_fmt = sel.Paragraphs.Last.Format
    para_fmt.Alignment = alignment
    para_fmt.LineSpacingRule = line_spacing_rule

# --- 标题：请假申请 ---
sel.TypeText("请  假  申  请")
set_para_format(TITLE_SIZE, bold=True, alignment=1)  # 居中
sel.TypeParagraph()

# 空行
sel.TypeText("")
set_para_format(BODY_SIZE, alignment=0)
sel.TypeParagraph()

# --- 称呼 ---
sel.TypeText("尊敬的领导：")
set_para_format(BODY_SIZE, alignment=0)
sel.TypeParagraph()

# 空行
sel.TypeText("")
set_para_format(BODY_SIZE, alignment=0)
sel.TypeParagraph()

# --- 正文 ---
body_lines = [
    "    您好！",
    "",
    f"    我因个人身体不适，需要请假就医，拟于{leave_start.strftime('%Y年%m月%d日')}至{leave_end.strftime('%Y年%m月%d日')}请假，共2天。",
    "",
    "    请假期间，我会提前安排好手头工作，保持手机畅通。如遇紧急事务，可随时联系我。",
    "",
    "    恳请领导批准。",
    "",
    "",
    "                                             请假人：张三",
    "                                             日  期：{date}".format(date=today.strftime("%Y年%m月%d日")),
]

for line in body_lines:
    if line == "":
        sel.TypeText("")
        set_para_format(BODY_SIZE, alignment=0)
    elif line.startswith("                                             请假人") or line.startswith("                                             日  期"):
        # 落款用四号
        sel.TypeText(line)
        set_para_format(BODY_SIZE, alignment=0)
    else:
        sel.TypeText(line)
        set_para_format(BODY_SIZE, alignment=0)
    sel.TypeParagraph()

print("   ✓ 标题: 16pt(三号) 加粗居中")
print("   ✓ 正文: 14pt(四号)")
print(f"   ✓ 字体: {font_name}")
print("   ✓ 行距: 1.5倍")

# ==================== 步骤 4：保存 ====================
print("\n【步骤 4】保存为 C:\\test-wb3.docx...")
doc.SaveAs(r"C:\test-wb3.docx")
print("   ✓ 已保存: C:\\test-wb3.docx")

# ==================== 完成 ====================
print("\n" + "=" * 70)
print("✓ 文档创建完成！")
print("=" * 70)
print(f"""
  标题: 请假申请 (三号/16pt)
  正文: 四号/14pt
  字体: 方正小标宋_GBK
  行距: 1.5倍
  文件: C:\\test-wb3.docx
""")
print("请切换到永中文字窗口查看！")
