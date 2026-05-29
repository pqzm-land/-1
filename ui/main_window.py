"""
主窗口模块 - PyQt6 主窗口布局与导航（简洁现代风格）
"""

import sys
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget,
    QPushButton, QProgressDialog, QMessageBox, QLabel, QFileDialog,
    QFrame, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QFont, QIcon, QColor, QPainter, QBrush, QPen
from loguru import logger
import config
from core.db_manager import DatabaseManager
from core.importer import ExcelImporter
from core.analyzer import DataAnalyzer
from core.exporter import DataExporter
from ui.analysis_panel import AnalysisPanel
from ui.batch_manager import BatchManagerPanel
from ui.invalid_data_panel import InvalidDataPanel


class ImportThread(QThread):
    """导入线程"""
    progress_update = pyqtSignal(int, str)
    finished = pyqtSignal(bool, str)

    def __init__(self, db_manager, file_path):
        super().__init__()
        self.db_manager = db_manager
        self.file_path = file_path

    def run(self):
        try:
            importer = ExcelImporter(self.db_manager)
            success = importer.import_file(
                self.file_path,
                progress_callback=lambda p, m: self.progress_update.emit(p, m)
            )
            summary = importer.get_import_summary()
            msg = f"导入完成！总行数: {summary['total_rows']}, 有效: {summary['valid_rows']}, 无效: {summary['invalid_rows']}"
            self.finished.emit(success, msg)
        except Exception as e:
            logger.error(f"导入线程异常: {e}")
            self.finished.emit(False, str(e))


class SideNavButton(QPushButton):
    """侧边导航按钮"""
    def __init__(self, text, icon_text="", parent=None):
        super().__init__(text, parent)
        self.icon_text = icon_text
        self.is_active = False
        self.setFixedHeight(48)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._set_style()

    def _set_style(self):
        self.setStyleSheet("""
            SideNavButton {
                background-color: transparent;
                color: #666666;
                border: none;
                border-radius: 8px;
                padding: 12px 16px;
                text-align: left;
                font-size: 14px;
                font-weight: 500;
            }
            SideNavButton:hover {
                background-color: #F5F5F7;
                color: #1D1D1F;
            }
            SideNavButton.active {
                background-color: #E8F0FE;
                color: #4285F4;
                font-weight: 600;
            }
        """)

    def set_active(self, active):
        self.is_active = active
        if active:
            self.setStyleSheet("""
                SideNavButton {
                    background-color: #E8F0FE;
                    color: #4285F4;
                    border: none;
                    border-radius: 8px;
                    padding: 12px 16px;
                    text-align: left;
                    font-size: 14px;
                    font-weight: 600;
                }
            """)
        else:
            self._set_style()


