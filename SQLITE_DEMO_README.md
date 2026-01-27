# SQLBot SQLite 演示版本

这是一个简化版的SQLBot，使用SQLite数据库替代了原始的PostgreSQL数据库，便于快速启动和测试。API密钥已硬编码到Python文件中。

## 特性

- 使用SQLite作为数据库，无需额外数据库服务
- 模拟SQLBot的核心功能
- 包含AI模型管理、数据源管理和聊天查询功能
- 提供REST API接口
- API密钥硬编码在Python文件中，无需环境变量
- 包含数据可视化界面

## 文件说明

- `simple_sqlite_demo.py` - 简单的SQLite数据库演示
- `simple_sqlbot_api.py` - 基于FastAPI的简化版SQLBot API服务，包含硬编码的API密钥
- `test_sqlite_api.py` - 测试API功能的脚本
- `sqlite_demo_start.py` - 带Web界面的演示启动器

## 快速开始

### 1. 启动API服务

```bash
python simple_sqlbot_api.py
```

服务将在 `http://localhost:8000` 上运行。

### 2. 访问API文档

访问 `http://localhost:8000/docs` 查看交互式API文档。

### 3. 测试API

运行测试脚本：

```bash
python test_sqlite_api.py
```

### 4. API端点

- `GET /` - 根路径
- `GET /api/v1/system/aimodel` - 获取AI模型列表
- `GET /api/v1/datasource` - 获取数据源列表
- `POST /api/v1/chat` - 处理聊天查询
- `GET /api/v1/chat/history` - 获取聊天历史
- `GET /db-path` - 获取数据库路径

## 数据库结构

SQLite数据库包含以下表：

- `ai_model` - AI模型配置
- `core_datasource` - 数据源配置
- `chat` - 聊天记录
- `terminology` - 术语表

## 示例数据

系统预配置了一个名为"Qwen Plus Demo"的AI模型。

## 停止服务

按 `Ctrl+C` 停止API服务。

## API密钥使用

API请求需要在请求头中包含有效的API密钥：

```
Authorization: Bearer YOUR_API_KEY
```

可用的API密钥已在 `simple_sqlbot_api.py` 文件中硬编码：
- sk-000f9768c7124731a51c48bb2ef9d721
- sk-5eb6f1fa4862480c8836470c4058648b
- sk-9fedb6402d12462da07d4f6b3533b421
- sk-1054b582946f48b2bbf57c9052c3d3d2
- sk-25cf29f592df469ab36e650d36dccb43

## 数据持久化

数据库文件 `simple_sqlbot.db` 存储在当前目录中，包含所有数据。