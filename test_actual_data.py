#!/usr/bin/env python3
"""
测试实际数据查询功能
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

# 测试查询
question = "查询所有数据"

payload = {
    "question": question
}

try:
    print(f"发送查询: {question}")
    response = requests.post(f"{BASE_URL}/api/v1/chat", headers=headers, json=payload)
    print(f"响应状态码: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"响应数据: {json.dumps(result, indent=2, ensure_ascii=False)}")
        
        if "actual_data" in result and result["actual_data"]:
            print("\n实际查询数据:")
            for i, record in enumerate(result["actual_data"]):
                print(f"  记录 {i+1}: {record}")
        else:
            print("\n未返回实际数据，可能是表中没有匹配的记录")
    else:
        print(f"请求失败: {response.text}")
        
except Exception as e:
    print(f"请求过程中发生错误: {e}")