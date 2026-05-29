"""
复用组件模块 - 带按钮的表格行、进度弹窗等
"""

from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QPushButton, QProgressDialog, QMessageBox
)
from PyQt6.QtCore import Qt


class ActionButtonsWidget(QWidget):
    """操作按钮组组件"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(2, 2, 2, 2)
        
        # 提取按钮
        self.extract_btn = QPushButton("提取")
        self.extract_btn.setFixedSize(60, 24)
        self.extract_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                padding: 4px 8px;
                border-radius: 3px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        
        # 下载按钮
        self.download_btn = QPushButton("下载")
        self.download_btn.setFixedSize(60, 24)
        self.download_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 4px 8px;
                border-radius: 3px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        
        self.layout.addWidget(self.extract_btn)
        self.layout.addWidget(self.download_btn)


class ProgressDialog(QProgressDialog):
    """进度对话框组件"""
    
    def __init__(self, title: str, parent=None):
        super().__init__(title, "取消", 0, 100, parent)
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.setMinimumDuration(0)
        self.setFixedWidth(400)
    
    def update_progress(self, progress: int, message: str):
        """更新进度"""
        self.setValue(progress)
        self.setLabelText(message)


class SelectAllCheckBox(QWidget):
    """全选复选框组件"""
    
    def __init__(self, text: str = "全选", parent=None):
        super().__init__(parent)
        self.layout = QHBoxLayout(self)
        
        from PyQt6.QtWidgets import QCheckBox
        self.checkbox = QCheckBox(text)
        self.layout.addWidget(self.checkbox)
        self.layout.addStretch()
    
    def is_checked(self):
        return self.checkbox.isChecked()
    
    def set_checked(self, checked: bool):
        self.checkbox.setChecked(checked)


def show_info_message(parent, title, message):
    """显示信息提示框"""
    QMessageBox.information(parent, title, message)


def show_error_message(parent, title, message):
    """显示错误提示框"""
    QMessageBox.critical(parent, title, message)


def show_warning_message(parent, title, message):
    """显示警告提示框"""
    QMessageBox.warning(parent, title, message)


def show_question_message(parent, title, message):
    """显示确认对话框"""
    return QMessageBox.question(parent, title, message) == QMessageBox.StandardButton.Yes
