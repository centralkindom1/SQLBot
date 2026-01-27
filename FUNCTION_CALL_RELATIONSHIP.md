# SQLBot 智能查询系统 - 函数调用关系文档

## 1. 后端API层调用关系

### 1.1 主要API端点调用链

```
FastAPI路由: POST /api/v1/chat
    ↓
chat_router() in main.py
    ↓
bot.process_query(question) in SimpleSQLBot类
    ↓
process_query() in simple_sqlbot_api.py
    ↓
内部处理分支:
├── analyze_query_intent() (隐式在process_query内)
│   ├── 识别"平均"关键词 → 执行AVG聚合查询
│   ├── 识别"总/总计"关键词 → 执行SUM聚合查询
│   ├── 识别"最高/最大"关键词 → 执行MAX查询
│   ├── 识别"最低/最小"关键词 → 执行MIN查询
│   ├── 识别时间关键词 → 执行时间相关查询
│   └── 默认查询 → 执行LIKE匹配查询
    ↓
execute_sql_query() (在process_query内)
    ↓
db_manager.get_connection() in DBManager类
    ↓
sqlite3.connect() (Python标准库)
    ↓
cursor.execute(sql)
    ↓
cursor.fetchall()
    ↓
format_results() (在process_query内)
    ↓
ChatResponse对象创建
    ↓
返回JSON响应
```

### 1.2 聊天历史API调用链

```
FastAPI路由: GET /api/v1/chat/history
    ↓
get_chat_history() in main.py
    ↓
bot.get_chat_history() in SimpleSQLBot类
    ↓
db_manager.get_connection() in DBManager类
    ↓
cursor.execute("SELECT * FROM chat...")
    ↓
cursor.fetchall()
    ↓
返回历史记录列表
```

## 2. 核心业务逻辑层调用关系

### 2.1 SimpleSQLBot类内部调用关系

```
SimpleSQLBot.process_query(question)
    ↓
├── [SQL生成逻辑]
│   ├── if "平均" in question
│   │   └── simulated_sql = "SELECT AVG(...) FROM sample_data"
│   ├── elif "总" in question
│   │   └── simulated_sql = "SELECT SUM(...) FROM sample_data"
│   ├── elif "最高" in question
│   │   └── simulated_sql = "SELECT * FROM sample_data ORDER BY ... DESC LIMIT 1"
│   ├── elif 时间相关关键词
│   │   └── simulated_sql = f"SELECT * FROM sample_data WHERE ... LIKE '%{question[:10]}%' ..."
│   └── else
│       └── simulated_sql = f"SELECT * FROM sample_data WHERE ... LIKE '%{question[:15]}%' ..."
    ↓
├── [数据库查询执行]
│   └── with self.db_manager.get_connection() as conn
│       ├── cursor.execute(simulated_sql)
│       ├── rows = cursor.fetchall()
│       ├── columns = [description[0] for description in cursor.description]
│       └── actual_data = [dict(zip(columns, row)) for row in rows]
    ↓
├── [结果格式化]
│   ├── if "平均" in question
│   │   └── simulated_answer = f"平均销售额为 {avg_sales:.2f}"
│   ├── elif "总" in question
│   │   └── simulated_answer = f"总销售额为 {total_sales:.2f}"
│   ├── elif "最高" in question
│   │   └── simulated_answer = f"最高销售额的产品是 {product}，金额为 {amount:.2f}"
│   └── else
│       └── simulated_answer = f"找到 {len(actual_data)} 条相关数据"
    ↓
└── [保存聊天记录]
    └── cursor.execute("INSERT INTO chat ...")
        └── 返回ChatResponse对象
```

### 2.2 DBManager类调用关系

```
DBManager.get_connection()
    ↓
sqlite3.connect(self.db_path)
    ↓
返回连接对象（使用context manager）

DBManager.__init__()
    ↓
os.path.exists(db_path) 检查数据库文件是否存在
    ↓
如果不存在则创建基础表结构
```

## 3. 前端GUI层调用关系

### 3.1 主聊天界面调用关系

