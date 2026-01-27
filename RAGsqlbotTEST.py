import sys
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)  # 隐藏 PyQt5 的无害警告

import pandas as pd
from PyQt5.QtWidgets import (
    QApplication, QWidget, QTextEdit, QPushButton, QVBoxLayout,
    QLabel, QFileDialog, QMessageBox
)
from PyQt5.QtCore import Qt
import requests
from pandasql import sqldf

# ================== 配置 ==================
QWEEN_API_KEY = "sk-000f9768c7124731a51c48bb2ef9d721"  # 必填！替换成真实 Key
QWEEN_API_URL = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"

SHEET_NAME = "Sheet1"

# 全局变量
df = None
schema_info = ""

# ================== 调用 Qwen 生成 SQL ==================
def generate_sql(question):
    if df is None:
        return "错误：尚未加载 Excel 文件"
    
    prompt = f"""
你是一个专业的 SQL 专家，只查询单张表 df（表名必须用 df）。
表结构:
{schema_info}

业务规则:
- 年月 列是数字格式（如 45658.0 或显示为 45,658），2025年数据大约在 45000-45999 范围
- 网站列有 '中国'、'意大利'、'德国' 等
- 只使用 SELECT 语句
- 使用 SUM() 汇总销售额、订单数、客票张数
- 输出纯 SQL，不要解释、markdown

Few-shot 示例:
示例1:
问题: 中国网站所有订单总数
SQL: SELECT SUM(订单数) AS 总订单数 FROM df WHERE 网站 = '中国'

示例2:
问题: 2025年销售额最高的网站
SQL: SELECT 网站, SUM(销售额) AS 总销售额 FROM df GROUP BY 网站 ORDER BY 总销售额 DESC LIMIT 1

示例3:
问题: 中国网站2025年1月汇总销售额
SQL: SELECT SUM(销售额) AS 总销售额 FROM df WHERE 网站 = '中国' AND 年月 >= 45000 AND 年月 < 46000

用户问题: {question}
只输出 SQL 语句:
    """
    
    payload = {
        "model": "qwen-max",
        "input": {"messages": [{"role": "user", "content": prompt}]},
        "parameters": {"result_format": "message", "temperature": 0.2}
    }
    
    headers = {
        "Authorization": f"Bearer {QWEEN_API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        response = requests.post(QWEEN_API_URL, headers=headers, json=payload, timeout=40)
        response.raise_for_status()
        result = response.json()
        sql = result["output"]["choices"][0]["message"]["content"].strip()
        if sql.startswith("```sql"): sql = sql[6:].strip()
        if sql.endswith("```"): sql = sql[:-3].strip()
        return sql
    except Exception as e:
        return f"API调用失败: {str(e)}"

# ================== 执行 SQL ==================
def execute_sql(sql):
    if df is None:
        return "错误：尚未加载 Excel 文件"
    try:
        result_df = sqldf(sql, globals())
        if result_df.empty:
            return "无结果"
        return result_df.to_string(index=False)
    except Exception as e:
        return f"SQL执行错误: {str(e)}\n生成的SQL: {sql}"

# ================== 加载 Excel 文件 ==================
def load_excel(file_path):
    global df, schema_info
    if not file_path.endswith('.xlsx'):
        return False, "只支持 .xlsx 格式！请用 Excel 将 .xls 文件“另存为” .xlsx 格式后再加载。"
    
    try:
        df = pd.read_excel(file_path, sheet_name=SHEET_NAME)  # 默认用 openpyxl
        
        globals()['df'] = df
        
        schema_info = f"""
表名: {SHEET_NAME}
列信息:
{df.dtypes.to_string()}
列名列表: {', '.join(df.columns.tolist())}
前5行样本:
{df.head(5).to_string(index=False)}
"""
        return True, f"加载成功！文件：{file_path}\n行数：{len(df)}，列数：{len(df.columns)}\n\n{schema_info}"
    except Exception as e:
        return False, f"加载失败：{str(e)}（请确认文件是有效的 .xlsx 格式）"

# ================== PyQt5 界面 ==================
class SQLBotUI(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("单表 SQLBot - 自然语言查询 Excel")
        self.resize(1000, 700)
        
        layout = QVBoxLayout()
        
        self.history = QTextEdit()
        self.history.setReadOnly(True)
        self.history.append("=== 欢迎使用单表 SQLBot ===\n请点击下方按钮加载 .xlsx 格式的 Excel 文件。\n（如果你的文件是 .xls，请先用 Excel “另存为” .xlsx）\n加载成功后即可提问。\n\n")
        
        self.btn_load = QPushButton("加载 Excel 文件 (.xlsx)")
        self.btn_load.clicked.connect(self.load_file)
        
        self.input = QTextEdit()
        self.input.setFixedHeight(80)
        self.input.setPlaceholderText("加载文件后在此输入问题...")
        self.input.setEnabled(False)
        
        self.btn_query = QPushButton("发送查询")
        self.btn_query.clicked.connect(self.handle_question)
        self.btn_query.setEnabled(False)
        
        layout.addWidget(QLabel("操作日志与结果："))
        layout.addWidget(self.history)
        layout.addWidget(self.btn_load)
        layout.addWidget(QLabel("输入问题："))
        layout.addWidget(self.input)
        layout.addWidget(self.btn_query)
        
        self.setLayout(layout)
        
        # 启动时自动弹出文件选择
        self.load_file(auto=True)
    
    def load_file(self, auto=False):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择 Excel 文件（必须是 .xlsx 格式）", "", "Excel Files (*.xlsx)"
        )
        if not file_path:
            if auto:
                QMessageBox.critical(self, "错误", "未选择文件，程序即将退出。")
                sys.exit(0)
            return
        
        success, msg = load_excel(file_path)
        self.history.append(msg + "\n")
        
        if success:
            self.input.setEnabled(True)
            self.btn_query.setEnabled(True)
            self.btn_load.setText(f"重新加载（当前：{file_path.split('/')[-1]}）")
        else:
            self.input.setEnabled(False)
            self.btn_query.setEnabled(False)
            QMessageBox.critical(self, "加载失败", msg)
    
    def handle_question(self):
        question = self.input.toPlainText().strip()
        if not question:
            return
        
        self.history.append(f"\n<b>问题：</b> {question}")
        self.input.clear()
        
        self.history.append("<i>正在生成 SQL...</i>")
        QApplication.processEvents()
        
        sql = generate_sql(question)
        self.history.append(f"<b>生成的 SQL：</b>\n{sql}\n")
        
        result = execute_sql(sql)
        self.history.append(f"<b>查询结果：</b>\n{result}\n<hr>")

app = QApplication(sys.argv)
window = SQLBotUI()
window.show()
sys.exit(app.exec_())