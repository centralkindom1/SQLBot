#!/usr/bin/env python3
"""
SQLBot PyQt5 图形界面
用于启动和体验自然语言RAG智能查询功能
"""

import sys
import os
import json
import requests
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QTextEdit, QLineEdit, QPushButton, QLabel, QSplitter, QStatusBar,
    QMessageBox, QTabWidget, QListWidget, QListWidgetItem
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QIcon, QTextCursor


class APIClient:
    """API客户端类"""
    def __init__(self, base_url="http://localhost:8000", api_key="sk-000f9768c7124731a51c48bb2ef9d721"):
        self.base_url = base_url
        self.api_key = api_key
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
    
    def get_ai_models(self):
        """获取AI模型列表"""
        try:
            print(f"[DEBUG] 请求AI模型列表: {self.base_url}/api/v1/system/aimodel")
            response = requests.get(f"{self.base_url}/api/v1/system/aimodel", headers=self.headers)
            print(f"[DEBUG] AI模型列表响应: {response.status_code}")
            return response.json()
        except Exception as e:
            print(f"[DEBUG] 获取AI模型列表失败: {str(e)}")
            return {"error": str(e)}
    
    def query_data(self, question):
        """查询数据"""
        try:
            print(f"[DEBUG] 发送查询请求: {question}")
            payload = {"question": question}
            response = requests.post(f"{self.base_url}/api/v1/chat", 
                                   json=payload, headers=self.headers)
            print(f"[DEBUG] 查询响应状态码: {response.status_code}")
            result = response.json()
            print(f"[DEBUG] 查询响应数据: {result}")
            return result
        except Exception as e:
            print(f"[DEBUG] 查询数据失败: {str(e)}")
            return {"error": str(e)}
    
    def get_chat_history(self):
        """获取聊天历史"""
        try:
            print(f"[DEBUG] 请求聊天历史: {self.base_url}/api/v1/chat/history")
            response = requests.get(f"{self.base_url}/api/v1/chat/history", headers=self.headers)
            print(f"[DEBUG] 聊天历史响应: {response.status_code}")
            return response.json()
        except Exception as e:
            print(f"[DEBUG] 获取聊天历史失败: {str(e)}")
            return {"error": str(e)}


class QueryWorker(QThread):
    """查询工作线程，防止GUI冻结"""
    result_ready = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)
    debug_message = pyqtSignal(str)  # 添加调试信息信号
    
    def __init__(self, api_client, question, main_widget=None):
        super().__init__()
        self.api_client = api_client
        self.question = question
        self.main_widget = main_widget
    
    def run(self):
        try:
            # 发送调试信息
            self.debug_message.emit(f"开始处理查询: {self.question}")
            self.debug_message.emit(f"向API服务器发送请求: {self.api_client.base_url}/api/v1/chat")
            
            result = self.api_client.query_data(self.question)
            
            if "error" in result:
                self.debug_message.emit(f"API返回错误: {result['error']}")
            else:
                self.debug_message.emit(f"成功接收响应，生成SQL: {result.get('sql_generated', 'N/A')[:50]}...")
            
            self.result_ready.emit(result)
        except Exception as e:
            self.debug_message.emit(f"请求过程中发生异常: {str(e)}")
            self.error_occurred.emit(str(e))


class ChatHistoryWidget(QWidget):
    """聊天历史侧边栏"""
    def __init__(self):
        super().__init__()
        self.main_window = None  # 保存主窗口引用
        self.init_ui()
    
    def set_main_window(self, main_window):
        """设置主窗口引用"""
        self.main_window = main_window
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        self.history_list = QListWidget()
        self.history_list.itemClicked.connect(self.on_item_clicked)
        self.history_list.setStyleSheet("""
            QListWidget {
                background-color: #2d2d30;
                color: #dcdcdc;
                border: 1px solid #4a4a4a;
            }
            QListWidget::item {
                background-color: #2d2d30;
                color: #dcdcdc;
                padding: 5px;
            }
            QListWidget::item:selected {
                background-color: #3e3e42;
                color: white;
            }
            QListWidget::item:hover {
                background-color: #3e3e42;
            }
        """)
        
        history_label = QLabel("聊天历史")
        history_label.setStyleSheet("color: white; font-weight: bold; padding: 5px;")
        layout.addWidget(history_label)
        layout.addWidget(self.history_list)
        
        self.setLayout(layout)
    
    def update_history(self, history):
        """更新聊天历史列表"""
        self.history_list.clear()
        for item in history:
            if isinstance(item, dict) and 'question' in item:
                list_item = QListWidgetItem(item['question'][:50] + "..." if len(item['question']) > 50 else item['question'])
                list_item.setData(Qt.UserRole, item)
                self.history_list.addItem(list_item)
    
    def on_item_clicked(self, item):
        """点击历史项目时触发信号"""
        data = item.data(Qt.UserRole)
        if data:
            # 尝试使用保存的主窗口引用
            if self.main_window and hasattr(self.main_window, 'show_history_detail'):
                self.main_window.show_history_detail(data)
            else:
                # 备用方法，如果main_window引用不可用
                parent = self.parent()
                if parent and hasattr(parent, 'show_history_detail'):
                    parent.show_history_detail(data)
                elif parent and parent.parent() and hasattr(parent.parent(), 'show_history_detail'):
                    parent.parent().show_history_detail(data)


