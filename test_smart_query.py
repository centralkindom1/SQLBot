#!/usr/bin/env python3
"""
测试智能查数功能
"""

import requests
import json

# API配置
BASE_URL = "http://localhost:8000"
API_KEY = "sk-000f9768c7124731a51c48bb2ef9d721"

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

# 测试各种智能查询
test_queries = [
    "查询平均销售额",
    "查询总销售额", 
    "查询最高销售额",
    "查询最低销售额",
    "查询销售数据",
    "查询产品信息"
]

for question in test_queries:
    print(f"\n发送查询: {question}")
    payload = {
        "question": question
    }
    
    try:
        response = requests.post(f"{BASE_URL}/api/v1/chat", headers=headers, json=payload)
        print(f"响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"SQL生成: {result.get('sql_generated', 'N/A')}")
            print(f"查询结果: {result.get('answer', 'N/A')}")
            
            if "actual_data" in result and result["actual_data"]:
                print("实际数据:")
                for i, record in enumerate(result["actual_data"][:3]):  # 只显示前3条
                    print(f"  记录 {i+1}: {record}")
                if len(result["actual_data"]) > 3:
                    print(f"  ... 还有 {len(result['actual_data']) - 3} 条记录")
            else:
                print("  未返回实际数据")
        else:
            print(f"请求失败: {response.text}")
            
    except Exception as e:
        print(f"请求过程中发生错误: {e}")

print("\n智能查数功能测试完成！")