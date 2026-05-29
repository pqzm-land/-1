"""
UI 模块 - 用户界面组件
"""

# 使用绝对导入，避免相对导入问题
try:
    from ui.main_window import MainWindow
    from ui.data_table import VirtualTable
    from ui.analysis_panel import AnalysisPanel
    from ui.detail_dialog import DetailDialog
    from ui.summary_dialog import SummaryDialog
    from ui.widgets import *
except ImportError:
    from .main_window import MainWindow
    from .data_table import VirtualTable
    from .analysis_panel import AnalysisPanel
    from .detail_dialog import DetailDialog
    from .summary_dialog import SummaryDialog
    from .widgets import *

__all__ = [
    'MainWindow',
    'VirtualTable',
    'AnalysisPanel',
    'DetailDialog',
    'SummaryDialog'
]