class MainWindow(QMainWindow):
    """主窗口 - 简洁现代风格"""

    def __init__(self, db_manager: DatabaseManager):
        super().__init__()
        self.db_manager = db_manager
        self.analyzer = DataAnalyzer(db_manager)
        self.exporter = DataExporter(db_manager)
        self.import_thread = None
        self.progress_dialog = None
        self.current_nav_index = 0

        self._init_ui()
        self._apply_styles()

    def _init_ui(self):
        """初始化 UI"""
        self.setWindowTitle(config.WINDOW_TITLE)
        self.setGeometry(100, 100, config.WINDOW_WIDTH, config.WINDOW_HEIGHT)
        self.setMinimumSize(1000, 700)

        # 中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 主布局
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 左侧导航栏
        self._create_sidebar(main_layout)

        # 右侧内容区
        self._create_content_area(main_layout)

        # 状态栏
        self.status_bar = self.statusBar()
        self.status_bar.setStyleSheet("""
            QStatusBar {
                background-color: #FAFAFA;
                color: #666666;
                border-top: 1px solid #EEEEEE;
                padding: 4px 16px;
            }
        """)
        self.status_bar.showMessage("就绪")

        # 刷新统计信息
        self._update_stats()

    def _create_sidebar(self, main_layout):
        """创建左侧导航栏"""
        sidebar = QFrame()
        sidebar.setFixedWidth(220)
        sidebar.setStyleSheet("""
            QFrame {
                background-color: #FFFFFF;
                border-right: 1px solid #EEEEEE;
            }
        """)

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(12, 24, 12, 24)
        sidebar_layout.setSpacing(8)

        # Logo区域
        logo_label = QLabel("📊 数据分析")
        logo_label.setStyleSheet("""
            QLabel {
                color: #1D1D1F;
                font-size: 18px;
                font-weight: 700;
                padding: 8px 12px;
                margin-bottom: 16px;
            }
        """)
        sidebar_layout.addWidget(logo_label)

        # 导航按钮
        self.nav_buttons = []

        nav_items = [
            ("📈 统计分析", 0),
            ("📦 批次管理", 1),
            ("⚠️ 无效数据", 2),
        ]

        for text, index in nav_items:
            btn = SideNavButton(text)
            btn.clicked.connect(lambda checked, i=index: self._switch_page(i))
            sidebar_layout.addWidget(btn)
            self.nav_buttons.append(btn)

        # 设置第一个为激活状态
        self.nav_buttons[0].set_active(True)

        sidebar_layout.addStretch()

        # 底部导入按钮
        import_btn = QPushButton("📥 导入数据")
        import_btn.setFixedHeight(44)
        import_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        import_btn.setStyleSheet("""
            QPushButton {
                background-color: #4285F4;
                color: white;
                border: none;
                border-radius: 10px;
                font-size: 14px;
                font-weight: 600;
                margin: 0 8px;
            }
            QPushButton:hover {
                background-color: #3367D6;
            }
            QPushButton:disabled {
                background-color: #CCCCCC;
            }
        """)
        import_btn.clicked.connect(self._start_import)
        self.import_btn = import_btn
        sidebar_layout.addWidget(import_btn)

        # 统计信息
        self.stats_label = QLabel("暂无数据")
        self.stats_label.setStyleSheet("""
            QLabel {
                color: #888888;
                font-size: 11px;
                padding: 8px 12px;
                margin-top: 8px;
            }
        """)
        sidebar_layout.addWidget(self.stats_label)

        main_layout.addWidget(sidebar)

    def _create_content_area(self, main_layout):
        """创建右侧内容区"""
        self.content_stack = QStackedWidget()

        # 创建各个面板
        self.analysis_panel = AnalysisPanel(self.analyzer, self.exporter)
        self.batch_panel = BatchManagerPanel(self.db_manager)
        self.batch_panel.batch_deleted.connect(self._on_batch_deleted)
        self.invalid_panel = InvalidDataPanel(self.db_manager)
        self.invalid_panel.status_updated.connect(self._on_status_updated)

        self.content_stack.addWidget(self.analysis_panel)
        self.content_stack.addWidget(self.batch_panel)
        self.content_stack.addWidget(self.invalid_panel)

        main_layout.addWidget(self.content_stack, 1)

    def _apply_styles(self):
        """应用全局样式"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #F5F5F7;
            }
            QWidget {
                font-family: "Microsoft YaHei", "PingFang SC", sans-serif;
            }
            QLabel {
                color: #1D1D1F;
            }
        """)

    def _switch_page(self, index):
        """切换页面"""
        if self.current_nav_index == index:
            return

        # 更新导航按钮状态
        self.nav_buttons[self.current_nav_index].set_active(False)
        self.nav_buttons[index].set_active(True)
        self.current_nav_index = index

        # 切换内容
        self.content_stack.setCurrentIndex(index)

    def _start_import(self):
        """开始导入 Excel"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择 Excel 文件",
            "",
            "Excel 文件 (*.xlsx *.xls)"
        )

        if not file_path:
            return

        self.progress_dialog = QProgressDialog("正在导入...", "取消", 0, 100, self)
        self.progress_dialog.setWindowModality(Qt.WindowModality.WindowModal)
        self.progress_dialog.setMinimumDuration(0)
        self.progress_dialog.canceled.connect(self._cancel_import)
        self.progress_dialog.setStyleSheet("""
            QProgressDialog {
                background-color: white;
                border-radius: 12px;
            }
            QProgressBar {
                border-radius: 6px;
                height: 8px;
                background-color: #E8E8E8;
            }
            QProgressBar::chunk {
                background-color: #4285F4;
                border-radius: 6px;
            }
        """)

        self.import_thread = ImportThread(self.db_manager, file_path)
        self.import_thread.progress_update.connect(self._update_progress)
        self.import_thread.finished.connect(self._import_finished)
        self.import_thread.start()

        self.import_btn.setEnabled(False)

    def _update_progress(self, progress, message):
        """更新进度"""
        if self.progress_dialog:
            self.progress_dialog.setValue(progress)
            self.progress_dialog.setLabelText(message)
            self.status_bar.showMessage(message)

    def _cancel_import(self):
        """取消导入"""
        if self.import_thread:
            self.import_thread.terminate()
            self.import_thread.wait()
        self._cleanup_import()

    def _import_finished(self, success, message):
        """导入完成"""
        self._cleanup_import()

        if success:
            QMessageBox.information(self, "导入成功", message)
            self.analysis_panel._refresh_columns()
            self.batch_panel.refresh_batches()
            self.invalid_panel.refresh_data()
            self._update_stats()
        else:
            QMessageBox.critical(self, "导入失败", message)

    def _cleanup_import(self):
        """清理导入资源"""
        if self.progress_dialog:
            self.progress_dialog.close()
            self.progress_dialog = None
        self.import_thread = None
        self.import_btn.setEnabled(True)
        self.status_bar.showMessage("就绪")

    def _update_stats(self):
        """更新统计信息"""
        stats = self.db_manager.get_total_stats()
        self.stats_label.setText(
            f"总记录: {stats['total_records']:,}\n有效: {stats['valid_records']:,}\n无效: {stats['invalid_records']:,}\n批次: {stats['total_batches']}"
        )

    def _on_batch_deleted(self):
        """批次删除后刷新"""
        self.analysis_panel._refresh_columns()
        self.invalid_panel.refresh_data()
        self._update_stats()

    def _on_status_updated(self):
        """状态更新后刷新"""
        self.analysis_panel._refresh_columns()
        self._update_stats()
