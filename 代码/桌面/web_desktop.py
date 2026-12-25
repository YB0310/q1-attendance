# -*- coding: utf-8 -*-
"""Q1 桌面 exe 壳：pywebview 套本地 Flask Web 应用（四端同构的桌面端）。"""
import urllib.request
import webview

URL = "http://127.0.0.1:5000"
TITLE = "Q1 打卡信息处理 · 桌面端"


def is_alive():
    try:
        with urllib.request.urlopen(URL + "/api/health", timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


if is_alive():
    webview.create_window(TITLE, URL, width=1280, height=820, min_size=(900, 600))
else:
    html = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
    <title>Q1 打卡信息处理</title>
    <body style="font-family:Microsoft YaHei;padding:40px;background:#f4f6fa;color:#1f2937">
    <h2>本地 Web 服务尚未启动</h2>
    <p>请双击 <code>D:\\ContestSubmit\\Q1\\start_web.bat</code> 启动服务，然后关闭本窗口并重新打开。</p>
    <p>服务地址：http://127.0.0.1:5000</p>
    </body></html>"""
    webview.create_window(TITLE, html=html, width=760, height=360)
webview.start()
