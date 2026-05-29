"""
虚拟表格组件
用于显示大量数据，支持虚拟滚动
"""

from PyQt5.QtWidgets import (
    QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QMenu, QAction
)
from PyQt5.QtCore import Qt, QAbstractTableModel, QModelIndex, pyqtSignal
from PyQt5.QtGui import QColor, QFont
from typing import List, Dict, Any, Optional
import config


class VirtualTable(QTableWidget):
    """虚拟表格组件"""

    item_double_clicked = pyqtSignal(int, int)  # row, column
    column_header_clicked = pyqtSignal(int)  # column

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        """初始化 UI"""
        # 设置列和行
        self.setColumnCount(0)
        self.setRowCount(0)

        # 表头设置
        self.horizontalHeader().setStretchLastSection(True)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)

        # 行头设置
        self.verticalHeader().setVisible(True)
        self.verticalHeader().setSectionResizeMode(QHeaderView.Fixed)
        self.verticalHeader().setDefaultSectionSize(25)

        # 表格样式
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)

        # 虚拟滚动优化（QTableWidget 默认支持）

        # 样式表
        self.setStyleSheet("""
            QTableWidget {
                border: 1px solid #ddd;
                gridline-color: #e0e0e0;
                background-color: white;
            }
            QTableWidget::item {
                padding: 5px;
            }
            QTableWidget::item:selected {
                background-color: #0078d7;
                color: white;
            }
            QHeaderView::section {
                background-color: #f5f5f5;
                padding: 5px;
                border: 1px solid #ddd;
                font-weight: bold;
            }
        """)

        # 连接信号
        self.itemDoubleClicked.connect(lambda item: self._on_item_double_clicked(item))
        self.horizontalHeader().sectionClicked.connect(self.column_header_clicked.emit)

        # 右键菜单
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)

    def set_columns(self, columns: List[str]):
        """
        设置列

        Args:
            columns: 列名列表
        """
        self.setColumnCount(len(columns))
        self.setHorizontalHeaderLabels(columns)

    def load_data(self, data: List[Dict[str, Any]]):
        """
        加载数据

        Args:
            data: 数据列表
        """
        if not data:
            self.setRowCount(0)
            return

        # 获取列名
        if self.columnCount() == 0:
            columns = list(data[0].keys())
            self.set_columns(columns)

        # 设置行数
        self.setRowCount(len(data))

        # 填充数据
        for row, item in enumerate(data):
            for col, column_name in enumerate(self.columnNames()):
                value = item.get(column_name, '')
                table_item = QTableWidgetItem(str(value))

                # 设置对齐
                table_item.setTextAlignment(Qt.AlignCenter)

                self.setItem(row, col, table_item)

        # 调整列宽
        self.resizeColumnsToContents()

    def columnNames(self) -> List[str]:
        """获取列名列表"""
        return [self.horizontalHeaderItem(i).text() for i in range(self.columnCount())]

    def get_selected_rows(self) -> List[int]:
        """获取选中的行"""
        selected_rows = set()
        for item in self.selectedItems():
            selected_rows.add(item.row())
        return sorted(list(selected_rows))

    def get_row_data(self, row: int) -> Optional[Dict[str, Any]]:
        """
        获取行数据

        Args:
            row: 行索引

        Returns:
            行数据字典
        """
        if row < 0 or row >= self.rowCount():
            return None

        data = {}
        for col in range(self.columnCount()):
            column_name = self.columnNames()[col]
            item = self.item(row, col)
            data[column_name] = item.text() if item else ''

        return data

    def get_all_data(self) -> List[Dict[str, Any]]:
        """获取所有数据"""
        data = []
        for row in range(self.rowCount()):
            data.append(self.get_row_data(row))
        return data

    def clear(self):
        """清空数据"""
        self.setRowCount(0)
        self.setColumnCount(0)

    def highlight_rows(self, rows: List[int], color: QColor = None):
        """
        高亮行

        Args:
            rows: 行索引列表
            color: 颜色
        """
        if color is None:
            color = QColor(255, 255, 0, 100)  # 黄色半透明

        for row in rows:
            for col in range(self.columnCount()):
                item = self.item(row, col)
                if item:
                    item.setBackground(color)

    def clear_highlight(self):
        """清除高亮"""
        for row in range(self.rowCount()):
            for col in range(self.columnCount()):
                item = self.item(row, col)
                if item:
                    item.setBackground(QColor(255, 255, 255))

    def _on_item_double_clicked(self, item: QTableWidgetItem):
        """双击项目事件"""
        self.item_double_clicked.emit(item.row(), item.column())

    def _show_context_menu(self, position):
        """显示右键菜单"""
        menu = QMenu(self)

        # 复制动作
        copy_action = QAction("复制", self)
        copy_action.triggered.connect(self._copy_selection)
        menu.addAction(copy_action)

        # 复制整行动作
        copy_row_action = QAction("复制整行", self)
        copy_row_action.triggered.connect(self._copy_row)
        menu.addAction(copy_row_action)

        menu.exec_(self.viewport().mapToGlobal(position))

    def _copy_selection(self):
        """复制选中内容"""
        items = self.selectedItems()
        if not items:
            return

        # 获取选中的文本
        texts = []
        for item in items:
            texts.append(item.text())

        # 复制到剪贴板
        clipboard = QApplication.clipboard()
        clipboard.setText('\t'.join(texts))

    def _copy_row(self):
        """复制整行"""
        rows = self.get_selected_rows()
        if not rows:
            return

        # 获取行的文本
        texts = []
        for row in rows:
            row_texts = []
            for col in range(self.columnCount()):
                item = self.item(row, col)
                row_texts.append(item.text() if item else '')
            texts.append('\t'.join(row_texts))

        # 复制到剪贴板
        clipboard = QApplication.clipboard()
        clipboard.setText('\n'.join(texts))

    def sort_by_column(self, column: int, order: Qt.SortOrder = Qt.DescendingOrder):
        """
        按列排序

        Args:
            column: 列索引
            order: 排序顺序
        """
        self.sortItems(column, order)

    def filter_rows(self, keyword: str, column: int = None):
        """
        筛选行

        Args:
            keyword: 关键词
            column: 列索引，None 表示所有列
        """
        for row in range(self.rowCount()):
            show_row = False

            if column is not None:
                # 搜索特定列
                item = self.item(row, column)
                if item and keyword.lower() in item.text().lower():
                    show_row = True
            else:
                # 搜索所有列
                for col in range(self.columnCount()):
                    item = self.item(row, col)
                    if item and keyword.lower() in item.text().lower():
                        show_row = True
                        break

            self.setRowHidden(row, not show_row)
