---
name: "mcp-office-usage"
description: "指导使用 MCP Office Server 操作 Word/Excel/PowerPoint 文档。当需要通过 MCP 工具读写 Office 文档、连接 Office 应用、或排查操作问题时调用。"
---

# MCP Office Server 使用指南

本技能指导如何使用 MCP Office Server 提供的工具集，通过 MCP 协议操作 Microsoft Office（Windows）或 LibreOffice（Linux）文档。

## 项目定位

MCP Office Server 是一个 stdio 类型的 MCP 服务端，让 AI 能够直接操作本机 Office 文档。它采用三层架构：

- **入口层** `server.py` — 注册工具、分发调用、通过 stdio 通信
- **桥接层** `bridge/` — 封装具体 Office 操作（Windows 用 COM，Linux 用 UNO）
- **应用层** — Microsoft Office 或 LibreOffice

## 平台支持

| 平台 | 后端 | 桥接实现 | 支持的应用 |
|------|------|----------|-----------|
| Windows | Microsoft Office | pywin32 COM 自动化 | Word / Excel / PowerPoint |
| Linux | LibreOffice | pyuno UNO API | Writer / Calc / Impress |

两个平台暴露**相同的工具名称和参数**，调用方式一致，底层自动适配。

---

## 核心使用流程

### 第一步：连接 Office 应用

所有文档操作前，必须先连接对应的 Office 应用：

```
工具: office_connect
参数: app = "word" | "excel" | "powerpoint"
```

连接逻辑：优先连接已运行的实例，不存在则自动启动新实例。

### 第二步：检查连接状态

```
工具: office_status
参数: 无
返回: word/excel/powerpoint 各自的连接状态
```

### 第三步：执行文档操作

根据应用类型调用对应工具（见下文工具清单）。

---

## Word / Writer 工具

适用于文字处理文档（.docx / .doc / .odt）。

### 文档管理

| 工具 | 用途 | 关键参数 |
|------|------|---------|
| `word_get_document_info` | 获取活动文档元数据（页数、字数、段落数、表格数） | 无 |
| `word_list_open_documents` | 列出所有打开的文档 | 无 |
| `word_activate_document` | 切换到指定文档 | `document_name` |
| `word_create_new_document` | 创建新文档 | 无 |
| `word_save_document` | 保存当前文档 | 无 |

### 内容读取

| 工具 | 用途 | 关键参数 |
|------|------|---------|
| `word_get_full_content` | 获取全部文本 | 无 |
| `word_get_content_range` | 获取指定范围文本 | `start`, `end`（字符索引，默认 0-2000） |
| `word_get_paragraphs` | 获取段落列表和样式 | `max_count`（默认 100） |
| `word_get_selected_text` | 获取当前选中文本 | 无 |

### 内容写入

| 工具 | 用途 | 关键参数 |
|------|------|---------|
| `word_insert_text` | 插入文本 | `text`, `position`（cursor/end/new_paragraph） |
| `word_replace_text` | 查找替换（全部替换） | `find`, `replace` |

### 格式操作

| 工具 | 用途 | 关键参数 |
|------|------|---------|
| `word_get_selection_format` | 获取选中文本的格式信息 | 无 |
| `word_set_selection_format` | 设置选中文本格式 | `bold`, `italic`, `font_size`, `font_name`, `color` |

### 表格操作

| 工具 | 用途 | 关键参数 |
|------|------|---------|
| `word_get_table_count` | 获取表格数量 | 无 |
| `word_get_table_data` | 获取指定表格数据（二维数组） | `table_index`（从 1 开始） |

---

## Excel / Calc 工具

适用于电子表格（.xlsx / .xls / .ods）。

### 工作簿管理

| 工具 | 用途 | 关键参数 |
|------|------|---------|
| `excel_get_workbook_info` | 获取工作簿信息（工作表数、已用区域） | 无 |
| `excel_get_sheet_names` | 获取所有工作表名称 | 无 |
| `excel_activate_sheet` | 激活指定工作表 | `sheet_name` |
| `excel_save_workbook` | 保存当前工作簿 | 无 |

### 数据读取

| 工具 | 用途 | 关键参数 |
|------|------|---------|
| `excel_get_range_data` | 读取区域数据（二维数组） | `range`（如 "A1:D10"）, `sheet_name` |
| `excel_get_cell_value` | 读取单个单元格 | `cell`（如 "B5"）, `sheet_name` |
| `excel_get_selected_data` | 获取当前选中区域数据 | 无 |

### 数据写入

| 工具 | 用途 | 关键参数 |
|------|------|---------|
| `excel_write_cell` | 写入单个单元格 | `cell`, `value`, `sheet_name` |
| `excel_write_range` | 批量写入区域（二维数组） | `range`, `data`, `sheet_name` |
| `excel_write_formula` | 写入公式 | `cell`, `formula`（如 "=SUM(A1:A10)"）, `sheet_name` |

### 格式设置

| 工具 | 用途 | 关键参数 |
|------|------|---------|
| `excel_format_range` | 设置区域格式 | `range`, `bold`, `font_size`, `font_name`, `number_format`, `background_color` |

---

## PowerPoint / Impress 工具

适用于演示文稿（.pptx / .ppt / .odp）。

### 演示文稿管理

| 工具 | 用途 | 关键参数 |
|------|------|---------|
| `powerpoint_get_presentation_info` | 获取演示文稿信息（幻灯片数、尺寸） | 无 |
| `powerpoint_save_presentation` | 保存当前演示文稿 | 无 |

