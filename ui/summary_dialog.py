"""
汇总表格弹窗 - 展示明细数据并提供下载功能
"""

import pandas as pd
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QProgressDialog, QGroupBox, QWidget
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
from core.analyzer import DataAnalyzer
from core.exporter import DataExporter


class ExportThread(QThread):
    """导出线程"""
    progress_update = pyqtSignal(int, str)
    finished = pyqtSignal(bool, str)
    
    def __init__(self, exporter, df, column, value, count):
        super().__init__()
        self.exporter = exporter
        self.df = df
        self.column = column
        self.value = value
        self.count = count
    
    def run(self):
        try:
            filepath = self.exporter.export_single_table(
                self.df,
                self.column,
                self.value,
                self.count,
                lambda p, m: self.progress_update.emit(p, m)
            )
            if filepath:
                self.finished.emit(True, filepath)
            else:
                self.finished.emit(False, "导出失败")
        except Exception as e:
            self.finished.emit(False, str(e))


class SummaryDialog(QDialog):
    """汇总表格弹窗"""
    
    def __init__(self, analyzer: DataAnalyzer, exporter: DataExporter,
                 column: str, value: str, is_multi: bool = False,
                 columns: list = None, values: list = None):
        super().__init__()
        self.analyzer = analyzer
        self.exporter = exporter
        self.column = column
        self.value = value
        self.is_multi = is_multi
        self.columns = columns or []
        self.values = values or []
        
        self.df = None
        self.stats = None
        
        self._init_ui()
        self._load_data()
    
    def _init_ui(self):
        """初始化 UI"""
        self.setWindowTitle("汇总表格")
        self.setMinimumSize(1000, 600)
        
        layout = QVBoxLayout(self)
        
        # 统计摘要区域
        self.summary_group = QGroupBox("统计摘要")
        summary_layout = QHBoxLayout(self.summary_group)
        
        self.summary_labels = []
        summary_items = [
            ("值内容", ""),
            ("总条数", ""),
            ("有效条数", ""),
            ("无效条数", "")
        ]
        
        for label, value in summary_items:
            item_layout = QVBoxLayout()
            label_widget = QLabel(label)
            label_widget.setStyleSheet("color: #666; font-size: 12px;")
            value_widget = QLabel(value)
            value_widget.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
            item_layout.addWidget(label_widget)
            item_layout.addWidget(value_widget)
            self.summary_labels.append(value_widget)
            summary_layout.addLayout(item_layout)
            summary_layout.addStretch()
        
        layout.addWidget(self.summary_group)
        
        # 操作按钮区域
        button_layout = QHBoxLayout()
        
        self.export_btn = QPushButton("下载 Excel")
        self.export_btn.clicked.connect(self._export_data)
        self.export_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #ccc;
            }
        """)
        
        button_layout.addStretch()
        button_layout.addWidget(self.export_btn)
        
        layout.addLayout(button_layout)
        
        # 数据表格区域
        table_group = QGroupBox("明细数据")
        table_layout = QVBoxLayout(table_group)
        
        self.data_table = QTableWidget()
        self.data_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.data_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.data_table.verticalHeader().setVisible(False)
        
        table_layout.addWidget(self.data_table)
        layout.addWidget(table_group)
    
    def _load_data(self):
        """加载数据"""
        try:
            if self.is_multi:
                # 多列组合查询
                self.df = self.analyzer.extract_combo_details(self.columns, self.values)
                self.stats = self.analyzer.get_combo_stats(self.columns, self.values)
                # 构建显示值
                display_value = " + ".join([f"{c}={v}" for c, v in zip(self.columns, self.values)])
            else:
                # 单列查询
                self.df = self.analyzer.extract_details(self.column, self.value)
                self.stats = self.analyzer.get_column_stats(self.column, self.value)
                display_value = f"{self.column}={self.value}"
            
            # 更新摘要信息
            self.summary_labels[0].setText(display_value)
            self.summary_labels[1].setText(str(self.stats['total']))
            self.summary_labels[2].setText(str(self.stats['valid']))
            self.summary_labels[3].setText(str(self.stats['invalid']))
            
            # 显示数据表格
            self._display_data()
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载数据失败: {str(e)}")
    
    def _display_data(self):
        """显示数据表格"""
        if self.df.empty:
            self.data_table.setRowCount(0)
            self.data_table.setColumnCount(0)
            self.export_btn.setEnabled(False)
            return
        
        # 设置表格
        self.data_table.setColumnCount(len(self.df.columns))
        self.data_table.setHorizontalHeaderLabels(self.df.columns.tolist())
        self.data_table.setRowCount(len(self.df))
        
        for row_idx, (_, row) in enumerate(self.df.iterrows()):
            for col_idx, (col_name, value) in enumerate(row.items()):
                item = QTableWidgetItem(str(value) if value is not None else '')
                # 如果是状态标记列，无效数据高亮
                if col_name == '状态标记' and str(value) == '无效':
                    item.setBackground(Qt.GlobalColor.red)
                    item.setForeground(Qt.GlobalColor.white)
                self.data_table.setItem(row_idx, col_idx, item)
        
        self.export_btn.setEnabled(True)
    
    def _export_data(self):
        """导出数据"""
        if self.df.empty:
            QMessageBox.warning(self, "警告", "没有数据可导出")
            return
        
        # 创建进度对话框
        self.progress_dialog = QProgressDialog("正在导出...", "取消", 0, 100, self)
        self.progress_dialog.setWindowModality(Qt.WindowModality.WindowModal)
        self.progress_dialog.setMinimumDuration(0)
        
        # 创建导出线程
        self.export_thread = ExportThread(
            self.exporter,
            self.df,
            self.column if not self.is_multi else "+".join(self.columns),
            self.value if not self.is_multi else "+".join(str(v) for v in self.values),
            self.stats['total']
        )
        self.export_thread.progress_update.connect(self._update_export_progress)
        self.export_thread.finished.connect(self._export_finished)
        
        # 禁用导出按钮
        self.export_btn.setEnabled(False)
        
        # 启动线程
        self.export_thread.start()
    
    def _update_export_progress(self, progress, message):
        """更新导出进度"""
        if self.progress_dialog:
            self.progress_dialog.setValue(progress)
            self.progress_dialog.setLabelText(message)
    
    def _export_finished(self, success, message):
        """导出完成"""
        self.progress_dialog = None
        self.export_btn.setEnabled(True)
        
        if success:
            QMessageBox.information(self, "导出成功", f"文件已导出到:\n{message}")
        else:
            QMessageBox.critical(self, "导出失败", message)
