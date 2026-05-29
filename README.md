# Excel 数据分析工具

一个强大的 Excel 数据分析桌面应用程序，支持大规模数据导入、重复数据统计和结果导出。

## 功能特点

✅ **Excel 导入**：支持读取 Excel 表格（.xlsx, .xls）
✅ **重复统计**：自动统计相同地点、电话号码等信息出现的次数
✅ **智能排序**：按重复次数降序排列，方便查看高重复数据
✅ **详情查看**：点击查看重复项的详细信息
✅ **结果导出**：支持导出为 Excel、CSV、JSON 格式
✅ **大数据支持**：优化支持 300 万行级别的数据处理
✅ **无效数据处理**：自动标记无效数据，不参与统计但保留

## 系统要求

- Windows 7/8/10/11
- Python 3.8 或更高版本
- 4GB 以上内存（建议 8GB）
- 2GB 以上可用磁盘空间

## 安装步骤

### 1. 安装 Python

如果没有安装 Python，请从 [Python 官网](https://www.python.org/) 下载并安装 Python 3.8 或更高版本。

### 2. 安装依赖

打开命令提示符（CMD）或 PowerShell，进入项目目录：

```bash
cd excel-analyzer
pip install -r requirements.txt
```

### 3. 运行程序

```bash
python main.py
```

或者直接运行：

```bash
cd excel-analyzer
python main.py
```

## 使用说明

### 导入数据

1. 点击"浏览"按钮选择 Excel 文件
2. 点击"开始导入"按钮
3. 等待导入完成

### 分析重复数据

1. 切换到"统计分析"标签
2. 选择要分析的列（如：地点、电话号码等）
3. 点击"分析重复"按钮
4. 查看按重复次数排序的结果

### 查看详情

1. 在统计结果中双击某一行
2. 或选中行后点击"查看详情"按钮
3. 查看该值的详细信息

### 导出结果

1. 在统计分析面板，点击导出按钮
2. 选择导出格式（Excel/CSV/JSON）
3. 选择保存位置

## 项目结构

```
excel-analyzer/
├── main.py              # 程序入口
├── config.py            # 配置文件
├── requirements.txt     # 依赖列表
├── core/                # 核心模块
│   ├── importer.py      # Excel 导入模块
│   ├── db_manager.py    # 数据库管理模块
│   ├── analyzer.py      # 数据分析模块
│   ├── exporter.py      # 结果导出模块
│   └── cache_manager.py # 缓存管理模块
└── ui/                  # UI 模块
    ├── main_window.py   # 主窗口
    ├── data_table.py    # 虚拟表格组件
    ├── analysis_panel.py # 分析面板
    ├── detail_dialog.py # 详情弹窗
    └── widgets.py       # 复用控件
```

## 打包为 EXE

### 使用 PyInstaller 打包

1. 安装 PyInstaller：

```bash
pip install pyinstaller
```

2. 创建打包配置文件 `spec` 文件：

```python
# excel_analyzer.spec
# （项目根目录中的 pyinstaller.spec 文件）
```

3. 执行打包：

```bash
pyinstaller excel_analyzer.spec
```

4. 打包完成后，EXE 文件位于 `dist/excel-analyzer/` 目录

### 详细打包步骤

1. 进入项目根目录

2. 编辑 `pyinstaller.spec` 文件（根据需要修改）

3. 执行打包命令：

```bash
pyinstaller pyinstaller.spec --clean
```

4. 等待打包完成

5. 打包结果在 `dist/excel-analyzer/` 目录

## 配置说明

编辑 `config.py` 文件可以自定义配置：

```python
# 数据库配置
DATABASE_PATH = 'data/excel_analyzer.db'

# 缓存配置
CACHE_MAX_SIZE = 1024 * 1024 * 1024  # 1GB

# Excel 配置
BATCH_SIZE = 10000  # 批量导入大小
CHUNK_SIZE = 50000  # 分块读取大小

# UI 配置
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800
```

## 常见问题

### Q: 导入大文件很慢怎么办？

A: 程序使用分块导入技术，可以处理大文件。可以调整 `config.py` 中的 `CHUNK_SIZE` 参数来优化性能。

### Q: 导出文件打不开？

A: 确保安装了对应格式的查看器：
- Excel 文件需要 Microsoft Excel 或 WPS
- CSV 文件可以用任何文本编辑器打开
- JSON 文件需要 JSON 查看器

### Q: 统计结果不准确？

A: 检查数据中是否有无效标记（如"无效"、"作废"等），这些数据会被自动排除在统计之外。

## 技术支持

如遇到问题，请检查：
1. Python 版本是否符合要求（3.8+）
2. 依赖是否完整安装
3. 内存和磁盘空间是否充足
4. Excel 文件是否损坏

## 更新日志

### v1.0.0 (2024.01)
- 初始版本发布
- 支持 Excel 导入和重复数据统计
- 支持数据导出为多种格式

## 许可证

MIT License

## 作者

Excel Analyzer Team
