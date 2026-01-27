# SQLBot PyQt5 图形界面

这是一个用于启动和体验SQLBot自然语言RAG智能查询功能的PyQt5图形界面。

## 功能特点

- 直观的图形用户界面
- 自然语言查询输入
- 实时显示查询结果和生成的SQL
- 聊天历史记录查看
- API密钥验证（使用硬编码的API密钥）

## 文件说明

- `sqlbot_gui.py` - PyQt5图形界面主程序
- `launch_sqlbot_system.py` - 系统启动器，自动启动API服务器和GUI
- `start_sqlbot_gui.py` - GUI启动脚本

## 快速开始

### 方法1: 使用系统启动器（推荐）

```bash
python launch_sqlbot_system.py
```

这个脚本会自动：
1. 检查并启动API服务器（如果尚未运行）
2. 启动PyQt5图形界面

### 方法2: 手动启动

1. 首先启动API服务器：
```bash
python simple_sqlbot_api.py
```

2. 然后启动GUI：
```bash
python sqlbot_gui.py
```

## 使用方法

1. 在输入框中输入自然语言查询（例如："查询2023年总销售额"）
2. 点击"发送"按钮或按回车键
3. 查看SQLBot生成的SQL语句和查询结果
4. 在左侧边栏查看聊天历史记录

## 界面说明

- **左侧边栏**：聊天历史记录
- **主区域**：对话显示区和查询输入区
- **输入框**：输入自然语言查询
- **发送按钮**：提交查询请求

## API密钥

GUI应用程序使用硬编码的API密钥进行身份验证，无需手动配置。

## 系统要求

- Python 3.7+
- PyQt5
- uvicorn
- fastapi
- requests

## 故障排除

如果GUI无法连接到API服务器，请确保：
1. API服务器正在运行（端口8000）
2. API密钥配置正确
3. 网络连接正常