"""
批次管理面板 - 查看、删除、导出历史批次
"""

from typing import List, Dict, Any
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox, QGroupBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from core.db_manager import DatabaseManager
from core.exporter import DataExporter
import config


class BatchManagerPanel(QWidget):
    """批次管理面板"""
    
    batch_deleted = pyqtSignal()
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__()
        self.db_manager = db_manager
        self.exporter = DataExporter(db_manager)
        
        self._init_ui()
        self.refresh_batches()
    
    def _init_ui(self):
        """初始化 UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # 页面标题
        title_label = QLabel("📦 批次管理")
        title_label.setStyleSheet("""
            QLabel {
                color: #1D1D1F;
                font-size: 24px;
                font-weight: 700;
                margin-bottom: 8px;
            }
        """)
        layout.addWidget(title_label)

        # 批次列表卡片
        batch_card = QWidget()
        batch_card.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                border-radius: 12px;
                border: 1px solid #E8E8E8;
            }
        """)
        batch_layout = QVBoxLayout(batch_card)
        batch_layout.setContentsMargins(20, 16, 20, 16)

        # 标题
        batch_title = QLabel("导入批次列表")
        batch_title.setStyleSheet("""
            QLabel {
                color: #1D1D1F;
                font-size: 16px;
                font-weight: 600;
                margin-bottom: 12px;
            }
        """)
        batch_layout.addWidget(batch_title)

        self.batch_table = QTableWidget()
        self.batch_table.setColumnCount(7)
        self.batch_table.setHorizontalHeaderLabels([
            "批次ID", "文件名", "文件大小", "总行数",
            "有效", "无效", "操作"
        ])
        self.batch_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.batch_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.batch_table.setStyleSheet("""
            QTableWidget {
                border: none;
                gridline-color: #EEEEEE;
                font-size: 13px;
            }
            QTableWidget::item {
                padding: 8px;
            }
            QTableWidget::item:selected {
                background-color: #E8F0FE;
                color: #1D1D1F;
            }
            QHeaderView::section {
                background-color: #F8F8F8;
                color: #1D1D1F;
                font-weight: 600;
                padding: 10px;
                border: none;
                border-bottom: 1px solid #EEEEEE;
            }
        """)

        batch_layout.addWidget(self.batch_table)

        layout.addWidget(batch_card, 1)
    
    def refresh_batches(self):
        """刷新批次列表"""
        batches = self.db_manager.get_all_batches()
        self._display_batches(batches)
    
    def _display_batches(self, batches: List[Dict[str, Any]]):
        """显示批次列表"""
        self.batch_table.setRowCount(len(batches))
        
        for row_idx, batch in enumerate(batches):
            # 批次ID
            self.batch_table.setItem(row_idx, 0, QTableWidgetItem(batch.get('batch_id', '')))
            
            # 文件名
            self.batch_table.setItem(row_idx, 1, QTableWidgetItem(batch.get('file_name', '')))
            
            # 文件大小
            file_size = batch.get('file_size', 0)
            size_str = self._format_size(file_size)
            self.batch_table.setItem(row_idx, 2, QTableWidgetItem(size_str))
            
            # 总行数
            self.batch_table.setItem(row_idx, 3, QTableWidgetItem(str(batch.get('total_rows', 0))))
            
            # 有效数
            self.batch_table.setItem(row_idx, 4, QTableWidgetItem(str(batch.get('valid_rows', 0))))
            
            # 无效数
            self.batch_table.setItem(row_idx, 5, QTableWidgetItem(str(batch.get('invalid_rows', 0))))
            
            # 操作按钮
            action_widget = QWidget()
            action_layout = QHBoxLayout(action_widget)
            
            export_btn = QPushButton("导出")
            export_btn.setFixedSize(50, 24)
            export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            export_btn.setStyleSheet("""
                QPushButton {
                    background-color: #E8F0FE;
                    color: #4285F4;
                    border: none;
                    border-radius: 4px;
                    font-size: 12px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #D0E3FD;
                }
            """)
            export_btn.clicked.connect(lambda checked, b=batch: self._export_batch(b))

            delete_btn = QPushButton("删除")
            delete_btn.setFixedSize(50, 24)
            delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            delete_btn.setStyleSheet("""
                QPushButton {
                    background-color: #FEE8E8;
                    color: #EA4335;
                    border: none;
                    border-radius: 4px;
                    font-size: 12px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #FCD8D8;
                }
            """)
            delete_btn.clicked.connect(lambda checked, b=batch: self._delete_batch(b))
            
            action_layout.addWidget(export_btn)
            action_layout.addWidget(delete_btn)
            action_layout.setContentsMargins(0, 0, 0, 0)
            
            self.batch_table.setCellWidget(row_idx, 6, action_widget)
    
    def _format_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.2f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.2f} MB"
        else:
            return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"
    
    def _export_batch(self, batch: Dict[str, Any]):
        """导出批次数据"""
        batch_id = batch.get('batch_id')
        if not batch_id:
            QMessageBox.warning(self, "提示", "无法获取批次ID")
            return
        
        filepath = self.exporter.export_batch(batch_id, 'xlsx')
        
        if filepath:
            QMessageBox.information(self, "导出成功", f"文件已导出到:\n{filepath}")
        else:
            QMessageBox.warning(self, "导出失败", "未能导出批次数据")
    
    def _delete_batch(self, batch: Dict[str, Any]):
        """删除批次"""
        batch_id = batch.get('batch_id')
        file_name = batch.get('file_name', '')
        
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除批次 '{file_name}' 吗？\n此操作将删除该批次的所有数据，且无法撤销。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db_manager.delete_batch(batch_id)
                QMessageBox.information(self, "删除成功", "批次已删除")
                self.refresh_batches()
                self.batch_deleted.emit()
            except Exception as e:
                QMessageBox.critical(self, "删除失败", str(e))
