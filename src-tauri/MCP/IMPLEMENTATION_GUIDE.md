# 永中 Office MCP Server 实施指南

## 项目概述

将 MCP Office Server 从 Microsoft Office 调整为支持永中 Office（Windows COM / Linux Java）。

**目标架构**：
- **Windows**: AI → MCP Server → COM 自动化 → 永中 Office
- **Linux**: AI → MCP Server → Java 适配层 → 永中 Office (Yozo_Office.jar)

---

## 当前进度

### ✅ 已完成

1. **架构设计** (`ARCHITECTURE_YOZO.md`)
   - 跨平台架构设计
   - Python-Java 通信协议定义
   - 永中 Office 产品名称对照表

2. **Windows COM 桥接层框架** (`bridge/yozo_win_*.py`)
   - `yozo_win_base.py` - 基础类
   - `yozo_win_word_bridge.py` - 永中文字 (WPS)
   - `yozo_win_excel_bridge.py` - 永中表格 (ET)
   - `yozo_win_ppt_bridge.py` - 永中简报 (WPP)

3. **Linux Java 适配层框架**
   - `java_adapter/pom.xml` - Maven 项目配置
   - `YozoOfficeAdapter.java` - 主程序（stdio 通信）
   - `WPSController.java` - 永中文字控制器（示例）

4. **Linux Python 桥接层框架**
   - `yozo_linux_base.py` - Java 进程管理
   - `yozo_linux_word_bridge.py` - Writer 控制器

### ⚠️ 待完成（需要永中 Office API 文档）

1. **Windows COM API 调整**
   - 确认永中 Office 的 COM ProgID
   - 根据实际 COM API 调整方法调用
   - 测试连接和功能

2. **Linux Java 适配层实现**
   - 根据 `Yozo_Office.jar` 实际 API 实现控制器方法
   - 编译和打包 Java 项目
   - 测试 Python-Java 通信

3. **server.py 改造**
   - 支持 Office 套件选择（Microsoft Office / 永中 Office）
   - 支持跨平台自动检测
   - 注册所有工具

4. **测试和文档**
   - 编写测试用例
   - 更新用户手册
   - 创建安装脚本

---

## 下一步实施步骤

### 第一阶段：获取永中 Office API 信息

#### Windows COM API

1. **查找 ProgID**
   ```bash
   # 打开注册表编辑器
   regedit
   
   # 导航到
   HKEY_CLASSES_ROOT
   
   # 搜索关键词
   - "Yozo"
   - "WPS"
   - "ET"
   - "WPP"
   ```

2. **测试 COM 连接**
   ```python
   import win32com.client
   
   # 尝试连接（根据找到的 ProgID 调整）
   app = win32com.client.Dispatch("Yozo.WPS.Application")
   print(app.Version)
   ```

3. **获取 VBA 对象模型**
   - 打开永中文字
   - 按 `Alt + F11` 打开 VBA 编辑器
   - 查看"对象浏览器"(F2)
   - 记录主要对象和方法的 API

#### Linux Java API

1. **获取 Yozo_Office.jar**
   - 位置：永中 Office 安装目录
   - 常见路径：`/opt/yozo/lib/Yozo_Office.jar`

2. **反编译或查看 API 文档**
   ```bash
   # 反编译查看类结构
   javap -classpath Yozo_Office.jar com.yozo.office.Application
   
   # 或查看官方文档
   # （如果有）
   ```

3. **创建测试程序**
   ```java
   import com.yozo.office.*;
   
   public class TestYozo {
       public static void main(String[] args) {
           Application app = new Application();
           System.out.println(app.getVersion());
       }
   }
   ```

---

### 第二阶段：调整 Windows COM 桥接层

#### 文件：`bridge/yozo_win_word_bridge.py`

**需要调整的部分**：

1. **ProgID（第 11 行）**
   ```python
   # 原代码
   super().__init__(app_name="永中文字 (WPS)", prog_id="Yozo.WPS.Application")
   
   # 调整为实际的 ProgID
   super().__init__(app_name="永中文字 (WPS)", prog_id="实际的.ProgID")
   ```

2. **API 方法调用**
   - 根据永中 Office VBA 对象模型调整
   - 常见差异：
     - Microsoft Word: `app.Documents.Add()`
     - 永中文字: 可能是 `app.createDocument()` 或其他

3. **属性和方法名称**
   - 检查是否有差异
   - 调整代码中的属性访问

**测试方法**：
```python
from bridge.yozo_win_word_bridge import YozoWinWordBridge

bridge = YozoWinWordBridge()
result = bridge.connect()
print(result)

if result["success"]:
    result = bridge.create_new_document()
    print(result)
```

---

### 第三阶段：实现 Linux Java 适配层

#### 文件：`java_adapter/src/main/java/com/yozo/office/WPSController.java`

**需要调整的部分**：

1. **导入正确的包**
   ```java
   // 根据 Yozo_Office.jar 实际 API 调整
   import com.yozo.office.WPSApplication;
   import com.yozo.office.Document;
   ```

2. **实现 connect() 方法**
   ```java
   public void connect() throws Exception {
       // TODO: 根据实际 API 调整
       WPSApplication app = new WPSApplication();
       app.setVisible(true);
       this.wpsApp = app;
   }
   ```