### 幻灯片内容

| 工具 | 用途 | 关键参数 |
|------|------|---------|
| `powerpoint_get_slide_content` | 获取指定幻灯片的形状和文本 | `slide_index`（可选，默认当前页） |
| `powerpoint_get_all_slides_text` | 获取所有幻灯片文本 | 无 |
| `powerpoint_go_to_slide` | 跳转到指定幻灯片 | `slide_index`（从 1 开始） |

### 备注操作

| 工具 | 用途 | 关键参数 |
|------|------|---------|
| `powerpoint_get_slide_notes` | 获取幻灯片备注 | `slide_index` |
| `powerpoint_set_slide_notes` | 设置幻灯片备注 | `text`, `slide_index` |

### 内容写入

| 工具 | 用途 | 关键参数 |
|------|------|---------|
| `powerpoint_add_text_box` | 添加文本框 | `text`, `left`, `top`, `width`, `height`, `font_size`, `slide_index` |

---

## 常用工作流示例

### 示例 1：读取 Word 文档内容并总结

```
1. office_connect(app="word")              → 连接 Word
2. word_get_document_info()                → 了解文档规模
3. word_get_full_content()                 → 获取全文
   或 word_get_content_range(start=0, end=5000)  → 分段读取大文档
```

### 示例 2：向 Excel 写入数据表

```
1. office_connect(app="excel")             → 连接 Excel
2. excel_get_sheet_names()                 → 确认工作表
3. excel_write_range(range="A1", data=[["姓名","成绩"],["张三",95]])
4. excel_write_formula(cell="B3", formula="=AVERAGE(B2:B3)")
5. excel_format_range(range="A1:B1", bold=true)  → 表头加粗
6. excel_save_workbook()
```

### 示例 3：提取 PPT 全部文本

```
1. office_connect(app="powerpoint")        → 连接 PowerPoint
2. powerpoint_get_presentation_info()      → 了解幻灯片数量
3. powerpoint_get_all_slides_text()        → 一次性获取所有页文本
```

### 示例 4：Word 查找替换 + 格式化

```
1. office_connect(app="word")
2. word_replace_text(find="旧公司名", replace="新公司名")
3. word_get_selected_text()                → 确认选区
4. word_set_selection_format(bold=true, font_size=14)
5. word_save_document()
```

---

## 参数约定

- **索引基准**：表格索引从 1 开始；幻灯片索引从 1 开始
- **颜色值**：RGB 整数（如红色为 255）
- **区域地址**：Excel 标准格式，如 `A1:D10`、`A:A`、`B5`
- **公式**：以 `=` 开头，如 `=SUM(A1:A10)`、`=VLOOKUP(B1,A:C,3,FALSE)`
- **位置参数**：Word 的 `position` 可选 `cursor`（光标处）、`end`（文档末尾）、`new_paragraph`（新段落）

---

## 返回值结构

所有工具返回 JSON 格式文本：

- **成功**：返回操作结果对象，如 `{"written": true, "cell": "B5", "value": "测试"}`
- **失败**：返回错误对象，如 `{"error": "执行失败: 无法连接到 Microsoft Word"}`

---

## 故障排查

### 连接失败

| 现象 | 原因 | 解决方法 |
|------|------|---------|
| `无法连接到 Microsoft Word` | Office 未安装或未运行 | 确认 Office 已安装；手动启动 Office 后重试 |
| `无法连接到 LibreOffice` | LibreOffice 未安装或 UNO 端口未监听 | Linux 执行 `libreoffice --accept="socket,host=localhost,port=2002;urp;StarOffice.ServiceManager" --headless &` |
| `ImportError: No module named 'uno'` | Python 找不到 UNO 绑定 | 设置 `PYTHONPATH=/usr/lib/libreoffice/program` 或使用 LibreOffice 自带 Python |

### 操作失败

| 现象 | 原因 | 解决方法 |
|------|------|---------|
| `没有打开的文档` | 未打开文档就执行操作 | 先打开或创建文档 |
| `表格索引超出范围` | table_index 无效 | 先用 `word_get_table_count` 确认数量 |
| 保存失败 / Permission denied | 路径无写权限 | 使用有权限的绝对路径 |

### 平台差异注意

- **Windows**：围绕"活动文档 + 选区/光标"模型，`word_get_selected_text` 等选区工具完全可用
- **Linux**：LibreOffice UNO 模式下选区工具依赖当前焦点，headless 模式可能无法获取选区；建议优先使用显式位置参数（如 `word_get_content_range`）

---

## 配置参考

### Windows（run.bat）

```bat
set PYTHON=<python路径>
"%PYTHON%" server.py
```

### Linux（run.sh）

```bash
export PYTHONPATH=/usr/lib/libreoffice/program:$PYTHONPATH
python3 server.py
```

### MCP 客户端配置

```json
{
  "mcpServers": {
    "office": {
      "type": "stdio",
      "command": "<python路径>",
      "args": ["<项目路径>/server.py"]
    }
  }
}
```

---

## 扩展开发提示

如需添加新工具，遵循三步约定：

1. **定义工具**：在 `server.py` 的 `list_tools()` 中添加 `Tool` 对象（含 name、description、inputSchema）
2. **实现桥接**：在对应 `bridge/*.py` 中添加方法
3. **路由分发**：在 `server.py` 的 `_handle_tool()` 中添加 `if name == "..."` 分支

三个步骤缺一不可，工具名称必须三处一致。
