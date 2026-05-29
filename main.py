"""
Excel 重复数据分析工具
主入口文件
"""

import sys
import os

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

# 设置环境变量，确保子模块可以正确导入
os.environ['EXCEL_ANALYZER_ROOT'] = project_root

# 配置日志
from loguru import logger
import config

logger.add(
    os.path.join(config.LOG_DIR, 'app.log'),
    level=config.LOG_LEVEL,
    format=config.LOG_FORMAT,
    rotation='10 MB',
    retention='7 days'
)

# 导入 Qt 组件
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from ui.main_window import MainWindow
from core.db_manager import DatabaseManager


def main():
    """主函数"""
    logger.info("启动 Excel 重复数据分析工具")
    
    db_manager = None
    
    try:
        # 创建应用
        app = QApplication(sys.argv)

        # 设置应用属性
        app.setApplicationName(config.WINDOW_TITLE)

        # 设置全局字体
        font = QFont("Microsoft YaHei", 10)
        app.setFont(font)

        # 创建数据库连接
        db_manager = DatabaseManager()
        
        # 创建主窗口
        window = MainWindow(db_manager)
        window.show()

        # 运行应用
        exit_code = app.exec()
        
        logger.info(f"应用正常退出，退出码: {exit_code}")
        sys.exit(exit_code)
        
    except Exception as e:
        logger.error(f"应用启动失败: {type(e).__name__} - {e}")
        import traceback
        logger.error(f"堆栈跟踪:\n{traceback.format_exc()}")
        
        # 显示错误对话框
        try:
            from PyQt6.QtWidgets import QMessageBox
            msg_box = QMessageBox()
            msg_box.setIcon(QMessageBox.Icon.Critical)
            msg_box.setWindowTitle("启动失败")
            msg_box.setText(f"应用启动失败: {str(e)}")
            msg_box.setDetailedText(traceback.format_exc())
            msg_box.exec()
        except:
            pass
            
        sys.exit(1)
        
    finally:
        # 确保关闭数据库连接
        if db_manager:
            try:
                db_manager.close()
            except Exception as e:
                logger.error(f"关闭数据库连接失败: {e}")


if __name__ == '__main__':
    main()
