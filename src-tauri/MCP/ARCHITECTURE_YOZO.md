# 永中 Office MCP Server 架构设计

## 架构概览

### Windows 版本
```
AI → MCP Server (Python) → COM 自动化 → 永中 Office
```

**技术栈**：
- Python 3.13+
- pywin32 (COM 自动化)
- 永中 Office COM API

**实现文件**：
- `bridge/yozo_win_word_bridge.py` - 永中文字 COM 桥接
- `bridge/yozo_win_excel_bridge.py` - 永中表格 COM 桥接
- `bridge/yozo_win_ppt_bridge.py` - 永中简报 COM 桥接
- `server.py` - 修改以支持永中 Office

---

### Linux 版本
```
AI → MCP Server (Python) → Java 适配层 → 永中 Office (Yozo_Office.jar)
```

**技术栈**：
- Python 3.13+ (MCP Server)
- Java (适配层)
- Yozo_Office.jar (永中 Office API)
- JSON 通信协议 (stdin/stdout)

**实现文件**：
- `java_adapter/YozoOfficeAdapter.java` - Java 主程序
- `java_adapter/WPSController.java` - 永中文字控制器
- `java_adapter/ETController.java` - 永中表格控制器
- `java_adapter/WPPController.java` - 永中简报控制器
- `bridge/yozo_linux_base.py` - Python 桥接层基类
- `bridge/yozo_linux_writer_bridge.py` - Writer 桥接
- `bridge/yozo_linux_calc_bridge.py` - Calc 桥接
- `bridge/yozo_linux_impress_bridge.py` - Impress 桥接

---

## 通信协议 (Linux Python ↔ Java)

### 请求格式 (Python → Java)
```json
{
  "action": "create_document",
  "params": {
    "type": "writer"
  }
}
```

### 响应格式 (Java → Python)
```json
{
  "status": "success",
  "data": {
    "document_id": "doc_001"
  }
}
```

---

## 实施步骤

### 第一阶段：Windows COM 自动化
1. 研究永中 Office COM API
2. 创建 `yozo_win_*_bridge.py`
3. 修改 `server.py` 支持永中 Office

### 第二阶段：Linux Java 适配层
1. 创建 Java 项目结构
2. 实现 `YozoOfficeAdapter.java`
3. 实现各控制器 (WPS/ET/WPP)
4. 创建 Python 桥接层
5. 测试 Python-Java 通信

### 第三阶段：跨平台支持
1. 修改 `server.py` 自动检测平台和 Office 类型
2. 创建配置系统
3. 编写安装和配置文档

---

## 永中 Office 产品名称对照

| 功能 | 微软 Office | 永中 Office | 文件名后缀 |
|------|------------|------------|-----------|
| 文字处理 | Microsoft Word | 永中文字 (WPS) | .doc, .docx |
| 电子表格 | Microsoft Excel | 永中表格 (ET) | .xls, .xlsx |
| 演示文稿 | Microsoft PowerPoint | 永中简报 (WPP) | .ppt, .pptx |

---

## 下一步

请提供以下信息以帮助实施：
1. 永中 Office COM API 文档或示例
2. Yozo_Office.jar 的 API 文档或 Maven 依赖
3. 永中 Office 在 Linux 上的安装路径

或者，我可以先创建基于 OpenOffice UNO API 的示例代码，您可以根据永中 Office 的实际 API 进行调整。
