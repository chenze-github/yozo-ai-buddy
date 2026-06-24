"""MCP Office Bridge - COM Automation Layer"""

from .word_bridge import WordBridge
from .excel_bridge import ExcelBridge
from .powerpoint_bridge import PowerPointBridge

__all__ = ["WordBridge", "ExcelBridge", "PowerPointBridge"]
