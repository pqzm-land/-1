"""
统计分析面板 - 列选择、统计、结果展示
"""

import pandas as pd
from typing import List, Dict, Any
from loguru import logger
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QCheckBox, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QGroupBox, QScrollArea, QLabel, QProgressDialog
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
from core.analyzer import DataAnalyzer
from core.exporter import DataExporter
from ui.summary_dialog import SummaryDialog
from ui.widgets import show_info_message, show_error_message


class StatsThread(QThread):
    """统计线程"""
    finished = pyqtSignal(pd.DataFrame)
    error = pyqtSignal(str)
    
    def __init__(self, analyzer: DataAnalyzer, columns: List[str]):
        super().__init__()
        self.analyzer = analyzer
        self.columns = columns
    
    def run(self):
        try:
            if len(self.columns) == 1:
                df = self.analyzer.single_column_stats(self.columns[0])
            else:
                df = self.analyzer.multi_column_stats(self.columns)
            self.finished.emit(df)
        except Exception as e:
            self.error.emit(str(e))


class AnalysisPanel(QWidget):
    """统计分析面板"""
    
    def __init__(self, analyzer: DataAnalyzer, exporter: DataExporter):
        super().__init__()
        self.analyzer = analyzer
        self.exporter = exporter
        
        self.selected_columns = []
        self.current_stats_df = None
        self.selected_items = []  # 用于批量下载的选中项
        
        self._init_ui()
        self._refresh_columns()
    
    def _init_ui(self):
        """初始化 UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # 页面标题
        title_label = QLabel("📈 统计分析")
        title_label.setStyleSheet("""
            QLabel {
                color: #1D1D1F;
                font-size: 24px;
                font-weight: 700;
                margin-bottom: 8px;
            }
        """)
        layout.addWidget(title_label)

        # 列选择卡片
        column_card = QWidget()
        column_card.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                border-radius: 12px;
                border: 1px solid #E8E8E8;
            }
        """)
        column_layout = QVBoxLayout(column_card)
        column_layout.setContentsMargins(20, 16, 20, 16)

        # 列选择标题
        column_title = QLabel("选择统计列")
        column_title.setStyleSheet("""
            QLabel {
                color: #1D1D1F;
                font-size: 16px;
                font-weight: 600;
                margin-bottom: 12px;
            }
        """)
        column_layout.addWidget(column_title)

        # 全选复选框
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
        self.select_all_checkbox.stateChanged.connect(self._on_select_all)
        column_layout.addWidget(self.select_all_checkbox)

        # 列列表滚动区域
        self.columns_scroll = QScrollArea()
        self.columns_scroll.setStyleSheet("""
            QScrollArea {
                background-color: transparent;
                border: none;
            }
        """)
        self.columns_widget = QWidget()
        self.columns_layout = QVBoxLayout(self.columns_widget)
        self.columns_layout.setSpacing(4)
        self.columns_scroll.setWidget(self.columns_widget)
        self.columns_scroll.setWidgetResizable(True)
        self.columns_scroll.setFixedHeight(180)
        column_layout.addWidget(self.columns_scroll)

        # 操作按钮
        button_layout = QHBoxLayout()
        button_layout.setSpacing(12)

        self.stats_btn = QPushButton("🚀 开始统计")
        self.stats_btn.setFixedHeight(40)
        self.stats_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.stats_btn.clicked.connect(self._start_stats)
        self.stats_btn.setStyleSheet("""
            QPushButton {
                background-color: #4285F4;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 0 24px;
                font-size: 14px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #3367D6;
            }
            QPushButton:disabled {
                background-color: #CCCCCC;
            }
        """)

        self.batch_download_btn = QPushButton("📦 批量下载")
        self.batch_download_btn.setFixedHeight(40)
        self.batch_download_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.batch_download_btn.clicked.connect(self._batch_download)
        self.batch_download_btn.setEnabled(False)
        self.batch_download_btn.setStyleSheet("""
            QPushButton {
                background-color: #34A853;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 0 24px;
                font-size: 14px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #2D8E47;
            }
            QPushButton:disabled {
                background-color: #CCCCCC;
            }
        """)

        button_layout.addWidget(self.stats_btn)
        button_layout.addWidget(self.batch_download_btn)
        button_layout.addStretch()
        column_layout.addLayout(button_layout)

        layout.addWidget(column_card)

        # 结果卡片
        result_card = QWidget()
        result_card.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                border-radius: 12px;
                border: 1px solid #E8E8E8;
            }
        """)
        result_layout = QVBoxLayout(result_card)
        result_layout.setContentsMargins(20, 16, 20, 16)

        # 结果标题
        result_title = QLabel("📊 统计结果")
        result_title.setStyleSheet("""
            QLabel {
                color: #1D1D1F;
                font-size: 16px;
                font-weight: 600;
                margin-bottom: 12px;
            }
        """)
        result_layout.addWidget(result_title)

        # 结果表格
        self.result_table = QTableWidget()
        self.result_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.result_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.result_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.result_table.setSelectionMode(QTableWidget.SelectionMode.MultiSelection)
        self.result_table.setStyleSheet("""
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

        result_layout.addWidget(self.result_table)

        layout.addWidget(result_card, 1)
    
    def _refresh_columns(self):
        """刷新列列表"""
        # 清空现有列
        while self.columns_layout.count() > 0:
            child = self.columns_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        
        # 添加全选复选框
        self.select_all_checkbox = QCheckBox("全选")
        self.select_all_checkbox.stateChanged.connect(self._on_select_all)
        self.columns_layout.addWidget(self.select_all_checkbox)
        
        # 获取列名
        column_names = self.analyzer.get_column_names()
        
        # 创建列复选框
        self.column_checkboxes = []
        for col in column_names:
            checkbox = QCheckBox(col)
            checkbox.stateChanged.connect(lambda state, col=col: self._on_column_select(col, state))
            self.column_checkboxes.append(checkbox)
            self.columns_layout.addWidget(checkbox)
        
        self.columns_widget.update()
    
    def _on_select_all(self, state):
        """全选/取消全选"""
        checked = state == Qt.CheckState.Checked.value
        for checkbox in self.column_checkboxes:
            checkbox.setChecked(checked)
        
        # 更新选中列列表
        if checked:
            self.selected_columns = [cb.text() for cb in self.column_checkboxes]
        else:
            self.selected_columns = []
    
    def _on_column_select(self, column: str, state):
        """列选择变化"""
        if state == Qt.CheckState.Checked.value:
            if column not in self.selected_columns:
                self.selected_columns.append(column)
        else:
            if column in self.selected_columns:
                self.selected_columns.remove(column)
        
        # 更新全选状态
        all_checked = len(self.selected_columns) == len(self.column_checkboxes)
        self.select_all_checkbox.setChecked(all_checked)
    
    def _start_stats(self):
        """开始统计"""
        if not self.selected_columns:
            QMessageBox.warning(self, "警告", "请至少选择一列")
            return
        
        # 创建进度对话框
        self.progress_dialog = QProgressDialog("正在统计...", "取消", 0, 100, self)
        self.progress_dialog.setWindowModality(Qt.WindowModality.WindowModal)
        self.progress_dialog.setMinimumDuration(0)
        self.progress_dialog.setStyleSheet("""
            QProgressDialog {
                background-color: white;
                border-radius: 12px;
            }
            QProgressBar {
                border-radius: 6px;
                height: 8px;
                background-color: #E8E8E8;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #4285F4;
                border-radius: 6px;
            }
            QPushButton {
                background-color: #F5F5F5;
                color: #1D1D1F;
                border: none;
                border-radius: 6px;
                padding: 6px 16px;
            }
            QPushButton:hover {
                background-color: #E8E8E8;
            }
        """)
        
        # 创建统计线程
        self.stats_thread = StatsThread(self.analyzer, self.selected_columns)
        self.stats_thread.finished.connect(self._on_stats_finished)
        self.stats_thread.error.connect(self._on_stats_error)
        
        # 禁用按钮
        self.stats_btn.setEnabled(False)
        
        # 启动线程
        self.stats_thread.start()
    
    def _on_stats_finished(self, df: pd.DataFrame):
        """统计完成"""
        if self.progress_dialog:
            self.progress_dialog.close()
            self.progress_dialog = None
        self.stats_btn.setEnabled(True)
        self.current_stats_df = df
        
        # 清空选中项
        self.selected_items = []
        
        # 显示结果
        self._display_stats(df)
        
        # 启用批量下载按钮（如果有数据）
        self.batch_download_btn.setEnabled(not df.empty)
    
    def _on_stats_error(self, error: str):
        """统计出错"""
        if self.progress_dialog:
            self.progress_dialog.close()
            self.progress_dialog = None
        self.stats_btn.setEnabled(True)
        show_error_message(self, "统计失败", error)
    
    def _display_stats(self, df: pd.DataFrame):
        """显示统计结果"""
        if df.empty:
            self.result_table.setRowCount(0)
            self.result_table.setColumnCount(0)
            return
        
        # 确定列数（值列 + 计数 + 操作按钮）
        value_columns = [col for col in df.columns if col != 'cnt']
        total_cols = len(value_columns) + 1 + 1  # 值列 + 计数 + 操作
        
        self.result_table.setColumnCount(total_cols)
        
        # 设置表头
        headers = value_columns + ['出现次数', '操作']
        self.result_table.setHorizontalHeaderLabels(headers)
        
        # 设置行数
        self.result_table.setRowCount(len(df))
        
        # 填充数据
        for row_idx, (_, row) in enumerate(df.iterrows()):
            # 值列
            for col_idx, col_name in enumerate(value_columns):
                item = QTableWidgetItem(str(row[col_name]))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.result_table.setItem(row_idx, col_idx, item)
            
            # 计数列
            cnt_item = QTableWidgetItem(str(row['cnt']))
            cnt_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.result_table.setItem(row_idx, len(value_columns), cnt_item)
            
            # 操作按钮
        action_widget = QWidget()
        action_layout = QHBoxLayout(action_widget)
        action_layout.setContentsMargins(2, 2, 2, 2)
        action_layout.setSpacing(8)

        extract_btn = QPushButton("提取")
        extract_btn.setFixedSize(50, 24)
        extract_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        extract_btn.setStyleSheet("""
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
        extract_btn.clicked.connect(lambda _, row_idx=row_idx: self._extract_details(row_idx))

        download_btn = QPushButton("下载")
        download_btn.setFixedSize(50, 24)
        download_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        download_btn.setStyleSheet("""
            QPushButton {
                background-color: #E6F4EA;
                color: #34A853;
                border: none;
                border-radius: 4px;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #CCE8D5;
            }
        """)
        download_btn.clicked.connect(lambda _, row_idx=row_idx: self._download_single(row_idx))

        action_layout.addWidget(extract_btn)
        action_layout.addWidget(download_btn)

        self.result_table.setCellWidget(row_idx, total_cols - 1, action_widget)
        self.result_table.setColumnWidth(total_cols - 1, 120)
    
    def _extract_details(self, row_idx: int):
        """提取明细"""
        if self.current_stats_df is None or self.current_stats_df.empty:
            return
        
        row = self.current_stats_df.iloc[row_idx]
        value_columns = [col for col in self.current_stats_df.columns if col != 'cnt']
        
        if len(value_columns) == 1:
            # 单列
            column_name = value_columns[0]
            value = row[column_name]
            
            dialog = SummaryDialog(self.analyzer, self.exporter, column_name, value)
            dialog.exec()
        else:
            # 多列组合
            columns = value_columns
            values = [row[col] for col in value_columns]
            
            dialog = SummaryDialog(
                self.analyzer, self.exporter,
                "+".join(columns), "+".join(str(v) for v in values),
                is_multi=True, columns=columns, values=values
            )
            dialog.exec()
    
    def _download_single(self, row_idx: int):
        """下载单个汇总表"""
        if self.current_stats_df is None or self.current_stats_df.empty:
            return
        
        row = self.current_stats_df.iloc[row_idx]
        value_columns = [col for col in self.current_stats_df.columns if col != 'cnt']
        
        # 提取明细数据
        try:
            if len(value_columns) == 1:
                column_name = value_columns[0]
                value = row[column_name]
                df_details = self.analyzer.extract_details(column_name, value)
                column_display = column_name
                value_display = value
            else:
                columns = value_columns
                values = [row[col] for col in value_columns]
                df_details = self.analyzer.extract_combo_details(columns, values)
                column_display = "+".join(columns)
                value_display = "+".join(str(v) for v in values)
            
            logger.info(f"准备导出: 列={column_display}, 值={value_display}, 数量={row['cnt']}")
            logger.info(f"明细数据行数: {len(df_details)}")
            
            # 导出
            filepath = self.exporter.export_single_table(
                df_details,
                column_display,
                value_display,
                row['cnt']
            )
            
            if filepath:
                show_info_message(self, "导出成功", f"文件已导出到:\n{filepath}")
            else:
                show_error_message(self, "导出失败", "无法导出文件，请查看日志了解详细信息")
                
        except Exception as e:
            logger.error(f"下载失败: {type(e).__name__} - {e}")
            show_error_message(self, "导出失败", f"{type(e).__name__}: {str(e)}")
    
    def _batch_download(self):
        """批量下载"""
        if self.current_stats_df is None or self.current_stats_df.empty:
            return
        
        # 获取选中的行
        selected_rows = []
        for item in self.result_table.selectedItems():
            row_idx = item.row()
            if row_idx not in selected_rows:
                selected_rows.append(row_idx)
        
        if not selected_rows:
            QMessageBox.warning(self, "警告", "请先选择要导出的项")
            return
        
        # 询问合并还是分开导出
        reply = QMessageBox.question(
            self, "批量下载", 
            "选择导出方式:\n\n"
            "是(Y): 合并为一个多Sheet Excel文件\n"
            "否(N): 导出为多个单独文件",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        merge = reply == QMessageBox.StandardButton.Yes
        
        # 准备数据
        tables_list = []
        value_columns = [col for col in self.current_stats_df.columns if col != 'cnt']
        
        for row_idx in selected_rows:
            row = self.current_stats_df.iloc[row_idx]
            
            try:
                if len(value_columns) == 1:
                    column_name = value_columns[0]
                    value = row[column_name]
                    df_details = self.analyzer.extract_details(column_name, value)
                    column_display = column_name
                    value_display = value
                else:
                    columns = value_columns
                    values = [row[col] for col in value_columns]
                    df_details = self.analyzer.extract_combo_details(columns, values)
                    column_display = "+".join(columns)
                    value_display = "+".join(str(v) for v in values)
                
                tables_list.append({
                    'df': df_details,
                    'column': column_display,
                    'value': value_display,
                    'count': row['cnt']
                })
            except Exception as e:
                QMessageBox.warning(self, "警告", f"处理第 {row_idx + 1} 行时出错: {str(e)}")
        
        if not tables_list:
            show_error_message(self, "错误", "没有可导出的数据")
            return
        
        # 创建进度对话框
        progress_dialog = QProgressDialog("正在批量导出...", "取消", 0, 100, self)
        progress_dialog.setWindowModality(Qt.WindowModality.WindowModal)
        progress_dialog.setMinimumDuration(0)
        
        # 执行导出
        try:
            files = self.exporter.export_batch(
                tables_list,
                merge=merge,
                progress_callback=lambda p, m: progress_dialog.setValue(p)
            )
            
            progress_dialog.close()
            
            if files:
                if merge:
                    show_info_message(self, "批量导出成功", f"文件已导出到:\n{files[0]}")
                else:
                    show_info_message(self, "批量导出成功", f"已成功导出 {len(files)} 个文件")
            else:
                show_error_message(self, "导出失败", "无法导出文件")
                
        except Exception as e:
            progress_dialog.close()
            show_error_message(self, "导出失败", str(e))