3. **实现具体操作**
   - `createNewDocument()` - 创建新文档
   - `openDocument(String filePath)` - 打开文档
   - `saveDocument()` - 保存文档
   - 等等

**编译和测试**：
```bash
# 编译 Java 项目
cd java_adapter
mvn package

# 手动测试 Java 适配器
java -jar target/yozo-office-adapter-1.0.0.jar

# 在另一个终端，发送测试命令
echo '{"action":"connect","params":{"app":"wps"}}' | java -jar target/...
```

---

### 第四阶段：修改 server.py

#### 目标：支持 Office 套件选择

**修改方案**：

1. **添加配置系统**
   ```python
   # config.py
   import os
   
   OFFICE_SUITE = os.getenv("OFFICE_SUITE", "auto")
   # 可选值：
   # - "microsoft" - Microsoft Office
   # - "yozo" - 永中 Office
   # - "auto" - 自动检测
   ```

2. **动态导入桥接层**
   ```python
   if OFFICE_SUITE == "yozo":
       if system == "Windows":
           from bridge.yozo_win_word_bridge import YozoWinWordBridge as WordBridge
           # ...
       else:
           from bridge.yozo_linux_word_bridge import YozoLinuxWordBridge as WordBridge
           # ...
   else:
       # Microsoft Office (原有代码)
       from bridge import WordBridge
       # ...
   ```

3. **注册工具**
   - 保持工具名称一致（`word_create_new_document`）
   - 内部调用不同的桥接层

---

### 第五阶段：测试和文档

#### 测试清单

**Windows 版本**：
- [ ] 连接永中文字
- [ ] 创建新文档
- [ ] 插入文本
- [ ] 保存文档
- [ ] 另存为
- [ ] ... (其他功能)

**Linux 版本**：
- [ ] 编译 Java 适配器
- [ ] 测试 Python-Java 通信
- [ ] 连接永中文字
- [ ] 创建新文档
- [ ] ... (其他功能)

#### 文档更新

1. **用户手册** (`README_YOZO.md`)
   - 安装永中 Office
   - 配置 MCP Server
   - 使用示例

2. **API 对照表**
   - Microsoft Office API ↔ 永中 Office API
   - 差异说明

3. **故障排查**
   - 常见错误和解决方案

---

## 关键文件清单

### Windows COM 桥接层
- `bridge/yozo_win_base.py` - 基础类
- `bridge/yozo_win_word_bridge.py` - 永中文字
- `bridge/yozo_win_excel_bridge.py` - 永中表格
- `bridge/yozo_win_ppt_bridge.py` - 永中简报

### Linux Java 适配层
- `java_adapter/pom.xml` - Maven 配置
- `java_adapter/src/main/java/com/yozo/office/YozoOfficeAdapter.java` - 主程序
- `java_adapter/src/main/java/com/yozo/office/WPSController.java` - 永中文字控制器
- `java_adapter/src/main/java/com/yozo/office/ETController.java` - 永中表格控制器（待创建）
- `java_adapter/src/main/java/com/yozo/office/WPPController.java` - 永中简报控制器（待创建）

### Linux Python 桥接层
- `bridge/yozo_linux_base.py` - Java 进程管理
- `bridge/yozo_linux_word_bridge.py` - Writer 控制器
- `bridge/yozo_linux_calc_bridge.py` - Calc 控制器（待创建）
- `bridge/yozo_linux_impress_bridge.py` - Impress 控制器（待创建）

### 核心文件
- `server.py` - MCP Server（待改造）
- `ARCHITECTURE_YOZO.md` - 架构设计
- `IMPLEMENTATION_GUIDE.md` - 本文件

---

## 常见问题

### Q1: 找不到永中 Office 的 COM ProgID 怎么办？

**A**: 尝试以下方法：
1. 使用 `OLEView.exe` (COM 对象查看器)
2. 搜索永中 Office 安装目录中的 `.tlb` 或 `.olb` 文件
3. 查看永中 Office 安装目录中的文档或示例
4. 联系永中 Office 技术支持

### Q2: Yozo_Office.jar 的 API 文档在哪里？

**A**: 如果没有官方文档，可以尝试：
1. 反编译 JAR 文件查看类结构
2. 查看永中 Office 安装目录中的示例代码
3. 使用 `javap` 命令查看公共 API
4. 联系永中 Office 技术支持

### Q3: Python-Java 通信有问题怎么办？

**A**: 检查以下事项：
1. Java 适配器是否成功启动
2. JSON 格式是否正确
3. 是否有异常被吞掉（查看 stderr）
4. 使用 `mvn exec:java` 手动测试 Java 程序

---

## 总结

本项目需要将 MCP Office Server 调整为支持永中 Office。由于缺少实际的 API 文档，当前代码为**框架和示例**，需要您：

1. **获取永中 Office API 信息**（COM / Java）
2. **调整桥接层代码**以匹配实际 API
3. **测试并完善**功能

如果您能提供以下信息，我可以直接帮您调整代码：
- 永中 Office COM API 文档或 VBA 对象模型截图
- `Yozo_Office.jar` 文件或 API 文档
- 永中 Office 在 Linux 上的安装路径

否则，请按照本指南逐步实施。祝顺利！