```
MainChatWidget.send_query()
    ↓
question = self.input_field.text()
    ↓
self.append_message("您", question, "user")
    ↓
self.worker = QueryWorker(self.api_client, question, self)
    ↓
self.worker.result_ready.connect(self.on_query_result)
    ↓
self.worker.start()
    ↓
(在工作线程中)
    ↓
QueryWorker.run()
        ↓
result = self.api_client.query_data(self.question)
            ↓
APIClient.query_data(question)
                ↓
requests.post(f"{self.base_url}/api/v1/chat", ...)
                ↓
返回API响应结果
        ↓
self.result_ready.emit(result)
    ↓
(回到主线程，通过信号槽机制)
    ↓
MainChatWidget.on_query_result(result)
    ↓
self.input_field.setEnabled(True)
    ↓
self.send_button.setEnabled(True)
    ↓
if "error" in result:
    ↓
    self.append_message("错误", result["error"], "error")
    ↓
else:
    ↓
    self.append_message("SQLBot", result.get("answer", "未获得回答"), "bot")
    ↓
    if "sql_generated" in result and result["sql_generated"]:
        ↓
        self.append_message("生成的SQL", result["sql_generated"], "sql")
    ↓
    if "actual_data" in result and result["actual_data"]:
        ↓
        self.append_message("数据结果", formatted_data, "data")
    ↓
    刷新历史记录
```

### 3.2 API客户端调用关系

```
APIClient类方法调用关系:
├── APIClient.__init__()
│   ├── 设置API基础URL
│   ├── 设置认证头部
│   └── 初始化请求头部
    ↓
├── APIClient.query_data(question)
│   ├── 构建请求载荷
│   ├── 发送POST请求到 /api/v1/chat
│   ├── 处理响应
│   └── 返回JSON结果
    ↓
├── APIClient.get_ai_models()
│   ├── 发送GET请求到 /api/v1/system/aimodel
│   ├── 处理响应
│   └── 返回AI模型列表
    ↓
└── APIClient.get_chat_history()
    ├── 发送GET请求到 /api/v1/chat/history
    ├── 处理响应
    └── 返回聊天历史列表
```

## 4. 跨层调用关系

### 4.1 GUI到API服务调用链

```
用户在GUI输入查询
    ↓
PyQt5信号: QLineEdit.returnPressed 或 QPushButton.clicked
    ↓
MainChatWidget.send_query()
    ↓
创建QueryWorker线程
    ↓
QueryWorker.run()
    ↓
APIClient.query_data()
    ↓
requests.post() → HTTP请求
    ↓
FastAPI路由: POST /api/v1/chat
    ↓
chat_router() → API业务逻辑
    ↓
SimpleSQLBot.process_query() → 核心处理
    ↓
DBManager.get_connection() → 数据库操作
    ↓
返回结果到APIClient
    ↓
通过PyQt信号返回到GUI主线程
    ↓
MainChatWidget.on_query_result() → 更新界面
    ↓
用户看到结果
```

### 4.2 数据流向图

```
用户查询 → GUI界面 → API客户端 → HTTP请求 → FastAPI路由 → 业务逻辑 → 数据库查询 → 格式化结果 → HTTP响应 → API客户端 → GUI更新 → 用户界面显示
```

## 5. 异常处理调用关系

```
try:
    ↓
    process_query() in SimpleSQLBot
    ↓
except sqlite3.OperationalError as e:
    ↓
    检查是否为"table does not exist"错误
    ↓
    是 → 创建sample_data表并插入示例数据
    ↓
    重新执行查询
    ↓
except Exception as e:
    ↓
    返回错误信息给用户

GUI层异常处理:
try:
    ↓
    QueryWorker.run()
    ↓
except Exception as e:
    ↓
    self.error_occurred.emit(str(e))
    ↓
    MainChatWidget.on_query_error() → 显示错误信息
```

## 6. 关键函数依赖图

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   GUI层         │    │   API客户端层     │    │   业务逻辑层     │
│                 │    │                  │    │                 │
│ send_query()    │───▶│ query_data()     │───▶│ process_query() │
│                 │    │                  │    │                 │
│ on_query_result │◀───│                  │◀───│                 │
│                 │    │ get_chat_history │───▶│ get_chat_hist   │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │                       │
                              ▼                       ▼
                    ┌──────────────────┐    ┌─────────────────┐
                    │   HTTP层         │    │   数据库层       │
                    │                  │    │                 │
                    │ requests.post()  │───▶│ get_connection  │
                    │ requests.get()   │    │ execute_sql()   │
                    │                  │    │ fetchall()      │
                    └──────────────────┘    └─────────────────┘
```