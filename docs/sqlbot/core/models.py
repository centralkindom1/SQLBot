from enum import Enum
from typing import List, Optional, Union, Dict, Any

class OperationEnum(Enum):
    GENERATE_SQL = '0'
    GENERATE_CHART = '1'
    ANALYSIS = '2'
    PREDICT_DATA = '3'
    GENERATE_RECOMMENDED_QUESTIONS = '4'
    GENERATE_SQL_WITH_PERMISSIONS = '5'
    CHOOSE_DATASOURCE = '6'
    GENERATE_DYNAMIC_SQL = '7'

class ChatFinishStep(Enum):
    GENERATE_SQL = 1
    QUERY_DATA = 2
    GENERATE_CHART = 3

class QuickCommand(Enum):
    REGENERATE = '/regenerate'
    ANALYSIS = '/analysis'
    PREDICT_DATA = '/predict'

class AiModelQuestion:
    def __init__(self,
                 question: str = None,
                 ai_modal_id: int = None,
                 ai_modal_name: str = None,
                 engine: str = "",
                 db_schema: str = "",
                 sql: str = "",
                 rule: str = "",
                 fields: str = "",
                 data: str = "",
                 lang: str = "简体中文",
                 filter_list: List[Dict[str, Any]] = None,
                 sub_query: List[Dict[str, Any]] = None,
                 terminologies: str = "",
                 data_training: str = "",
                 custom_prompt: str = "",
                 error_msg: str = "",
                 regenerate_record_id: int = None):
        self.question = question
        self.ai_modal_id = ai_modal_id
        self.ai_modal_name = ai_modal_name
        self.engine = engine
        self.db_schema = db_schema
        self.sql = sql
        self.rule = rule
        self.fields = fields
        self.data = data
        self.lang = lang
        self.filter = filter_list or []
        self.sub_query = sub_query
        self.terminologies = terminologies
        self.data_training = data_training
        self.custom_prompt = custom_prompt
        self.error_msg = error_msg
        self.regenerate_record_id = regenerate_record_id

    def sql_sys_question(self, db_type: str, enable_query_limit: bool = True, templates: Dict[str, Any] = None):
        if not templates:
            return ""

        base_template = templates.get('base', {})
        sql_base = base_template.get('template', {}).get('sql', {})

        sql_example_template = templates.get('sql_examples', {}).get(db_type, {})
        if not sql_example_template:
            # Fallback to general or first available
            sql_example_template = next(iter(templates.get('sql_examples', {}).values()), {})

        _process_check = sql_example_template.get('process_check') or sql_base.get('process_check', '')
        _query_limit = sql_base.get('query_limit', '') if enable_query_limit else sql_base.get('no_query_limit', '')

        multi_table_condition = sql_base.get('multi_table_condition', '')
        _other_rule = sql_example_template.get('other_rule', '').format(multi_table_condition=multi_table_condition)

        _base_sql_rules = (sql_example_template.get('quot_rule', '') +
                          _query_limit +
                          sql_example_template.get('limit_rule', '') +
                          _other_rule)

        _sql_examples = sql_example_template.get('basic_example', '')
        _example_engine = sql_example_template.get('example_engine', '')

        suffix = '_with_limit' if enable_query_limit else ''
        _example_answer_1 = sql_example_template.get(f'example_answer_1{suffix}', sql_example_template.get('example_answer_1', ''))
        _example_answer_2 = sql_example_template.get(f'example_answer_2{suffix}', sql_example_template.get('example_answer_2', ''))
        _example_answer_3 = sql_example_template.get(f'example_answer_3{suffix}', sql_example_template.get('example_answer_3', ''))

        return sql_base.get('system', '').format(
            engine=self.engine, schema=self.db_schema, question=self.question,
            lang=self.lang, terminologies=self.terminologies,
            data_training=self.data_training, custom_prompt=self.custom_prompt,
            process_check=_process_check,
            base_sql_rules=_base_sql_rules,
            basic_sql_examples=_sql_examples,
            example_engine=_example_engine,
            example_answer_1=_example_answer_1,
            example_answer_2=_example_answer_2,
            example_answer_3=_example_answer_3
        )

    def sql_user_question(self, current_time: str, change_title: bool, templates: Dict[str, Any] = None):
        if not templates: return ""
        sql_base = templates.get('base', {}).get('template', {}).get('sql', {})
        _question = self.question
        if self.regenerate_record_id:
            _question = sql_base.get('regenerate_hint', '') + self.question
        return sql_base.get('user', '').format(
            engine=self.engine, schema=self.db_schema, question=_question,
            rule=self.rule, current_time=current_time, error_msg=self.error_msg,
            change_title=change_title
        )

    def chart_sys_question(self, templates: Dict[str, Any] = None):
        if not templates: return ""
        chart_template = templates.get('base', {}).get('template', {}).get('chart', {})
        return chart_template.get('system', '').format(sql=self.sql, question=self.question, lang=self.lang)

    def chart_user_question(self, chart_type: str = '', schema: str = '', templates: Dict[str, Any] = None):
        if not templates: return ""
        chart_template = templates.get('base', {}).get('template', {}).get('chart', {})
        return chart_template.get('user', '').format(sql=self.sql, question=self.question, rule=self.rule,
                                                   chart_type=chart_type, schema=schema)

    def analysis_sys_question(self, templates: Dict[str, Any] = None):
        if not templates: return ""
        analysis_template = templates.get('base', {}).get('template', {}).get('analysis', {})
        return analysis_template.get('system', '').format(lang=self.lang, terminologies=self.terminologies,
                                                        custom_prompt=self.custom_prompt)

    def analysis_user_question(self, templates: Dict[str, Any] = None):
        if not templates: return ""
        analysis_template = templates.get('base', {}).get('template', {}).get('analysis', {})
        return analysis_template.get('user', '').format(fields=self.fields, data=self.data)

class AxisObj:
    def __init__(self, name: str = '', value: str = '', axis_type: Optional[str] = None):
        self.name = name
        self.value = value
        self.type = axis_type

class LLMConfig:
    def __init__(self,
                 model_id: Optional[int] = None,
                 model_type: str = "openai",
                 model_name: str = "",
                 api_key: Optional[str] = None,
                 api_base_url: Optional[str] = None,
                 additional_params: Dict[str, Any] = None):
        self.model_id = model_id
        self.model_type = model_type
        self.model_name = model_name
        self.api_key = api_key
        self.api_base_url = api_base_url
        self.additional_params = additional_params or {}
