#!/usr/bin/env python3
"""
SQLBot SQLite 演示版本
这个脚本创建一个简化的SQLBot实例，使用SQLite数据库
"""

import os
import sqlite3
from contextlib import contextmanager
from typing import List, Dict, Any
import json
import uuid
from datetime import datetime


class SQLiteManager:
    def __init__(self, db_path: str = "sqlbot_demo.db"):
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
                embedding BLOB,
                oid INTEGER DEFAULT 1
            )
        """)
        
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


class SQLBotDemo:
    def __init__(self, db_path: str = "sqlbot_demo.db"):
        self.db_manager = SQLiteManager(db_path)
        self.db_path = db_path
    
    def add_sample_data(self):
        """添加示例数据"""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # 添加示例AI模型
            sample_models = [
                (1, "Qwen Plus API", 0, "qwen-plus", False, 
                 "sk-xxx-your-api-key", "https://dashscope.aliyuncs.com/compatible-mode/v1", 1, 
                 json.dumps([{"key": "temperature", "val": 0.7, "type": "number"}]), 1, int(datetime.now().timestamp())),
                (2, "GPT-4 Model", 0, "gpt-4", False,
                 "sk-xxx-openai-key", "https://api.openai.com/v1", 1,
                 json.dumps([{"key": "temperature", "val": 0.5, "type": "number"}]), 1, int(datetime.now().timestamp()))
            ]
            
            cursor.executemany("""
                INSERT INTO ai_model (supplier, name, model_type, base_model, default_model, 
                                      api_key, api_domain, protocol, config, status, create_time)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, sample_models)
            
            # 添加示例数据源
            sample_datasources = [
                ("销售数据", "postgresql", json.dumps({"host": "localhost", "port": 5432, "database": "sales"}), int(datetime.now().timestamp()), 1),
                ("客户数据", "mysql", json.dumps({"host": "localhost", "port": 3306, "database": "customers"}), int(datetime.now().timestamp()), 1)
            ]
            
            cursor.executemany("""
                INSERT INTO core_datasource (name, type, configuration, create_time, status)
                VALUES (?, ?, ?, ?, ?)
            """, sample_datasources)
            
            # 添加示例聊天记录
            sample_chats = [
                ("查询上个月销售额", "上个月销售额为150万元", "SELECT SUM(amount) FROM sales WHERE date >= DATE('now', '-1 month')", int(datetime.now().timestamp()), 1),
                ("最活跃的客户是谁", "最活跃的客户是张三", "SELECT customer_name FROM customers ORDER BY activity_score DESC LIMIT 1", int(datetime.now().timestamp()), 1)
            ]
            
            cursor.executemany("""
                INSERT INTO chat (question, answer, sql_generated, create_time, user_id)
                VALUES (?, ?, ?, ?, ?)
            """, sample_chats)
            
            conn.commit()
            print("示例数据已添加")
    
    def list_ai_models(self) -> List[Dict[str, Any]]:
        """列出所有AI模型"""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM ai_model")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def list_datasources(self) -> List[Dict[str, Any]]:
        """列出所有数据源"""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM core_datasource")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def list_chats(self) -> List[Dict[str, Any]]:
        """列出聊天记录"""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM chat")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def simulate_query_processing(self, question: str) -> Dict[str, Any]:
        """模拟查询处理过程"""
        print(f"\n处理查询: {question}")
        
        # 模拟AI生成SQL的过程
        simulated_sql = f"SELECT * FROM sample_table WHERE condition LIKE '%{question[:10]}%'"
        simulated_answer = f"根据您的查询 '{question}'，我们找到了相关数据。"
        
        # 保存到数据库
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO chat (question, answer, sql_generated, create_time, user_id)
                VALUES (?, ?, ?, ?, ?)
            """, (question, simulated_answer, simulated_sql, int(datetime.now().timestamp()), 1))
            conn.commit()
            
            chat_id = cursor.lastrowid
        
        result = {
            "id": chat_id,
            "question": question,
            "answer": simulated_answer,
            "sql_generated": simulated_sql,
            "timestamp": datetime.now().isoformat()
        }
        
        print(f"生成的SQL: {simulated_sql}")
        print(f"回答: {simulated_answer}")
        
        return result


def main():
    print("=" * 60)
    print("SQLBot SQLite 演示版本")
    print("=" * 60)
    
    # 创建演示实例
    bot = SQLBotDemo()
    
    # 添加示例数据
    bot.add_sample_data()
    
    print("\n当前AI模型:")
    models = bot.list_ai_models()
    for model in models:
        print(f"- {model['name']} ({model['base_model']})")
    
    print("\n当前数据源:")
    datasources = bot.list_datasources()
    for ds in datasources:
        print(f"- {ds['name']} ({ds['type']})")
    
    print("\n现有聊天记录:")
    chats = bot.list_chats()
    for chat in chats:
        print(f"- 问题: {chat['question']}")
    
    print("\n" + "=" * 60)
    print("模拟查询处理")
    print("=" * 60)
    
    # 模拟处理几个查询
    sample_questions = [
        "查询2023年总销售额",
        "找出最活跃的客户",
        "显示本月收入趋势",
        "统计各部门员工数量"
    ]
    
    for question in sample_questions:
        result = bot.simulate_query_processing(question)
        print(f"查询处理完成，ID: {result['id']}\n")
    
    print("=" * 60)
    print(f"SQLite数据库位置: {bot.db_path}")
    print("演示完成！数据库已包含示例数据和查询记录。")
    print("=" * 60)


if __name__ == "__main__":
    main()