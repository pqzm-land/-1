"""
无效数据面板 - 管理和修正无效标记
"""

import json
from typing import List, Dict, Any
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox, 
    QGroupBox, QCheckBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from core.db_manager import DatabaseManager
from core.exporter import DataExporter
import config


class InvalidDataPanel(QWidget):
    """无效数据管理面板"""
    
    status_updated = pyqtSignal()
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__()
        self.db_manager = db_manager
        self.exporter = DataExporter(db_manager)
        self.current_page = 1
        self.total_pages = 1
        self.total_rows = 0
        self.selected_ids = []
        
        self._init_ui()
        self.refresh_data()
    
    def _init_ui(self):
        """初始化 UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # 页面标题
        title_label = QLabel("⚠️ 无效数据管理")
        title_label.setStyleSheet("""
            QLabel {
                color: #1D1D1F;
                font-size: 24px;
                font-weight: 700;
                margin-bottom: 8px;
            }
        """)
        layout.addWidget(title_label)

        # 数据卡片
        data_card = QWidget()
        data_card.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                border-radius: 12px;
                border: 1px solid #E8E8E8;
            }
        """)
        data_layout = QVBoxLayout(data_card)
        data_layout.setContentsMargins(20, 16, 20, 16)

        # 工具栏
        toolbar_layout = QHBoxLayout()
        toolbar_layout.setSpacing(12)

        self.select_all_checkbox = QCheckBox("全选")
        self.select_all_checkbox.setStyleSheet("""
            QCheckBox {
                color: #1D1D1F;
                font-size: 14px;
                padding: 4px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid #DDDDDD;
            }
            QCheckBox::indicator:checked {
                background-color: #4285F4;
                border-color: #4285F4;
            }
        """)
        self.select_all_checkbox.stateChanged.connect(self._toggle_select_all)

        self.mark_valid_btn = QPushButton("✅ 标记为有效")
        self.mark_valid_btn.setFixedHeight(36)
        self.mark_valid_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mark_valid_btn.clicked.connect(self._mark_as_valid)
        self.mark_valid_btn.setStyleSheet("""
            QPushButton {
                background-color: #34A853;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 0 20px;
                font-size: 14px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #2D8E47;
            }
        """)

        self.export_btn = QPushButton("📥 导出数据")
        self.export_btn.setFixedHeight(36)
        self.export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.export_btn.clicked.connect(self._export_invalid)
        self.export_btn.setStyleSheet("""
            QPushButton {
                background-color: #4285F4;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 0 20px;
                font-size: 14px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #3367D6;
            }
        """)

        toolbar_layout.addWidget(self.select_all_checkbox)
        toolbar_layout.addWidget(self.mark_valid_btn)
        toolbar_layout.addWidget(self.export_btn)
        toolbar_layout.addStretch()

        data_layout.addLayout(toolbar_layout)

        # 数据表格
        self.data_table = QTableWidget()
        self.data_table.setColumnCount(6)
        self.data_table.setHorizontalHeaderLabels([
            "选择", "ID", "行号", "列名", "值", "批次"
        ])
        self.data_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.data_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.data_table.setStyleSheet("""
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

        data_layout.addWidget(self.data_table)

        # 分页控件
        pagination_layout = QHBoxLayout()
        pagination_layout.setSpacing(12)

        self.prev_btn = QPushButton("◀ 上一页")
        self.prev_btn.setFixedHeight(32)
        self.prev_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.prev_btn.clicked.connect(self._prev_page)
        self.prev_btn.setStyleSheet("""
            QPushButton {
                background-color: #F5F5F5;
                color: #1D1D1F;
                border: none;
                border-radius: 6px;
                padding: 0 16px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #E8E8E8;
            }
            QPushButton:disabled {
                color: #CCCCCC;
            }
        """)

        self.page_label = QLabel("第 1/1 页")
        self.page_label.setStyleSheet("""
            QLabel {
                color: #666666;
                font-size: 13px;
                padding: 0 16px;
            }
        """)

        self.next_btn = QPushButton("下一页 ▶")
        self.next_btn.setFixedHeight(32)
        self.next_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.next_btn.clicked.connect(self._next_page)
        self.next_btn.setStyleSheet("""
            QPushButton {
                background-color: #F5F5F5;
                color: #1D1D1F;
                border: none;
                border-radius: 6px;
                padding: 0 16px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #E8E8E8;
            }
            QPushButton:disabled {
                color: #CCCCCC;
            }
        """)

        pagination_layout.addWidget(self.prev_btn)
        pagination_layout.addWidget(self.page_label)
        pagination_layout.addWidget(self.next_btn)
        pagination_layout.addStretch()

        data_layout.addLayout(pagination_layout)

        layout.addWidget(data_card, 1)
    
    def refresh_data(self):
        """刷新数据"""
        self.current_page = 1
        self._load_data()
    
    def _load_data(self):
        """加载数据"""
        data, self.total_rows = self.db_manager.get_invalid_data(
            self.current_page,
            config.PAGE_SIZE
        )
        
        self.total_pages = (self.total_rows + config.PAGE_SIZE - 1) // config.PAGE_SIZE
        
        # 更新分页信息
        self.page_label.setText(f"第 {self.current_page}/{self.total_pages} 页 (共 {self.total_rows} 条)")
        
        # 更新按钮状态
        self.prev_btn.setEnabled(self.current_page > 1)
        self.next_btn.setEnabled(self.current_page < self.total_pages)
        
        # 清除选中状态
        self.selected_ids = []
        self.select_all_checkbox.setChecked(False)
        
        # 显示数据
        self._display_data(data)
    
    def _display_data(self, data: List[Dict[str, Any]]):
        """显示数据表格"""
        self.data_table.setRowCount(len(data))
        
        for row_idx, row in enumerate(data):
            # 选择框
            checkbox = QCheckBox()
            checkbox.setChecked(False)
            checkbox.stateChanged.connect(
                lambda state, id=row['id']: self._toggle_select(state, id)
            )
            self.data_table.setCellWidget(row_idx, 0, checkbox)
            
            # ID
            self.data_table.setItem(row_idx, 1, QTableWidgetItem(str(row.get('id', ''))))
            
            # 行号
            self.data_table.setItem(row_idx, 2, QTableWidgetItem(str(row.get('row_index', ''))))
            
            # 列名
            self.data_table.setItem(row_idx, 3, QTableWidgetItem(str(row.get('column_name', ''))))
            
            # 值
            value = str(row.get('column_value', ''))
            if len(value) > 50:
                value = value[:50] + "..."
            self.data_table.setItem(row_idx, 4, QTableWidgetItem(value))
            
            # 批次
            self.data_table.setItem(row_idx, 5, QTableWidgetItem(str(row.get('import_batch', ''))))
    
    def _toggle_select(self, state, record_id):
        """切换选中状态"""
        if state == Qt.CheckState.Checked.value:
            if record_id not in self.selected_ids:
                self.selected_ids.append(record_id)
        else:
            if record_id in self.selected_ids:
                self.selected_ids.remove(record_id)
    
    def _toggle_select_all(self, state):
        """全选/取消全选"""
        if state == Qt.CheckState.Checked.value:
            # 全选当前页
            for row_idx in range(self.data_table.rowCount()):
                checkbox = self.data_table.cellWidget(row_idx, 0)
                if checkbox:
                    checkbox.setChecked(True)
        else:
            # 取消全选
            for row_idx in range(self.data_table.rowCount()):
                checkbox = self.data_table.cellWidget(row_idx, 0)
                if checkbox:
                    checkbox.setChecked(False)
    
    def _mark_as_valid(self):
        """标记选中项为有效"""
        if not self.selected_ids:
            QMessageBox.warning(self, "提示", "请先选择要标记的数据")
            return
        
        reply = QMessageBox.question(
            self,
            "确认操作",
            f"确定要将选中的 {len(self.selected_ids)} 条数据标记为有效吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db_manager.update_valid_status(self.selected_ids, 1)
                QMessageBox.information(self, "操作成功", "数据已标记为有效")
                self.refresh_data()
                self.status_updated.emit()
            except Exception as e:
                QMessageBox.critical(self, "操作失败", str(e))
    
    def _export_invalid(self):
        """导出无效数据"""
        filepath = self.exporter.export_invalid_data('xlsx')
        
        if filepath:
            QMessageBox.information(self, "导出成功", f"文件已导出到:\n{filepath}")
        else:
            QMessageBox.warning(self, "导出失败", "未能导出数据")
    
    def _prev_page(self):
        """上一页"""
        if self.current_page > 1:
            self.current_page -= 1
            self._load_data()
    
    def _next_page(self):
        """下一页"""
        if self.current_page < self.total_pages:
            self.current_page += 1
            self._load_data()
