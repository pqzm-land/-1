"""
明细弹窗 - 显示重复项详细信息并支持导出
"""

import json
from typing import List, Tuple, Dict, Any
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QGroupBox, QScrollArea, QWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from core.db_manager import DatabaseManager
from core.exporter import DataExporter
import config


class DetailDialog(QDialog):
    """明细查看弹窗"""
    
    def __init__(self, db_manager: DatabaseManager, conditions: List[Tuple[str, str]]):
        super().__init__()
        self.db_manager = db_manager
        self.exporter = DataExporter(db_manager)
        self.conditions = conditions
        self.current_page = 1
        self.total_pages = 1
        self.total_rows = 0
        self.all_columns = []  # 所有列名
        
        self._init_ui()
    
    def _init_ui(self):
        """初始化 UI"""
        self.setWindowTitle("重复数据明细")
        self.setMinimumSize(800, 600)
        
        layout = QVBoxLayout(self)
        
        # 标题区域
        title_section = self._create_title_section()
        layout.addWidget(title_section)
        
        # 数据表格
        table_group = QGroupBox("明细数据")
        table_layout = QVBoxLayout(table_group)
        
        self.data_table = QTableWidget()
        self.data_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.data_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        
        table_layout.addWidget(self.data_table)
        
        # 分页控件
        pagination_layout = QHBoxLayout()
        
        self.prev_btn = QPushButton("上一页")
        self.prev_btn.clicked.connect(self._prev_page)
        
        self.page_label = QLabel("第 1/1 页")
        
        self.next_btn = QPushButton("下一页")
        self.next_btn.clicked.connect(self._next_page)
        
        pagination_layout.addWidget(self.prev_btn)
        pagination_layout.addWidget(self.page_label)
        pagination_layout.addWidget(self.next_btn)
        pagination_layout.addStretch()
        
        table_layout.addLayout(pagination_layout)
        
        layout.addWidget(table_group)
        
        # 操作按钮
        buttons_widget = self._create_buttons_section()
        layout.addWidget(buttons_widget)
        
        # 加载数据
        self._load_details()
    
    def _create_title_section(self) -> QWidget:
        """创建标题区域"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        
        # 标题
        title = QLabel("重复数据明细")
        title.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
        
        # 条件信息
        condition_text = " | ".join([f"{col} = {val}" for col, val in self.conditions])
        info = QLabel(f"筛选条件: {condition_text}")
        info.setStyleSheet("color: #666;")
        
        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(info)
        
        return widget
    
    def _create_buttons_section(self) -> QWidget:
        """创建按钮区域"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        
        # 导出按钮
        self.export_xlsx_btn = QPushButton("导出 Excel")
        self.export_xlsx_btn.clicked.connect(lambda: self._export('xlsx'))
        
        self.export_csv_btn = QPushButton("导出 CSV")
        self.export_csv_btn.clicked.connect(lambda: self._export('csv'))
        
        # 关闭按钮
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.close)
        
        layout.addStretch()
        layout.addWidget(self.export_xlsx_btn)
        layout.addWidget(self.export_csv_btn)
        layout.addWidget(close_btn)
        
        return widget
    
    def _load_details(self):
        """加载明细数据"""
        data, self.total_rows = self.db_manager.get_details_multi(
            self.conditions, 
            self.current_page, 
            config.PAGE_SIZE
        )
        
        self.total_pages = (self.total_rows + config.PAGE_SIZE - 1) // config.PAGE_SIZE
        
        # 更新分页信息
        self.page_label.setText(f"第 {self.current_page}/{self.total_pages} 页 (共 {self.total_rows} 条)")
        
        # 更新按钮状态
        self.prev_btn.setEnabled(self.current_page > 1)
        self.next_btn.setEnabled(self.current_page < self.total_pages)
        
        # 显示数据
        self._display_data(data)
    
    def _display_data(self, data: List[Dict[str, Any]]):
        """显示数据表格"""
        if not data:
            self.data_table.setRowCount(0)
            self.data_table.setColumnCount(0)
            return
        
        # 获取所有行的完整数据
        full_data = []
        for item in data:
            row_data = self.db_manager.get_row_data(item['id'])
            full_data.append(row_data)
        
        # 获取所有字段名
        all_fields = set()
        for row in full_data:
            all_fields.update(row.keys())
        
        # 移除内部字段，按固定顺序排列
        internal_fields = ['id', 'row_index', 'import_batch', 'is_valid', 'raw_json', 'created_at']
        data_fields = sorted([f for f in all_fields if f not in internal_fields])
        
        # 组合字段顺序
        display_fields = ['row_index'] + data_fields
        
        self.all_columns = display_fields
        
        # 设置表格
        self.data_table.setColumnCount(len(display_fields))
        self.data_table.setHorizontalHeaderLabels(display_fields)
        self.data_table.setRowCount(len(full_data))
        
        for row_idx, row in enumerate(full_data):
            for col_idx, field in enumerate(display_fields):
                value = row.get(field, '')
                item = QTableWidgetItem(str(value))
                # 如果是行索引，居中显示
                if field == 'row_index':
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.data_table.setItem(row_idx, col_idx, item)
    
    def _prev_page(self):
        """上一页"""
        if self.current_page > 1:
            self.current_page -= 1
            self._load_details()
    
    def _next_page(self):
        """下一页"""
        if self.current_page < self.total_pages:
            self.current_page += 1
            self._load_details()
    
    def _export(self, format: str):
        """导出"""
        conditions_dict = [{col: val} for col, val in self.conditions]
        filepath = self.exporter.export_details_multi(conditions_dict, "明细数据", format)
        
        if filepath:
            QMessageBox.information(self, "导出成功", f"文件已导出到:\n{filepath}")
        else:
            QMessageBox.critical(self, "错误", f"导出失败")
