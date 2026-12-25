# -*- coding: utf-8 -*-
"""Q1 Web 服务一键启动器（由纯 ASCII bat 调用，避免 Windows 中文路径编码问题）。"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(ROOT, "代码", "后端", "app.py")

if not os.path.isfile(APP):
    print("ERROR: app.py not found:", APP)
    sys.exit(1)

print("Starting Q1 Web service...")
print("Open: http://127.0.0.1:5000")
sys.stdout.flush()
subprocess.call([sys.executable, APP])
