@echo off
REM MCP Office Server 启动脚本
REM 用于 Windows 环境，需要先安装 Python 和依赖

set PYTHON=C:\Users\user1963\.workbuddy\binaries\python\versions\3.13.12\python.exe
if not exist "%PYTHON%" (
    echo [ERROR] Python 3.13.12 未找到于 %PYTHON%
    echo 请修改此脚本中的 PYTHON 路径
    exit /b 1
)

cd /d "%~dp0"
"%PYTHON%" server.py
exit /b %ERRORLEVEL%
