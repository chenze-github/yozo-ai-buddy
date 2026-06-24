# 永中 Office 支持 — 使用指南

## 概述

MCP Office Server 现已支持永中 Office（永中文字/WPS、永中表格/ET、永中简报/WPP）。

支持的平台：
- **Windows**: 通过 COM 自动化 ✅
- **Linux**: 通过 Java 适配器（开发中）

## 配置方法

### Windows 上切换 Office 提供商

在 Windows 上，你可以在 Microsoft Office 和永中 Office 之间切换。

#### 方法 1：通过 WorkBuddy 配置（推荐）

1. 打开 WorkBuddy 设置
2. 导航到 MCP 服务器配置
3. 选择以下其中一个：
   - `office` — 使用 Microsoft Office
   - `office-yozo` — 使用永中 Office

#### 方法 2：通过环境变量

在启动 MCP Server 之前，设置环境变量：

```bash
# Windows (Git Bash)
export OFFICE_PROVIDER=yozo
python server.py

# 或者
OFFICE_PROVIDER=yozo python server.py
```

```powershell
# Windows (PowerShell)
$env:OFFICE_PROVIDER="yozo"
python server.py
```

### Linux 上切换 Office 提供商

在 Linux 上，你可以在 LibreOffice 和永中 Office 之间切换。

```bash
# 使用 LibreOffice (默认)
python server.py

# 使用永中 Office
export OFFICE_PROVIDER=yozo
python server.py
```

## 已验证的 ProgID

以下 ProgID 已通过测试，确认可用于永中 Office：

| 应用 | ProgID | 状态 | 备注 |
|------|--------|------|------|
| 永中文字 (WPS) | `YozoWP.Application` | ✅ 可用 | 支持文档创建、文本插入、保存 |
| 永中表格 (ET) | `YozoSS.Application` | ✅ 可用 | 支持工作簿创建、数据写入、保存 |
| 永中简报 (WPP) | `YozoPG.Application` | ✅ 可用 | 支持演示文稿创建、幻灯片操作、保存 |

## 可用的功能

永中 Office 桥接层支持以下功能：

### 永中文字 (WPS)
- ✅ 连接/断开连接
- ✅ 创建新文档
- ✅ 插入文本
- ✅ 获取文档内容
- ✅ 保存/另存为
- ✅ 列出打开的文档
- ✅ 激活指定文档

### 永中表格 (ET)
- ✅ 连接/断开连接
- ✅ 创建新工作簿
- ✅ 写入单元格
- ✅ 读取单元格
- ✅ 批量写入区域
- ✅ 保存/另存为
- ✅ 获取工作表名称
- ✅ 激活工作表

### 永中简报 (WPP)
- ✅ 连接/断开连接
- ✅ 创建新演示文稿
- ✅ 添加幻灯片
- ✅ 添加文本框
- ✅ 获取幻灯片内容
- ✅ 保存/另存为

## 测试验证

已通过以下测试验证：

1. **ProgID 测试** (`test_yozo_progid.py`)
   - 确认 `YozoWP.Application`、`YozoSS.Application`、`YozoPG.Application` 可用
   - 验证 API 与 Microsoft Office 兼容

2. **桥接层测试** (`test_yozo_bridge.py`)
   - 成功创建文档/工作簿/演示文稿
   - 成功插入文本/写入数据
   - 成功保存文件

3. **MCP Server 导入测试** (`test_server_import.py`)
   - 成功导入永中 Office 桥接层
   - 环境变量 `OFFICE_PROVIDER=yozo` 正常工作

## 已知问题和限制

### Windows
- ⚠️ 需要确保永中 Office 已正确安装（未在注册表中正确注册可能导致连接失败）
- ⚠️ 永中 Office 的 API 可能与 Microsoft Office 有细微差异（如特殊方法名或属性）

### Linux (开发中)
- 🚧 Java 适配器尚未完成
- 🚧 需要永中 Office 的 Linux 版本和 `Yozo_Office.jar`

## 故障排除

### 连接失败："无效的类字符串"

**原因**：ProgID 不正确或永中 Office 未正确注册。

**解决方案**：
1. 运行 `test_yozo_progid.py` 重新检测 ProgID
2. 检查注册表中是否存在正确的 ProgID
3. 重新安装永中 Office

### 编码问题：'gbk' codec can't encode character

**原因**：Windows 控制台使用 GBK 编码，无法显示某些 Unicode 字符。

**解决方案**：
1. 使用支持 UTF-8 的终端（如 Windows Terminal）
2. 设置环境变量 `PYTHONIOENCODING=utf-8`
3. 或者在脚本中设置 `sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')`

## 下一步

- [ ] 完成 Linux 上永中 Office 的 Java 适配器
- [ ] 完善 API 兼容性（处理永中 Office 与 Microsoft Office 的差异）
- [ ] 添加更多功能（如表格样式、图表、宏等）
- [ ] 编写完整的 API 文档

## 相关文件

- `bridge/yozo_win_word_bridge.py` — 永中文字桥接层
- `bridge/yozo_win_excel_bridge.py` — 永中表格桥接层
- `bridge/yozo_win_ppt_bridge.py` — 永中简报桥接层
- `bridge/yozo_win_base.py` — 基础类
- `server.py` — MCP Server（已支持多提供商）
- `.mcp.json` — WorkBuddy MCP 配置

---

**最后更新**：2026-06-23
