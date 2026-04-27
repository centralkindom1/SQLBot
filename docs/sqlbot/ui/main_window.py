import sys
import os
from datetime import datetime
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QTextEdit, QLineEdit, QPushButton, QListWidget, QListWidgetItem,
    QLabel, QTabWidget, QTableWidget, QTableWidgetItem, QStatusBar,
    QFileDialog, QMessageBox, QDialog, QFormLayout, QComboBox, QSpinBox
)
from PyQt5.QtCore import Qt, pyqtSlot
from PyQt5.QtGui import QFont, QColor

from core.engine import QueryEngine
from core.db_client import DBClient
from core.models import LLMConfig
from utils.storage import Storage
from .threads import QueryThread

class ConfigDialog(QDialog):
    def __init__(self, current_config, parent=None):
        super().__init__(parent)
        self.setWindowTitle("系统设置")
        self.setMinimumWidth(400)
        self.config = current_config
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        form = QFormLayout()

        # LLM Settings
        self.model_type = QComboBox()
        self.model_type.addItems(["openai", "vllm", "tongyi"])
        self.model_type.setCurrentText(self.config['llm']['model_type'])

        self.model_name = QLineEdit(self.config['llm']['model_name'])
        self.api_key = QLineEdit(self.config['llm']['api_key'])
        self.api_key.setEchoMode(QLineEdit.Password)
        self.api_base = QLineEdit(self.config['llm']['api_base_url'])

        form.addRow("模型类型:", self.model_type)
        form.addRow("模型名称:", self.model_name)
        form.addRow("API Key:", self.api_key)
        form.addRow("API Base URL:", self.api_base)

        # DB Settings
        form.addRow(QLabel("--- 数据库设置 ---"))
        self.db_type = QComboBox()
        self.db_type.addItems(["sqlite", "mysql", "postgresql"])
        self.db_type.setCurrentText(self.config['db']['db_type'])

        self.db_host = QLineEdit(self.config['db']['host'])
        self.db_port = QSpinBox()
        self.db_port.setRange(1, 65535)
        self.db_port.setValue(self.config['db']['port'])
        self.db_user = QLineEdit(self.config['db']['username'])
        self.db_pass = QLineEdit(self.config['db']['password'])
        self.db_pass.setEchoMode(QLineEdit.Password)
        self.db_name = QLineEdit(self.config['db']['database'])

        form.addRow("数据库类型:", self.db_type)
        form.addRow("主机:", self.db_host)
        form.addRow("端口:", self.db_port)
        form.addRow("用户名:", self.db_user)
        form.addRow("密码:", self.db_pass)
        form.addRow("库名/路径:", self.db_name)

        layout.addLayout(form)

        btns = QHBoxLayout()
        save_btn = QPushButton("保存")
        save_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btns.addWidget(save_btn)
        btns.addWidget(cancel_btn)
        layout.addLayout(btns)

        self.setLayout(layout)

    def get_config(self):
        return {
            "llm": {
                "model_type": self.model_type.currentText(),
                "model_name": self.model_name.text(),
                "api_key": self.api_key.text(),
                "api_base_url": self.api_base.text()
            },
            "db": {
                "db_type": self.db_type.currentText(),
                "host": self.db_host.text(),
                "port": self.db_port.value(),
                "username": self.db_user.text(),
                "password": self.db_pass.text(),
                "database": self.db_name.text()
            }
        }

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SQLBot Pro - 生产级智能问数系统")
        self.resize(1200, 800)

        self.storage = Storage(os.path.expanduser("~/.sqlbot_pro"))
        if not os.path.exists(os.path.expanduser("~/.sqlbot_pro")):
            os.makedirs(os.path.expanduser("~/.sqlbot_pro"))

        self.config = self.storage.load_config()
        self.engine = None
        self.db_client = None

        self.init_ui()
        self.init_engine()

    def init_ui(self):
        # Apply dark theme stylesheet
        self.setStyleSheet("""
            QMainWindow { background-color: #2b2b2b; color: #efefef; }
            QWidget { background-color: #2b2b2b; color: #efefef; }
            QTextEdit, QLineEdit, QListWidget, QTableWidget {
                background-color: #333333; border: 1px solid #555555; border-radius: 4px;
            }
            QPushButton {
                background-color: #0078d4; color: white; border: none; padding: 8px 16px; border-radius: 4px;
            }
            QPushButton:hover { background-color: #0086f0; }
            QPushButton:disabled { background-color: #555555; }
            QStatusBar { background-color: #1e1e1e; }
        """)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        # Left Panel: History
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.addWidget(QLabel("历史记录"))
        self.history_list = QListWidget()
        self.history_list.itemClicked.connect(self.load_history_item)
        self.refresh_history()
        left_layout.addWidget(self.history_list)

        config_btn = QPushButton("系统设置")
        config_btn.clicked.connect(self.show_config)
        left_layout.addWidget(config_btn)

        # Splitter for Main Content
        splitter = QSplitter(Qt.Horizontal)

        # Center Panel: Chat
        chat_panel = QWidget()
        chat_layout = QVBoxLayout(chat_panel)
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        chat_layout.addWidget(self.chat_display)

        input_area = QHBoxLayout()
        self.query_input = QLineEdit()
        self.query_input.setPlaceholderText("请输入您的问题，例如：查询2023年销售额前十的产品")
        self.query_input.returnPressed.connect(self.run_query)
        self.send_btn = QPushButton("发送")
        self.send_btn.clicked.connect(self.run_query)
        input_area.addWidget(self.query_input)
        input_area.addWidget(self.send_btn)
        chat_layout.addLayout(input_area)

        # Right Panel: SQL & Results
        res_panel = QTabWidget()
        self.sql_display = QTextEdit()
        self.sql_display.setReadOnly(True)
        self.sql_display.setFont(QFont("Consolas", 10))

        self.data_table = QTableWidget()

        self.log_console = QTextEdit()
        self.log_console.setReadOnly(True)
        self.log_console.setFont(QFont("Consolas", 9))

        res_panel.addTab(self.data_table, "查询结果")
        res_panel.addTab(self.sql_display, "生成SQL")
        res_panel.addTab(self.log_console, "执行日志")

        splitter.addWidget(chat_panel)
        splitter.addWidget(res_panel)
        splitter.setSizes([600, 400])

        main_layout.addWidget(left_panel, 1)
        main_layout.addWidget(splitter, 5)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")

    def init_engine(self):
        try:
            lc = self.config['llm']
            llm_config = LLMConfig(
                model_type=lc['model_type'],
                model_name=lc['model_name'],
                api_key=lc['api_key'],
                api_base_url=lc['api_base_url']
            )

            self.db_client = DBClient(self.config['db']['db_type'], self.config['db'])

            # templates_dir is now bundled in the docs/sqlbot/templates folder
            current_file_dir = os.path.dirname(os.path.abspath(__file__))
            templates_dir = os.path.join(os.path.dirname(current_file_dir), 'templates')

            self.engine = QueryEngine(llm_config, self.db_client, templates_dir)
            self.log("系统引擎初始化成功")
        except Exception as e:
            self.log(f"引擎初始化失败: {str(e)}")

    def log(self, msg):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_console.append(f"[{timestamp}] {msg}")

    def show_config(self):
        diag = ConfigDialog(self.config, self)
        if diag.exec_() == QDialog.Accepted:
            self.config = diag.get_config()
            self.storage.save_config(self.config)
            self.init_engine()

    def refresh_history(self):
        self.history_list.clear()
        for item in self.storage.load_history():
            li = QListWidgetItem(item['question'])
            li.setData(Qt.UserRole, item)
            self.history_list.addItem(li)

    def load_history_item(self, item):
        data = item.data(Qt.UserRole)
        self.chat_display.setText(f"<b>问:</b> {data['question']}<br><br><b>答:</b> {data['answer']}")
        if data.get('sql'):
            self.sql_display.setText(data['sql'])
        if data.get('data'):
            self.display_data(data['data'])

    def run_query(self):
        question = self.query_input.text().strip()
        if not question or not self.engine:
            return

        self.query_input.clear()
        self.chat_display.append(f"<b style='color:#0078d4'>问:</b> {question}")
        self.status_bar.showMessage("正在处理...")
        self.send_btn.setEnabled(False)

        schema = self.db_client.get_schema_info()
        self.thread = QueryThread(self.engine, question, schema, self.config['db']['db_type'])
        self.thread.chunk_received.connect(self.on_chunk)
        self.thread.error.connect(self.on_error)
        self.thread.finished.connect(self.on_finished)
        self.thread.start()

        self.current_answer = ""
        self.current_sql = ""
        self.last_question = question

    def on_chunk(self, chunk):
        if chunk['type'] == 'sql_delta':
            self.current_sql += chunk['content']
            self.sql_display.setText(self.current_sql)
        elif chunk['type'] == 'sql_extracted':
            self.current_sql = chunk['sql']
            self.sql_display.setText(self.current_sql)
            self.log(f"提取到SQL: {self.current_sql}")
        elif chunk['type'] == 'data_result':
            self.display_data(chunk['data'])
            self.log("成功获取数据结果")
        elif chunk['type'] == 'error':
            self.chat_display.append(f"<b style='color:red'>系统错误:</b> {chunk['content']}")
            self.log(f"错误: {chunk['content']}")

    def display_data(self, data_obj):
        fields = data_obj.get('fields', [])
        data = data_obj.get('data', [])

        self.data_table.setColumnCount(len(fields))
        self.data_table.setRowCount(len(data))
        self.data_table.setHorizontalHeaderLabels(fields)

        for r, row in enumerate(data):
            for c, field in enumerate(fields):
                self.data_table.setItem(r, c, QTableWidgetItem(str(row.get(field, ''))))

    def on_error(self, err_msg):
        self.status_bar.showMessage("执行失败")
        self.chat_display.append(f"<b style='color:red'>执行异常:</b> {err_msg}")
        self.send_btn.setEnabled(True)

    def on_finished(self):
        self.status_bar.showMessage("执行完成")
        self.send_btn.setEnabled(True)
        # For simplicity, we assume the last full content is the answer or it's implicitly table result
        self.storage.add_history_item(self.last_question, "查询完成，见结果面板", self.current_sql)
        self.refresh_history()
