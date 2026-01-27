#!/usr/bin/env python3
"""
SQLBot 系统启动器
同时启动API服务器和GUI界面
"""

import subprocess
import sys
import time
import threading
import webbrowser
import socket
from PyQt5.QtWidgets import QApplication, QMessageBox, QSplashScreen
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPixmap, QFont
import os


def is_port_available(port):
    """检查端口是否被占用"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        result = s.connect_ex(('localhost', port))
        return result != 0  # 如果不能连接，说明端口可用（未被占用）


def is_port_in_use(port):
    """检查端口是否正在被使用"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        result = s.connect_ex(('localhost', port))
        return result == 0  # 如果能连接，说明端口正在被使用


def start_api_server():
    """启动API服务器"""
    try:
        # 检查端口是否已经被占用
        if is_port_in_use(8000):
            print("API服务器已经在端口8000上运行")
            return True
            
        print("正在启动API服务器...")
        # 使用subprocess启动API服务器
        api_process = subprocess.Popen([
            sys.executable, "-c", 
            """
import sys
sys.path.insert(0, '.')
from simple_sqlbot_api import app
import uvicorn
print('启动SQLBot API服务器...')
uvicorn.run(app, host='0.0.0.0', port=8000, log_level='warning')
"""
        ])
        
        # 等待服务器启动
        time.sleep(3)
        print("API服务器已启动")
        return True
    except Exception as e:
        print(f"启动API服务器失败: {e}")
        return False


def launch_gui():
    """启动GUI界面"""
    try:
        print("正在启动GUI界面...")
        # 导入并运行GUI
        import sqlbot_gui
        app = QApplication(sys.argv)
        app.setApplicationName("SQLBot")
        app.setApplicationVersion("1.0")
        
        window = sqlbot_gui.SQLBotMainWindow()
        window.show()
        
        print("GUI界面已启动")
        sys.exit(app.exec_())
    except Exception as e:
        print(f"启动GUI失败: {e}")
        import traceback
        traceback.print_exc()


def main():
    print("=" * 60)
    print("SQLBot 系统启动器")
    print("=" * 60)
    
    # 检查API服务器状态
    api_started = False
    if not is_port_in_use(8000):
        print("端口8000空闲，启动API服务器...")
        api_started = start_api_server()
        if not api_started:
            print("无法启动API服务器，程序退出")
            return
    else:
        print("检测到API服务器已在运行")
    
    # 启动GUI
    print("启动GUI界面...")
    launch_gui()


if __name__ == "__main__":
    main()