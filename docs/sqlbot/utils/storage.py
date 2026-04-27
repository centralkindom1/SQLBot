import json
import os
from datetime import datetime

class Storage:
    def __init__(self, base_path):
        self.config_path = os.path.join(base_path, 'config.json')
        self.history_path = os.path.join(base_path, 'history.json')

    def load_config(self):
        if os.path.exists(self.config_path):
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            "llm": {
                "model_type": "openai",
                "model_name": "gpt-4o",
                "api_key": "",
                "api_base_url": "https://api.openai.com/v1"
            },
            "db": {
                "db_type": "sqlite",
                "username": "",
                "password": "",
                "host": "localhost",
                "port": 3306,
                "database": "simple_sqlbot.db"
            }
        }

    def save_config(self, config):
        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=4, ensure_ascii=False)

    def load_history(self):
        if os.path.exists(self.history_path):
            with open(self.history_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []

    def save_history(self, history):
        with open(self.history_path, 'w', encoding='utf-8') as f:
            json.dump(history, f, indent=4, ensure_ascii=False)

    def add_history_item(self, question, answer, sql=None, data=None, chart=None):
        history = self.load_history()
        item = {
            "id": datetime.now().strftime("%Y%m%d%H%M%S"),
            "time": datetime.now().isoformat(),
            "question": question,
            "answer": answer,
            "sql": sql,
            "data": data,
            "chart": chart
        }
        history.insert(0, item)
        self.save_history(history[:50]) # Keep last 50
        return item
