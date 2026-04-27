import json
import traceback
from datetime import datetime
from typing import Any, Dict, List, Optional, Iterator

import orjson
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, BaseMessage

from .models import AiModelQuestion, ChatFinishStep
from .llm_client import LLMFactory
from .prompts import load_templates

class QueryEngine:
    def __init__(self, llm_config, db_client, templates_dir):
        self.llm_config = llm_config
        self.db_client = db_client
        self.templates = load_templates(templates_dir)
        self.llm = LLMFactory.create_llm(llm_config)
        self.history: List[BaseMessage] = []

    def _get_token_usage(self, llm_instance):
        return getattr(llm_instance, 'usage_metadata', {})

    def generate_sql_stream(self, question: str, db_schema: str, db_type: str) -> Iterator[Dict[str, Any]]:
        q_obj = AiModelQuestion(
            question=question,
            engine=db_type,
            db_schema=db_schema,
            lang="简体中文"
        )

        sys_prompt = q_obj.sql_sys_question(db_type, templates=self.templates)
        user_prompt = q_obj.sql_user_question(
            current_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            change_title=True,
            templates=self.templates
        )

        messages = [
            SystemMessage(content=sys_prompt),
            HumanMessage(content=user_prompt)
        ]

        full_content = ""
        reasoning_content = ""

        for chunk in self.llm.stream(messages):
            content = chunk.content
            delta_reasoning = ""
            if hasattr(chunk, 'additional_kwargs'):
                delta_reasoning = chunk.additional_kwargs.get('reasoning_content', '')

            full_content += content
            reasoning_content += delta_reasoning

            yield {
                "type": "sql_delta",
                "content": content,
                "reasoning_content": delta_reasoning
            }

        yield {
            "type": "sql_finish",
            "full_content": full_content,
            "reasoning_content": reasoning_content,
            "usage": self._get_token_usage(self.llm)
        }

    def execute_sql(self, sql: str) -> Dict[str, Any]:
        try:
            return self.db_client.execute_sql(sql)
        except Exception as e:
            return {"error": str(e), "traceback": traceback.format_exc()}

    def generate_chart_stream(self, question: str, sql: str, schema: str) -> Iterator[Dict[str, Any]]:
        q_obj = AiModelQuestion(
            question=question,
            sql=sql,
            db_schema=schema,
            lang="简体中文"
        )

        sys_prompt = q_obj.chart_sys_question(templates=self.templates)
        user_prompt = q_obj.chart_user_question(templates=self.templates)

        messages = [
            SystemMessage(content=sys_prompt),
            HumanMessage(content=user_prompt)
        ]

        full_content = ""
        for chunk in self.llm.stream(messages):
            full_content += chunk.content
            yield {
                "type": "chart_delta",
                "content": chunk.content
            }

        yield {
            "type": "chart_finish",
            "full_content": full_content,
            "usage": self._get_token_usage(self.llm)
        }

    def smart_query(self, question: str, db_schema: str, db_type: str) -> Iterator[Dict[str, Any]]:
        # 1. Generate SQL
        sql_content = ""
        for chunk in self.generate_sql_stream(question, db_schema, db_type):
            if chunk["type"] == "sql_finish":
                sql_content = chunk["full_content"]
            yield chunk

        if not sql_content:
            return

        # Parse SQL from content (LLM might wrap it in JSON as per prompts)
        try:
            # Extract JSON from content
            json_start = sql_content.find('{')
            json_end = sql_content.rfind('}') + 1
            if json_start != -1 and json_end != -1:
                sql_json = json.loads(sql_content[json_start:json_end])
                if not sql_json.get('success'):
                    yield {"type": "error", "content": sql_json.get('message', 'Failed to generate SQL')}
                    return
                sql = sql_json.get('sql')
            else:
                yield {"type": "error", "content": "Could not parse SQL JSON from LLM response"}
                return
        except Exception as e:
            yield {"type": "error", "content": f"JSON parse error: {str(e)}"}
            return

        yield {"type": "sql_extracted", "sql": sql}

        # 2. Execute SQL
        yield {"type": "executing_sql"}
        result = self.execute_sql(sql)
        if "error" in result:
            yield {"type": "error", "content": f"SQL Execution Error: {result['error']}"}
            return

        yield {"type": "data_result", "data": result}

        # 3. Generate Chart
        chart_content = ""
        for chunk in self.generate_chart_stream(question, sql, db_schema):
            if chunk["type"] == "chart_finish":
                chart_content = chunk["full_content"]
            yield chunk

        try:
            json_start = chart_content.find('{')
            json_end = chart_content.rfind('}') + 1
            if json_start != -1 and json_end != -1:
                chart_json = json.loads(chart_content[json_start:json_end])
                yield {"type": "chart_extracted", "chart": chart_json}
            else:
                yield {"type": "error", "content": "Could not parse Chart JSON"}
        except Exception as e:
            yield {"type": "error", "content": f"Chart JSON parse error: {str(e)}"}

        yield {"type": "all_finish"}
