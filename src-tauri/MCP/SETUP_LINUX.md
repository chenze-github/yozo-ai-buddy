# MCP Office Server — Linux 安装指南

本指南介绍如何在 Linux 系统上配置 MCP Office Server，通过 LibreOffice UNO API 实现 Office 文档自动化操作。

## 系统要求

- **操作系统**: Linux (Ubuntu/Debian/CentOS/RHEL 等)
- **LibreOffice**: 6.0 或更高版本
- **Python**: 3.8 或更高版本
- **pip**: Python 包管理器

---

## 步骤 1：安装 LibreOffice

### Ubuntu/Debian
```bash
sudo apt update
sudo apt install libreoffice libreoffice-script-provider-python
```

### CentOS/RHEL
```bash
sudo yum install libreoffice libreoffice-pyuno
```

### 从官网下载（推荐，版本更新）
```bash
# 访问 https://www.libreoffice.org/download/download/
# 下载 deb 或 rpm 包

# Debian/Ubuntu
sudo dpkg -i libreoffice-*.deb
sudo apt install -f

# CentOS/RHEL
sudo rpm -ivh libreoffice-*.rpm
```

---

## 步骤 2：配置 Python UNO 绑定

LibreOffice 的 UNO API 需要通过特定的 Python 环境访问。

### 方法 1：使用系统 Python（推荐）

```bash
# 查找 LibreOffice 的 Python 路径
find /usr -name "pyuno.so" 2>/dev/null
find /opt -name "pyuno.so" 2>/dev/null

# 通常路径为：
# /usr/lib/libreoffice/program
# /opt/libreoffice/program

# 设置 PYTHONPATH
export PYTHONPATH=/usr/lib/libreoffice/program
```

### 方法 2：使用虚拟环境

```bash
# 创建虚拟环境
python3 -m venv mcp-office-env
source mcp-office-env/bin/activate

# 安装依赖
pip install mcp>=1.0.0

# 设置 PYTHONPATH
export PYTHONPATH=/usr/lib/libreoffice/program
```

### 方法 3：使用 LibreOffice 自带的 Python

```bash
# LibreOffice 通常自带 Python
# 路径类似：/opt/libreoffice/program/python

# 使用该 Python 运行服务器
/opt/libreoffice/program/python server.py
```

---

## 步骤 3：安装 MCP Office Server

```bash
# 克隆或下载项目
cd /path/to/mcp-office-server

# 安装 Python 依赖
pip install -r requirements.txt
```

---

## 步骤 4：配置 WorkBuddy MCP

编辑 `~/.workbuddy/.mcp.json`：

```json
{
  "mcpServers": {
    "office": {
      "type": "stdio",
      "command": "/usr/bin/python3",
      "args": [
        "/path/to/mcp-office-server/server.py"
      ],
      "description": "LibreOffice MCP Server — 操作 Writer/Calc/Impress"
    }
  }
}
```

**注意**：
- `command`: 使用系统 Python 或 LibreOffice 的 Python
- `args[0]`: 指向 `server.py` 的绝对路径

---

## 步骤 5：启动 LibreOffice（首次使用）

MCP Server 会自动启动 LibreOffice，但您也可以手动启动：

```bash
# 启动 LibreOffice（监听 UNO 连接）
libreoffice --accept="socket,host=localhost,port=2002;urp;StarOffice.ServiceManager" \
             --norestore --nologo --headless &
```

**参数说明**：
- `--accept`: 指定 UNO 连接参数
- `--headless`: 无界面模式（服务器环境推荐）
- `--norestore`: 不恢复上次会话
- `--nologo`: 不显示启动画面

---

## 步骤 6：测试连接

```bash
# 运行测试脚本
python3 test_linux.py
```

或使用 MCP 检查工具：

```bash
# 手动启动服务器测试
python3 server.py
```

---

## 使用示例

配置完成后，在 WorkBuddy 中测试：