class MainChatWidget(QWidget):
    """主聊天界面"""
    def __init__(self):
        super().__init__()
        self.api_client = APIClient()
        self.init_ui()
        self.load_history()
    
    def log_debug_message(self, message):
        """记录调试信息到控制台"""
        if hasattr(self, 'debug_console'):
            timestamp = datetime.now().strftime("%H:%M:%S")
            self.debug_console.append(f"[{timestamp}] {message}")
            # 滚动到底部
            self.debug_console.moveCursor(QTextCursor.End)
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # 显示区域
        self.display_area = QTextEdit()
        self.display_area.setReadOnly(True)
        self.display_area.setFont(QFont("Consolas", 10))
        self.display_area.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #dcdcdc;
                border: 1px solid #4a4a4a;
                padding: 10px;
            }
        """)
        
        # 输入区域
        input_layout = QHBoxLayout()
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("请输入您的查询问题...")
        self.input_field.setStyleSheet("""
            QLineEdit {
                background-color: #3c3c3c;
                color: #dcdcdc;
                border: 1px solid #4a4a4a;
                padding: 5px;
                border-radius: 3px;
            }
        """)
        self.input_field.returnPressed.connect(self.send_query)
        
        self.send_button = QPushButton("发送")
        self.send_button.setStyleSheet("""
            QPushButton {
                background-color: #4a4a4a;
                color: white;
                border: 1px solid #5a5a5a;
                padding: 5px 15px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #5a5a5a;
            }
            QPushButton:pressed {
                background-color: #6a6a6a;
            }
        """)
        self.send_button.clicked.connect(self.send_query)
        
        input_layout.addWidget(self.input_field)
        input_layout.addWidget(self.send_button)
        
        # 添加到布局
        title_label = QLabel("SQLBot 智能查询")
        title_label.setStyleSheet("color: white; font-size: 14px; font-weight: bold; padding: 5px;")
        layout.addWidget(title_label)
        layout.addWidget(self.display_area)
        layout.addLayout(input_layout)
        
        # 调试控制台
        debug_title = QLabel("调试控制台")
        debug_title.setStyleSheet("color: white; font-size: 12px; font-weight: bold; padding: 5px;")
        
        self.debug_console = QTextEdit()
        self.debug_console.setMaximumHeight(150)
        self.debug_console.setReadOnly(True)
        self.debug_console.setFont(QFont("Consolas", 9))
        self.debug_console.setStyleSheet("""
            QTextEdit {
                background-color: #252525;
                color: #aaaaaa;
                border: 1px solid #4a4a4a;
                padding: 5px;
            }
        """)
        
        layout.addWidget(debug_title)
        layout.addWidget(self.debug_console)
        
        self.setLayout(layout)
        
        # 记录初始调试信息
        self.log_debug_message("SQLBot GUI 已启动")
        self.log_debug_message("API客户端已初始化")
        self.log_debug_message(f"API服务器地址: {self.api_client.base_url}")
        self.log_debug_message("等待用户查询...")
    
    def send_query(self):
        """发送查询请求"""
        question = self.input_field.text().strip()
        if not question:
            return
        
        # 显示用户问题
        self.append_message("您", question, "user")
        self.input_field.clear()
        
        # 禁用输入直到收到响应
        self.input_field.setEnabled(False)
        self.send_button.setEnabled(False)
        
        # 创建工作线程
        self.worker = QueryWorker(self.api_client, question, self)
        self.worker.result_ready.connect(self.on_query_result)
        self.worker.error_occurred.connect(self.on_query_error)
        self.worker.debug_message.connect(self.log_debug_message)
        self.worker.start()
    
    def on_query_result(self, result):
        """处理查询结果"""
        # 重新启用输入
        self.input_field.setEnabled(True)
        self.send_button.setEnabled(True)
        
        if "error" in result:
            self.append_message("错误", result["error"], "error")
        else:
            # 显示AI的回答
            self.append_message("SQLBot", result.get("answer", "未获得回答"), "bot")
            
            # 显示生成的SQL
            if "sql_generated" in result and result["sql_generated"]:
                self.append_message("生成的SQL", result["sql_generated"], "sql")
            
            # 显示实际查询数据结果
            if "actual_data" in result and result["actual_data"]:
                data_str = "实际查询数据:\n"
                for i, record in enumerate(result["actual_data"]):
                    data_str += f"记录 {i+1}: {record}\n"
                self.append_message("数据结果", data_str, "data")
            else:
                # 即使没有特定匹配的数据，也显示数据库中的一些示例数据
                try:
                    sample_data_result = self.api_client.query_data("显示所有数据")
                    if "actual_data" in sample_data_result and sample_data_result["actual_data"]:
                        data_str = "数据库示例数据 (因无匹配结果):\n"
                        for i, record in enumerate(sample_data_result["actual_data"][:3]):  # 只显示前3条
                            data_str += f"记录 {i+1}: {record}\n"
                        self.append_message("数据结果", data_str, "data")
                except:
                    # 如果无法获取示例数据，则跳过
                    pass
        
        # 刷新历史记录
        try:
            # 先尝试通过chat_history_widget刷新
            if hasattr(self, 'chat_history_widget') and self.chat_history_widget:
                # 通过主窗口刷新历史
                main_window = self.window()
                if main_window and hasattr(main_window, 'refresh_history'):
                    main_window.refresh_history()
        except Exception as e:
            print(f"刷新历史记录时出错: {e}")
    
    def on_query_error(self, error_msg):
        """处理查询错误"""
        self.input_field.setEnabled(True)
        self.send_button.setEnabled(True)
        self.append_message("错误", error_msg, "error")
    
    def append_message(self, sender, message, msg_type="normal"):
        """添加消息到显示区域"""
        cursor = self.display_area.textCursor()
        cursor.movePosition(QTextCursor.End)
        
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        if msg_type == "user":
            cursor.insertHtml(f'<p style="color: #4da6ff; font-weight: bold;">[{timestamp}] {sender}: {message}</p>')
        elif msg_type == "bot":
            cursor.insertHtml(f'<p style="color: #66ff66; font-weight: bold;">[{timestamp}] {sender}: {message}</p>')
        elif msg_type == "sql":
            cursor.insertHtml(f'<p style="color: #ff66cc; font-family: monospace; background-color: #252526; padding: 5px; border-radius: 3px;">[{timestamp}] {sender}:<br>{message}</p>')
        elif msg_type == "data":
            # 特殊样式用于显示数据结果
            data_html = f'<div style="margin: 5px 0; padding: 8px; background-color: #2a2a2a; border-left: 3px solid #569cd6; border-radius: 0 3px 3px 0;">'
            data_html += f'<span style="color: #569cd6; font-weight: bold;">[{timestamp}] {sender}:</span><br>'
            # 处理换行和记录格式
            formatted_message = message.replace('\n', '<br>')
            data_html += f'<span style="color: #d4d4d4;">{formatted_message}</span></div>'
            cursor.insertHtml(data_html)
        elif msg_type == "error":
            cursor.insertHtml(f'<p style="color: #ff6666; font-weight: bold;">[{timestamp}] {sender}: {message}</p>')
        else:
            cursor.insertHtml(f'<p style="color: #cccccc;">[{timestamp}] {sender}: {message}</p>')
        
        self.display_area.setTextCursor(cursor)
        self.display_area.ensureCursorVisible()
    
    def load_history(self):
        """加载历史记录"""
        try:
            history = self.api_client.get_chat_history()
            if isinstance(history, list) and history:
                last_conversation = history[0]  # 最近的一次对话
                self.append_message("系统", f"加载了 {len(history)} 条历史记录", "normal")
        except Exception as e:
            self.append_message("错误", f"加载历史记录失败: {str(e)}", "error")


class SQLBotMainWindow(QMainWindow):
    """SQLBot主窗口"""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SQLBot - 自然语言RAG智能查询系统")
        self.setGeometry(100, 100, 1200, 800)
        
        # 设置深色主题
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2b2b2b;
            }
            QMenuBar {
                background-color: #3c3c3c;
                color: white;
                spacing: 3px;
            }
            QMenuBar::item {
                background: transparent;
                padding: 5px;
            }
            QMenuBar::item:selected {
                background: #555555;
            }
            QMenuBar::item:pressed {
                background: #777777;
            }
            QStatusBar {
                background-color: #3c3c3c;
                color: white;
            }
            QSplitter::handle {
                background-color: #4a4a4a;
            }
        """)
        
        self.init_ui()
        self.start_api_server_if_needed()
    
    def init_ui(self):
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        
        # 创建聊天历史侧边栏
        self.chat_history_widget = ChatHistoryWidget()
        
        # 创建主聊天窗口
        self.main_chat_widget = MainChatWidget()
        
        # 添加到分割器
        splitter.addWidget(self.chat_history_widget)
        splitter.addWidget(self.main_chat_widget)
        
        # 设置分割比例
        splitter.setSizes([250, 950])
        
        # 布局
        layout = QHBoxLayout()
        layout.addWidget(splitter)
        central_widget.setLayout(layout)
        
        # 设置组件间引用
        self.chat_history_widget.set_main_window(self)
        
        # 让主聊天窗口也能访问历史记录组件
        self.main_chat_widget.chat_history_widget = self.chat_history_widget
        
        # 状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪 - 准备开始自然语言查询体验")
        
        # 菜单栏
        menubar = self.menuBar()
        file_menu = menubar.addMenu('文件')
        
        exit_action = file_menu.addAction('退出')
        exit_action.triggered.connect(self.close)
        
        # 工具菜单
        tools_menu = menubar.addMenu('工具')
        
        refresh_action = tools_menu.addAction('刷新历史')
        refresh_action.triggered.connect(self.refresh_history)
        
        # 关于菜单
        help_menu = menubar.addMenu('帮助')
        
        about_action = help_menu.addAction('关于')
        about_action.triggered.connect(self.show_about)
    
    def start_api_server_if_needed(self):
        """检查并启动API服务器（如果需要）"""
        import subprocess
        import socket
        
        # 检查端口是否已被占用
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        result = sock.connect_ex(('127.0.0.1', 8000))
        sock.close()
        
        if result == 0:
            self.status_bar.showMessage("检测到API服务器已在运行")
        else:
            self.status_bar.showMessage("正在启动API服务器...")
            # 启动SQLite API服务器
            try:
                # 在后台启动服务器
                subprocess.Popen([sys.executable, "simple_sqlbot_api.py"], 
                                cwd=os.path.dirname(os.path.abspath(__file__)))
                
                # 等待服务器启动
                QTimer.singleShot(3000, lambda: self.status_bar.showMessage("API服务器已启动"))
            except Exception as e:
                self.status_bar.showMessage(f"启动API服务器失败: {str(e)}")
    
    def refresh_history(self):
        """刷新聊天历史"""
        try:
            history = self.main_chat_widget.api_client.get_chat_history()
            if isinstance(history, list):
                self.chat_history_widget.update_history(history)
                self.status_bar.showMessage(f"已刷新历史记录，共 {len(history)} 条")
            else:
                self.status_bar.showMessage("获取历史记录失败")
        except Exception as e:
            self.status_bar.showMessage(f"刷新历史记录失败: {str(e)}")
    
    def show_history_detail(self, history_item):
        """显示历史记录详情"""
        if isinstance(history_item, dict):
            self.main_chat_widget.display_area.clear()
            self.main_chat_widget.append_message("历史记录", "显示历史对话内容:", "normal")
            if "question" in history_item:
                self.main_chat_widget.append_message("问题", history_item["question"], "normal")
            if "answer" in history_item:
                self.main_chat_widget.append_message("回答", history_item["answer"], "normal")
            if "sql_generated" in history_item and history_item["sql_generated"]:
                self.main_chat_widget.append_message("生成的SQL", history_item["sql_generated"], "sql")
    
    def show_about(self):
        """显示关于对话框"""
        QMessageBox.about(self, "关于 SQLBot", 
                         "SQLBot - 自然语言RAG智能查询系统\n\n"
                         "版本: 1.0\n"
                         "功能: 通过自然语言查询数据，使用RAG技术生成SQL并返回结果\n\n"
                         "使用方法:\n"
                         "1. 在输入框中输入自然语言查询\n"
                         "2. 点击发送或按回车键\n"
                         "3. 查看生成的SQL和查询结果")


def main():
    app = QApplication(sys.argv)
    
    # 设置应用图标和样式
    app.setApplicationName("SQLBot")
    app.setApplicationVersion("1.0")
    
    # 创建主窗口
    window = SQLBotMainWindow()
    window.show()
    
    # 初始加载历史记录
    QTimer.singleShot(1000, window.refresh_history)
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()