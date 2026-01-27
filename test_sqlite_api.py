#!/usr/bin/env python3
"""
测试简化版SQLBot API (SQLite)
"""

import requests
import json
import time

def test_api():
    base_url = "http://localhost:8000"
    # 使用其中一个硬编码的API密钥
    headers = {"Authorization": "Bearer sk-000f9768c7124731a51c48bb2ef9d721"}
    
    print("=" * 60)
    print("测试简化版SQLBot API (SQLite)")
    print("=" * 60)
    
    # 测试根路径
    try:
        response = requests.get(f"{base_url}/")
        print(f"根路径响应: {response.json()}")
    except Exception as e:
        print(f"根路径请求失败: {e}")
        return
    
    # 测试AI模型API
    try:
        response = requests.get(f"{base_url}/api/v1/system/aimodel", headers=headers)
        models = response.json()
        print(f"\nAI模型数量: {len(models)}")
        for model in models:
            print(f"- {model['name']} ({model['base_model']})")
    except Exception as e:
        print(f"AI模型API请求失败: {e}")
    
    # 测试数据源API
    try:
        response = requests.get(f"{base_url}/api/v1/datasource", headers=headers)
        datasources = response.json()
        print(f"\n数据源数量: {len(datasources)}")
        for ds in datasources:
            print(f"- {ds['name']} ({ds['type']})")
    except Exception as e:
        print(f"数据源API请求失败: {e}")
    
    # 测试聊天API
    test_questions = [
        "查询2023年总销售额",
        "最活跃的客户是谁",
        "显示本月收入趋势"
    ]
    
    for question in test_questions:
        try:
            req_headers = {"Content-Type": "application/json", **headers}
            response = requests.post(f"{base_url}/api/v1/chat", 
                                   json={"question": question},
                                   headers=req_headers)
            result = response.json()
            print(f"\n问题: {question}")
            print(f"SQL: {result['sql_generated']}")
            print(f"回答: {result['answer']}")
        except Exception as e:
            print(f"聊天API请求失败: {e}")
    
    # 测试聊天历史API
    try:
        response = requests.get(f"{base_url}/api/v1/chat/history", headers=headers)
        history = response.json()
        print(f"\n聊天历史数量: {len(history)}")
        for chat in history[-3:]:  # 显示最近3条
            print(f"- {chat['question'][:30]}...")
    except Exception as e:
        print(f"聊天历史API请求失败: {e}")
    
    # 获取数据库路径
    try:
        response = requests.get(f"{base_url}/db-path")
        db_info = response.json()
        print(f"\n数据库路径: {db_info['db_path']}")
    except Exception as e:
        print(f"数据库路径API请求失败: {e}")
    
    print("\n" + "=" * 60)
    print("API测试完成!")
    print("访问 http://localhost:8000/docs 查看API文档")
    print("=" * 60)


if __name__ == "__main__":
    # 等待服务器启动
    time.sleep(2)
    test_api()