### Writer（相当于 Word）
```
1. 连接 Writer：帮我启动 LibreOffice Writer
2. 创建文档：创建一个新的 Writer 文档
3. 写入内容：在文档中写入"这是通过 MCP 创建的内容"
4. 保存文档：将文档另存为 /home/user/test.odt
```

### Calc（相当于 Excel）
```
1. 连接 Calc：帮我启动 LibreOffice Calc
2. 创建工作簿：创建一个新的 Calc 工作簿
3. 写入数据：在 Sheet1 的 A1 单元格写入"测试数据"
4. 保存工作簿：将工作簿另存为 /home/user/test.ods
```

### Impress（相当于 PowerPoint）
```
1. 连接 Impress：帮我启动 LibreOffice Impress
2. 创建演示文稿：创建一个新的 Impress 演示文稿
3. 添加文本框：在幻灯片上添加文本框，文本为"欢迎使用 MCP"
4. 保存演示文稿：将演示文稿另存为 /home/user/test.odp
```

---

## 支持的格式

| 应用 | Microsoft 格式 | LibreOffice 格式 |
|------|----------------|-------------------|
| **Writer** | .docx, .doc | .odt, .pdf |
| **Calc** | .xlsx, .xls | .ods, .csv, .pdf |
| **Impress** | .pptx, .ppt | .odp, .pdf |

---

## 故障排查

### 问题 1：无法连接到 LibreOffice

**错误信息**：`无法连接到 LibreOffice`

**解决方法**：
1. 确认 LibreOffice 已安装
2. 手动启动 LibreOffice 并指定 UNO 端口
3. 检查防火墙设置（如果使用远程连接）

### 问题 2：pyuno 导入失败

**错误信息**：`ImportError: No module named 'uno'`

**解决方法**：
1. 设置 `PYTHONPATH` 指向 LibreOffice 的 program 目录
2. 使用 LibreOffice 自带的 Python
3. 安装 `libreoffice-pyuno` 包（部分发行版）

### 问题 3：文档保存失败

**错误信息**：`保存失败` 或 `Permission denied`

**解决方法**：
1. 检查目标路径的写入权限
2. 使用绝对路径
3. 确认磁盘空间充足

---

## 高级配置

### 自定义 UNO 端口

编辑 `bridge/libreoffice_base.py`：

```python
def connect(self, host="localhost", port=2002) -> bool:
    # 修改 port 参数
```

### 使用无界面模式

在 `libreoffice_base.py` 的 `_start_libreoffice()` 方法中：

```python
cmd = [
    soffice,
    "--accept=socket,host=localhost,port={};urp;StarOffice.ServiceManager".format(port),
    "--norestore",
    "--nologo",
    "--headless",  # 添加此行
]
```

### 远程连接

如果 LibreOffice 运行在另一台机器上：

```python
# 修改 bridge/libreoffice_base.py
def connect(self, host="remote-host", port=2002):
    # 修改 host 参数
```

---

## 永中 Office 支持

如果您使用的是永中 Office（而非 LibreOffice），请注意：

1. **永中 Office 基于 OpenOffice 技术**，理论上支持 UNO API
2. 需要确认永中 Office 的 UNO 连接参数
3. 可能需要调整桥接层代码以适应永中 Office 的 API 差异

**建议**：联系永中 Office 技术支持获取 API 文档。

---

## 参考资源

- LibreOffice UNO API 文档：https://api.libreoffice.org/
- PyUNO 教程：https://wiki.documentfoundation.org/Macros/Python_Design_Guide
- MCP 协议规范：https://modelcontextprotocol.io/

---

## 常见问题

### Q1：可以在没有图形界面的服务器上运行吗？

**可以**。使用 `--headless` 参数启动 LibreOffice 即可。

### Q2：支持哪些文件格式？

支持所有 LibreOffice 支持的格式，包括 ODF（.odt, .ods, .odp）和 Microsoft Office 格式（.docx, .xlsx, .pptx）。

### Q3：性能如何？

UNO API 通过 socket 连接，性能略低于本地 COM 自动化（Windows），但足够满足大多数自动化需求。

---

**配置完成后，即可在 Linux 上使用 MCP Office Server！**
