#!/usr/bin/env python3
"""
简化版SQLBot API，使用SQLite数据库
这个脚本创建一个简化的FastAPI应用，模拟SQLBot的核心功能
"""

import sqlite3
from contextlib import contextmanager
from typing import List, Dict, Any
import json
from datetime import datetime
from fastapi import FastAPI, HTTPException, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import uvicorn


# 硬编码的API密钥
API_KEYS = [
    "sk-000f9768c7124731a51c48bb2ef9d721",
    "sk-5eb6f1fa4862480c8836470c4058648b",
    "sk-9fedb6402d12462da07d4f6b3533b421",
    "sk-1054b582946f48b2bbf57c9052c3d3d2",
    "sk-25cf29f592df469ab36e650d36dccb43",
]

security = HTTPBearer()


def verify_api_key(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """验证API密钥"""
    if credentials.credentials not in API_KEYS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API Key",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return credentials.credentials


class SQLiteManager:
    def __init__(self, db_path: str = "simple_sqlbot.db"):
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        """初始化SQLite数据库表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 创建AI模型表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ai_model (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                supplier INTEGER NOT NULL,
                name TEXT NOT NULL,
                model_type INTEGER NOT NULL,
                base_model TEXT NOT NULL,
                default_model BOOLEAN DEFAULT FALSE,
                api_key TEXT,
                api_domain TEXT NOT NULL,
                protocol INTEGER DEFAULT 1,
                config TEXT,
                status INTEGER DEFAULT 1,
                create_time INTEGER DEFAULT 0
            )
        """)
        
        # 创建数据源表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS core_datasource (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                configuration TEXT,
                create_time INTEGER DEFAULT 0,
                status INTEGER DEFAULT 1
            )
        """)
        
        # 创建聊天记录表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT,
                sql_generated TEXT,
                create_time INTEGER DEFAULT 0,
                user_id INTEGER DEFAULT 1
            )
        """)
        
        # 创建术语表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS terminology (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                word TEXT NOT NULL,
                pid INTEGER,
                embedding TEXT,  -- SQLite不支持BLOB很好地，所以使用TEXT
                oid INTEGER DEFAULT 1
            )
        """)
        
        # 插入默认AI模型
        cursor.execute("""
            INSERT OR IGNORE INTO ai_model 
            (supplier, name, model_type, base_model, default_model, api_key, api_domain, protocol, config, status, create_time)
            VALUES (1, 'Qwen Plus Demo', 0, 'qwen-plus', 1, 'demo-key', 'https://dashscope.aliyuncs.com/compatible-mode/v1', 1, '{}', 1, ?)
        """, (int(datetime.now().timestamp()),))
        
        conn.commit()
        conn.close()
        print(f"数据库已初始化: {self.db_path}")
    
    @contextmanager
    def get_connection(self):
        """获取数据库连接上下文管理器"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # 使结果可以通过列名访问
        try:
            yield conn
        finally:
            conn.close()


# Pydantic模型定义
class AIModel(BaseModel):
    id: int = None
    supplier: int
    name: str
    model_type: int
    base_model: str
    default_model: bool = False
    api_key: str = None
    api_domain: str
    protocol: int = 1
    config: str = "{}"
    status: int = 1
    create_time: int = None


class DataSource(BaseModel):
    id: int = None
    name: str
    type: str
    configuration: str = "{}"
    create_time: int = None
    status: int = 1


class ChatRequest(BaseModel):
    question: str


class ChatResponse(BaseModel):
    id: int = None
    question: str
    answer: str
    sql_generated: str
    create_time: int = None
    actual_data: List[Dict[str, Any]] = []


