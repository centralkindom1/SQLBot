# SQLBot Pro - 生产级智能问数系统

这是一个从 SQLBot 项目中抽取的纯净智能问数核心实现，移除了 Web 端依赖，并采用 PyQt5 构建了生产级别的桌面应用程序。

## 核心特性
- **纯净核心**: 剥离了 FastAPI 等 Web 框架，逻辑高度内聚。
- **PyQt5 界面**: 响应式设计，支持 Windows 7 (64位) 及以上系统。
- **多线程架构**: LLM 调用与数据库查询在后台执行，UI 永不卡顿。
- **生产级鲁棒性**: 包含历史记录持久化、详细的执行日志、以及灵活的系统设置。
- **Text-to-SQL & Chart**: 支持自然语言转 SQL 并自动推断合适的图表展示。

## 快速开始

### 环境准备
系统要求：Python 3.8+ (已验证兼容 Win7 64位)

安装依赖：
```bash
pip install -r requirements.txt
```

### 运行程序
```bash
python main.py
```

## 配置说明
首次运行时，请点击左下角“系统设置”配置您的 LLM (如 OpenAI) 和 数据库连接。
- **支持数据库**: SQLite, MySQL, PostgreSQL。
- **模板路径**: 默认引用 `backend/templates` 中的 Prompt 模板。

## 目录结构
- `core/`: 智能问数引擎、LLM 客户端、DB 客户端。
- `ui/`: PyQt5 窗体实现与异步线程。
- `utils/`: 持久化存储与工具函数。
```
