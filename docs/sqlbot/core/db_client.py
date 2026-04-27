import base64
import json
import urllib.parse
from decimal import Decimal
from datetime import datetime, date, time, timedelta
from typing import Any, Dict, List, Optional
from sqlalchemy import create_engine, text

def convert_value(value):
    if isinstance(value, timedelta):
        return str(value)
    elif isinstance(value, Decimal):
        return float(value)
    elif isinstance(value, (datetime, date, time)):
        return value.isoformat()
    return value

class DBClient:
    def __init__(self, db_type: str, config: Dict[str, Any]):
        self.db_type = db_type.lower()
        self.config = config
        self.engine = self._create_engine()

    def _create_engine(self):
        user = urllib.parse.quote(self.config.get('username', ''))
        password = urllib.parse.quote(self.config.get('password', ''))
        host = self.config.get('host', 'localhost')
        port = self.config.get('port')
        database = self.config.get('database', '')

        if self.db_type == 'mysql':
            uri = f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}"
        elif self.db_type in ['postgresql', 'pg']:
            uri = f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{database}"
        elif self.db_type == 'sqlite':
            uri = f"sqlite:///{database}"
        elif self.db_type == 'sqlserver':
            uri = f"mssql+pymssql://{user}:{password}@{host}:{port}/{database}"
        else:
            raise ValueError(f"Unsupported database type: {self.db_type}")

        return create_engine(uri)

    def execute_sql(self, sql: str) -> Dict[str, Any]:
        while sql.endswith(';'):
            sql = sql[:-1]

        with self.engine.connect() as conn:
            result = conn.execute(text(sql))
            columns = list(result.keys())
            rows = result.fetchall()

            data = []
            for row in rows:
                data.append({columns[i]: convert_value(row[i]) for i in range(len(columns))})

            return {
                "fields": columns,
                "data": data,
                "sql": base64.b64encode(sql.encode('utf-8')).decode('utf-8')
            }

    def get_schema_info(self) -> str:
        # Simplified schema retrieval
        if self.db_type == 'sqlite':
            sql = "SELECT name, sql FROM sqlite_master WHERE type='table'"
        elif self.db_type == 'mysql':
            sql = "SHOW TABLES"
        elif self.db_type in ['postgresql', 'pg']:
            sql = "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
        else:
            return "Schema info not available for this DB type."

        try:
            res = self.execute_sql(sql)
            return json.dumps(res['data'], indent=2, ensure_ascii=False)
        except Exception as e:
            return f"Error retrieving schema: {str(e)}"