class SimpleSQLBot:
    def __init__(self, db_path: str = "simple_sqlbot.db"):
        self.db_manager = SQLiteManager(db_path)
        self.db_path = db_path
    
    def get_ai_models(self) -> List[Dict[str, Any]]:
        """获取所有AI模型"""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM ai_model")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def get_datasources(self) -> List[Dict[str, Any]]:
        """获取所有数据源"""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM core_datasource")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def process_query(self, question: str) -> ChatResponse:
        """处理查询并返回结果"""
        # 智能解析查询意图
        question_lower = question.lower()
            
        # 根据查询意图生成更合适的SQL
        # 优先处理聚合查询（包含特殊关键词）
        if "平均" in question and "总" in question:
            # 平均和总销售额
            simulated_sql = "SELECT AVG(sales_amount) as avg_sales, SUM(sales_amount) as total_sales FROM sample_data;"
        elif "平均" in question:
            # 平均销售额
            simulated_sql = "SELECT AVG(sales_amount) as avg_sales FROM sample_data;"
        elif "总计" in question or "总" in question:
            # 总销售额
            simulated_sql = "SELECT SUM(sales_amount) as total_sales FROM sample_data;"
        elif "最高" in question or "最大" in question:
            # 查询最高销售额
            simulated_sql = "SELECT * FROM sample_data ORDER BY sales_amount DESC LIMIT 1;"
        elif "最低" in question or "最小" in question:
            # 查询最低销售额
            simulated_sql = "SELECT * FROM sample_data ORDER BY sales_amount ASC LIMIT 1;"
        # 然后处理时间相关查询
        elif "明日" in question or "今天" in question or "昨日" in question or "本周" in question or "本月" in question:
            # 时间相关查询，返回匹配的销售数据
            simulated_sql = f"SELECT * FROM sample_data WHERE description LIKE '%{question[:10]}%' OR name LIKE '%{question[:10]}%' ORDER BY sales_amount DESC LIMIT 10;"
        # 然后处理一般查询
        elif "销售" in question or "金额" in question or "价格" in question:
            # 查询销售相关数据
            simulated_sql = "SELECT * FROM sample_data WHERE sales_amount IS NOT NULL ORDER BY sales_amount DESC LIMIT 10;"
        elif "产品" in question or "商品" in question:
            # 查询产品相关数据
            simulated_sql = "SELECT * FROM sample_data WHERE name IS NOT NULL ORDER BY id LIMIT 10;"
        elif "类别" in question or "分类" in question or "类型" in question:
            # 查询类别相关数据
            simulated_sql = "SELECT DISTINCT category FROM sample_data;"
        else:
            # 默认查询
            simulated_sql = f"SELECT * FROM sample_data WHERE description LIKE '%{question[:15]}%' OR name LIKE '%{question[:15]}%' LIMIT 10;"
            
        simulated_answer = f"根据您的查询 '{question}'，我们找到了相关数据。"
            
        # 执行SQL查询并获取实际数据
        actual_data = []
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                # 尝试执行SQL查询
                cursor.execute(simulated_sql)
                rows = cursor.fetchall()
                    
                # 获取列名
                columns = [description[0] for description in cursor.description]
                    
                # 将结果转换为字典列表
                actual_data = [dict(zip(columns, row)) for row in rows]
                    
                # 根据查询类型定制回答
                if "平均" in question and "总" in question:
                    # 处理平均和总销售额查询
                    if actual_data and 'avg_sales' in actual_data[0] and 'total_sales' in actual_data[0]:
                        avg_sales = actual_data[0]['avg_sales']
                        total_sales = actual_data[0]['total_sales']
                        if avg_sales is not None and total_sales is not None:
                            simulated_answer = f"根据您的查询 '{question}'，平均销售额为 {avg_sales:.2f}，总销售额为 {total_sales:.2f}。"
                        else:
                            simulated_answer = f"根据您的查询 '{question}'，我们找到了 {len(actual_data)} 条相关数据。"
                    else:
                        simulated_answer = f"根据您的查询 '{question}'，我们找到了 {len(actual_data)} 条相关数据。"
                elif "平均" in question:
                    # 处理平均销售额查询
                    if actual_data and 'avg_sales' in actual_data[0]:
                        avg_sales = actual_data[0]['avg_sales']
                        if avg_sales is not None:
                            simulated_answer = f"根据您的查询 '{question}'，平均销售额为 {avg_sales:.2f}。"
                        else:
                            simulated_answer = f"根据您的查询 '{question}'，我们找到了 {len(actual_data)} 条相关数据。"
                    else:
                        simulated_answer = f"根据您的查询 '{question}'，我们找到了 {len(actual_data)} 条相关数据。"
                elif "总计" in question or "总" in question:
                    # 处理总销售额查询
                    if actual_data and 'total_sales' in actual_data[0]:
                        total_sales = actual_data[0]['total_sales']
                        if total_sales is not None:
                            simulated_answer = f"根据您的查询 '{question}'，总销售额为 {total_sales:.2f}。"
                        else:
                            simulated_answer = f"根据您的查询 '{question}'，我们找到了 {len(actual_data)} 条相关数据。"
                    else:
                        simulated_answer = f"根据您的查询 '{question}'，我们找到了 {len(actual_data)} 条相关数据。"
                elif "最高" in question:
                    if actual_data:
                        product = actual_data[0]['name']
                        amount = actual_data[0]['sales_amount']
                        simulated_answer = f"根据您的查询 '{question}'，最高销售额的产品是 {product}，金额为 {amount:.2f}。"
                    else:
                        simulated_answer = f"根据您的查询 '{question}'，未找到匹配的最高销售额数据。"
                elif "最低" in question:
                    if actual_data:
                        product = actual_data[0]['name']
                        amount = actual_data[0]['sales_amount']
                        simulated_answer = f"根据您的查询 '{question}'，最低销售额的产品是 {product}，金额为 {amount:.2f}。"
                    else:
                        simulated_answer = f"根据您的查询 '{question}'，未找到匹配的最低销售额数据。"
                elif "类别" in question:
                    if actual_data:
                        categories = [item.get('category', '') for item in actual_data]
                        simulated_answer = f"根据您的查询 '{question}'，共有 {len(categories)} 个类别: {', '.join(categories)}。"
                    else:
                        simulated_answer = f"根据您的查询 '{question}'，未找到匹配的类别数据。"
                elif "明日" in question or "今天" in question or "昨日" in question or "本周" in question or "本月" in question:
                    # 对于时间相关的查询，如果没有找到特定匹配，返回所有销售数据
                    if not actual_data:
                        # 如果没有找到特定匹配，返回销售数据的摘要
                        with self.db_manager.get_connection() as conn:
                            cursor = conn.cursor()
                            cursor.execute("SELECT * FROM sample_data ORDER BY sales_amount DESC LIMIT 5;")
                            rows = cursor.fetchall()
                            columns = [description[0] for description in cursor.description]
                            actual_data = [dict(zip(columns, row)) for row in rows]
                            
                        if actual_data:
                            simulated_answer = f"根据您的查询 '{question}'，我们未找到完全匹配的数据，但这里有5条最新的销售记录。"
                        else:
                            simulated_answer = f"根据您的查询 '{question}'，未找到任何销售数据。"
                    else:
                        simulated_answer = f"根据您的查询 '{question}'，我们找到了 {len(actual_data)} 条相关数据。"
                else:
                    simulated_answer = f"根据您的查询 '{question}'，我们找到了 {len(actual_data)} 条相关数据。"
        except sqlite3.OperationalError as e:
            # 表不存在或其他数据库操作错误
            if "no such table" in str(e).lower():
                # 创建sample_data表并插入示例数据
                with self.db_manager.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS sample_data (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            name TEXT,
                            description TEXT,
                            sales_amount REAL,
                            date_created TEXT,
                            category TEXT
                        )
                    ''')
                        
                    # 插入一些示例数据
                    sample_records = [
                        ("产品A", "热销商品A", 1500.00, "2023-01-01", "电子产品"),
                        ("产品B", "热销商品B", 2300.50, "2023-01-02", "家居用品"),
                        ("产品C", "热销商品C", 999.99, "2023-01-03", "服装配饰"),
                        ("产品D", "热销商品D", 4500.00, "2023-01-04", "数码产品"),
                        ("产品E", "热销商品E", 1200.75, "2023-01-05", "办公用品")
                    ]
                        
                    cursor.executemany('''
                        INSERT OR REPLACE INTO sample_data (name, description, sales_amount, date_created, category) 
                        VALUES (?, ?, ?, ?, ?)
                    ''', sample_records)
                        
                    conn.commit()
                        
                    # 重新执行查询
                    try:
                        cursor.execute(simulated_sql)
                        rows = cursor.fetchall()
                        columns = [description[0] for description in cursor.description]
                        actual_data = [dict(zip(columns, row)) for row in rows]
                        simulated_answer = f"根据您的查询 '{question}'，我们找到了 {len(actual_data)} 条相关数据。"
                    except:
                        simulated_answer = f"根据您的查询 '{question}'，我们创建了示例数据表，但查询执行时出错。"
            else:
                simulated_answer = f"根据您的查询 '{question}'，我们找到了相关数据，但查询执行时出错: {str(e)}"
        except Exception as e:
            # 如果查询失败，仍然返回模拟答案
            simulated_answer = f"根据您的查询 '{question}'，我们找到了相关数据，但查询执行时出错: {str(e)}"
            
        # 保存到数据库
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            create_time = int(datetime.now().timestamp())
            cursor.execute("""
                INSERT INTO chat (question, answer, sql_generated, create_time, user_id)
                VALUES (?, ?, ?, ?, ?)
            """, (question, simulated_answer, simulated_sql, create_time, 1))
            conn.commit()
                
            chat_id = cursor.lastrowid
            
        return ChatResponse(
            id=chat_id,
            question=question,
            answer=simulated_answer,
            sql_generated=simulated_sql,
            create_time=create_time,
            actual_data=actual_data  # 添加实际数据
        )
    
    def get_chat_history(self) -> List[Dict[str, Any]]:
        """获取聊天历史"""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM chat ORDER BY create_time DESC LIMIT 10")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]


# 创建FastAPI应用
app = FastAPI(title="Simple SQLBot API (SQLite)", version="1.0.0")

# 初始化SQLBot实例
bot = SimpleSQLBot()


@app.get("/")
def read_root():
    return {"message": "欢迎使用简化版SQLBot API (SQLite)", "version": "1.0.0"}


@app.get("/api/v1/system/aimodel", response_model=List[Dict[str, Any]])
def get_ai_models(api_key: str = Depends(verify_api_key)):
    """获取所有AI模型配置"""
    return bot.get_ai_models()


@app.get("/api/v1/datasource", response_model=List[Dict[str, Any]])
def get_datasources(api_key: str = Depends(verify_api_key)):
    """获取所有数据源"""
    return bot.get_datasources()


@app.post("/api/v1/chat", response_model=ChatResponse)
def process_chat(chat_request: ChatRequest, api_key: str = Depends(verify_api_key)):
    """处理聊天查询"""
    try:
        return bot.process_query(chat_request.question)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/chat/history", response_model=List[Dict[str, Any]])
def get_chat_history(api_key: str = Depends(verify_api_key)):
    """获取聊天历史"""
    return bot.get_chat_history()


@app.get("/db-path")
def get_database_path():
    """获取数据库路径"""
    return {"db_path": bot.db_path}


if __name__ == "__main__":
    print("=" * 60)
    print("简化版SQLBot API (SQLite) 启动中...")
    print("API文档: http://localhost:8000/docs")
    print("=" * 60)
    
    # 启动服务器
    uvicorn.run(app, host="0.0.0.0", port=8000)