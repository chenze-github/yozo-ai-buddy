#!/bin/bash
#
# MCP Office Server — Linux 启动脚本
# 通过 LibreOffice UNO API 操作 Office 文档
#

# ==================== 配置 ====================

# LibreOffice 路径（根据系统调整）
LIBREOFFICE_PATHS=(
    "/usr/lib/libreoffice/program"
    "/opt/libreoffice/program"
    "/usr/local/lib/libreoffice/program"
)

# Python 可执行文件
PYTHON_BIN="python3"

# 项目目录
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# ==================== 检测 LibreOffice ====================

echo "检测 LibreOffice 安装..."

LIBREOFFICE_PROGRAM=""
for path in "${LIBREOFFICE_PATHS[@]}"; do
    if [ -d "$path" ]; then
        LIBREOFFICE_PROGRAM="$path"
        echo "✓ 找到 LibreOffice: $LIBREOFFICE_PROGRAM"
        break
    fi
done

if [ -z "$LIBREOFFICE_PROGRAM" ]; then
    echo "✗ 未找到 LibreOffice，请先安装 LibreOffice"
    echo "  Ubuntu/Debian: sudo apt install libreoffice"
    echo "  CentOS/RHEL: sudo yum install libreoffice"
    exit 1
fi

# ==================== 设置环境变量 ====================

export PYTHONPATH="$LIBREOFFICE_PROGRAM:$PYTHONPATH"
export UN O_PATH="$LIBREOFFICE_PROGRAM"

echo "PYTHONPATH: $PYTHONPATH"

# ==================== 检查 Python 依赖 ====================

echo "检查 Python 依赖..."

if ! command -v $PYTHON_BIN &> /dev/null; then
    echo "✗ 未找到 Python，请安装 Python 3.8+"
    exit 1
fi

# 检查 mcp 包
if ! $PYTHON_BIN -c "import mcp" 2>/dev/null; then
    echo "⚠ 未找到 mcp 包，正在安装..."
    $PYTHON_BIN -m pip install mcp>=1.0.0
fi

# 检查 pyuno (UNO API)
if ! $PYTHON_BIN -c "import uno" 2>/dev/null; then
    echo "⚠ 未找到 pyuno，尝试设置 PYTHONPATH..."
    echo "  如果仍然失败，请使用 LibreOffice 自带的 Python:"
    echo "  $LIBREOFFICE_PROGRAM/python $PROJECT_DIR/server.py"
fi

# ==================== 启动 MCP Server ====================

echo ""
echo "=============================================="
echo "启动 MCP Office Server (LibreOffice)..."
echo "=============================================="
echo ""

cd "$PROJECT_DIR"

# 启动服务器
$PYTHON_BIN server.py

# ==================== 错误处理 ====================

EXIT_CODE=$?

if [ $EXIT_CODE -ne 0 ]; then
    echo ""
    echo "✗ MCP Server 启动失败 (退出代码: $EXIT_CODE)"
    echo ""
    echo "故障排查："
    echo "1. 确认 LibreOffice 已安装"
    echo "2. 确认 pyuno 可用: python3 -c 'import uno'"
    echo "3. 查看错误信息上方是否有详细日志"
    echo "4. 尝试手动启动 LibreOffice:"
    echo "   libreoffice --accept='socket,host=localhost,port=2002;urp;StarOffice.ServiceManager' --norestore --nologo &"
fi

exit $EXIT_CODE
