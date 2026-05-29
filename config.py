"""
Excel 重复数据分析工具 - 配置文件
"""

import os
from pathlib import Path

# ========== 路径配置 ==========
# 使用程序目录作为数据存储目录（避免权限问题）
APP_ROOT = os.path.dirname(os.path.abspath(__file__))
APP_DATA_DIR = os.path.join(APP_ROOT, "data")
os.makedirs(APP_DATA_DIR, exist_ok=True)

# 数据库路径
DATABASE_PATH = os.path.join(APP_DATA_DIR, "excel_analyzer.db")

# 缓存目录
CACHE_DIR = os.path.join(APP_DATA_DIR, "cache")
os.makedirs(CACHE_DIR, exist_ok=True)

# 导出目录
EXPORT_DIR = os.path.join(APP_DATA_DIR, "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)

# 日志目录
LOG_DIR = os.path.join(APP_DATA_DIR, "logs")
os.makedirs(LOG_DIR, exist_ok=True)

# ========== 数据库配置 ==========
DATABASE_TIMEOUT = 60  # 连接超时时间（秒）
BATCH_INSERT_SIZE = 10000  # 批量插入大小
MAX_ROWS_PER_QUERY = 1000  # 单次查询最大行数

# ========== Excel 配置 ==========
EXCEL_ENGINE = 'openpyxl'  # Excel 读取引擎
CHUNK_SIZE = 50000  # 分块读取大小

# ========== 统计配置 ==========
DEFAULT_TOP_N = 100  # 默认显示前 N 条
MAX_STATS_RESULTS = 10000  # 最大统计结果数

# ========== UI 配置 ==========
WINDOW_TITLE = "Excel 重复数据分析工具"
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800

# 分页配置
PAGE_SIZE = 100  # 每页行数
MAX_VISIBLE_PAGES = 10  # 最大可见页码数

# ========== 无效数据标记 ==========
INVALID_MARKERS = [
    '无效',
    '作废',
    '删除',
    '错误',
    'N/A',
    'null',
    'NULL',
    '',
    'None',
    'none'
]

# ========== 支持的统计维度类型 ==========
DIMENSION_TYPES = {
    '文本': 'text',
    '数字': 'number',
    '日期': 'date',
    '电话': 'phone',
    '地址': 'address',
    '自定义': 'custom'
}

# ========== 性能配置 ==========
ENABLE_MULTITHREADING = True
MAX_WORKERS = 4
MEMORY_LIMIT = 2 * 1024 * 1024 * 1024  # 2GB

# ========== 日志配置 ==========
LOG_LEVEL = 'INFO'
LOG_FORMAT = '{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}'

# ========== 打包配置 ==========
IS_FROZEN = hasattr(sys, '_MEIPASS') if 'sys' in dir() else False
FROZEN_DATA_DIR = os.path.join(sys._MEIPASS, 'data') if IS_FROZEN else None
