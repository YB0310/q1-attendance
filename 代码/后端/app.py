# -*- coding: utf-8 -*-
"""
Q1 打卡信息处理系统 · Flask + MySQL 后端（进阶版2 Web / 进阶版3 系统构建）

分层：
  core.py  —— 考勤规则计算核心（纯算法，可独立测试）
  db.py    —— 数据访问层（MySQL 入库、分页查询、图表聚合）
  app.py   —— 接口层（上传计算、查询、图表、导出、批次、健康检查）

启动：python app.py  （默认 http://127.0.0.1:5000）
"""
import io
import os
import shutil
import tempfile
from datetime import datetime

import pandas as pd
import pymysql
from flask import Flask, jsonify, request, send_file, send_from_directory

import db
from core import ValidationError, process_attendance

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.normpath(os.path.join(BASE_DIR, "..", "Web", "static"))
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)

app = Flask(__name__, static_folder=None)
# 允许 20MB 上传
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

# 内存兜底：MySQL 不可用时仍可完成上传计算和导出
MEMORY_STORE = {"result": None, "summary": None, "files": [], "batch": None}


def init_db():
    """自动执行 sql/init.sql，建库建表；失败仅打印提示，不阻断服务。"""
    try:
        conn = pymysql.connect(
            host=db.DB_CONFIG["host"], port=db.DB_CONFIG["port"],
            user=db.DB_CONFIG["user"], password=db.DB_CONFIG["password"],
            charset="utf8mb4", autocommit=True,
        )
        with conn.cursor() as cur:
            cur.execute(
                "CREATE DATABASE IF NOT EXISTS attendance_db "
                "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cur.execute("USE attendance_db")
            with open(os.path.join(BASE_DIR, "sql", "init.sql"), "r", encoding="utf-8") as f:
                sql = f.read()
            for stmt in sql.split(";"):
                s = stmt.strip()
                if s and not s.startswith("--"):
                    cur.execute(s)
        conn.close()
        print("[OK] MySQL 数据库 attendance_db 初始化完成")
    except Exception as exc:
        print(f"[WARN] MySQL 暂不可用，将以内存模式提供上传计算：{exc}")


@app.after_request
def cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return resp


def ok(data, message="ok"):
    return jsonify({"code": 0, "message": message, "data": data})


def fail(message, code=1):
    return jsonify({"code": code, "message": message, "data": None}), 400


@app.route("/api/health")
def health():
    return ok({"status": "running", "mysql": db.check_ready(), "time": datetime.now().isoformat(timespec="seconds")})


@app.route("/")
def index():
    return send_from_directory(WEB_DIR, "index.html")


@app.route("/static/<path:filename>")
def static_file(filename):
    return send_from_directory(WEB_DIR, filename)


@app.route("/api/analyze", methods=["POST", "OPTIONS"])
def analyze():
    """上传 4 个文件 → 核心算法计算 → 入库 → 返回统计与预览。"""
    if request.method == "OPTIONS":
        return ok(None)
    mapping = {
        "emp": "全员明细",
        "punch": "打卡原始数据",
        "leave": "请假申请单",
        "trip": "出差申请单",
    }
    tmp = tempfile.mkdtemp(prefix="att_")
    paths = []
    try:
        for key, label in mapping.items():
            f = request.files.get(key)
            if f is None or not f.filename:
                return fail(f"缺少{label}文件")
            ext = os.path.splitext(f.filename)[1].lower()
            if ext not in (".xlsx", ".xls", ".csv"):
                return fail(f"{label}格式不支持：{ext}（仅支持 xlsx/xls/csv）")
            p = os.path.join(tmp, key + ext)
            f.save(p)
            if os.path.getsize(p) == 0:
                return fail(f"{label}文件为空")
            paths.append(p)
        res = process_attendance(*paths, os.path.join(EXPORT_DIR, "split"))
        batch_no = datetime.now().strftime("B%Y%m%d%H%M%S")
        batch_id = None
        if db.check_ready():
            try:
                batch_id = db.save_batch(batch_no, [request.files[k].filename for k in mapping], res["data"], res)
            except Exception as exc:
                print("[WARN] 入库失败，转为内存模式：", exc)
        MEMORY_STORE.update(result=res["data"], summary=res["summary"], files=res["files"], batch=batch_id)
        return ok({
            "batch_no": batch_no,
            "batch_id": batch_id,
            "persisted": batch_id is not None,
            "total_rows": res["total_rows"],
            "am_missing": res["am_missing"],
            "pm_missing": res["pm_missing"],
            "branch_count": res["branch_count"],
            "exemption_count": res["exemption_count"],
            "summary": res["summary"].to_dict(orient="records"),
            "preview": res["data"].head(100).to_dict(orient="records"),
        }, "计算完成")
    except ValidationError as e:
        return fail(str(e))
    except Exception as e:
        return fail(f"计算失败：{type(e).__name__}: {e}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@app.route("/api/records")
def records():
    """分页查询（支持分公司、日期、上下午、关键字筛选）。"""
    args = request.args
    if db.check_ready():
        total, rows = db.query_records(
            branch=args.get("branch", ""), stat_date=args.get("date", ""),
            am=args.get("am", ""), pm=args.get("pm", ""), keyword=args.get("keyword", ""),
            page=int(args.get("page", 1)), size=int(args.get("size", 50)),
        )
        return ok({"total": total, "rows": rows})
    # 内存降级筛选
    df = MEMORY_STORE.get("result")
    if df is None:
        return ok({"total": 0, "rows": []})
    for col, key in [("分公司", "branch"), ("日期", "date"), ("上午是否缺卡", "am"), ("下午是否缺卡", "pm")]:
        v = args.get(key, "")
        if v:
            df = df[df[col] == v]
    kw = args.get("keyword", "")
    if kw:
        df = df[df["员工ID"].str.contains(kw, na=False) | df["分公司"].str.contains(kw, na=False)]
    page, size = int(args.get("page", 1)), int(args.get("size", 50))
    return ok({"total": len(df), "rows": df.iloc[(page - 1) * size: page * size].to_dict(orient="records")})


@app.route("/api/charts")
def charts():
    """三类可视化数据。"""
    bid = request.args.get("batch_id", type=int)
    if db.check_ready():
        return ok(db.query_charts(bid))
    df = MEMORY_STORE.get("result")
    if df is None:
        return ok({"by_branch": [], "ratio": {"am": 0, "pm": 0}, "by_date": []})
    by_branch = []
    for br, g in df.groupby("分公司"):
        am = int((g["上午是否缺卡"] == "是").sum())
        pm = int((g["下午是否缺卡"] == "是").sum())
        by_branch.append({"name": br, "am": am, "pm": pm, "total": int(((g["上午是否缺卡"] == "是") | (g["下午是否缺卡"] == "是")).sum())})
    by_date = []
    for d, g in df.groupby("日期"):
        by_date.append({"d": d, "am": int((g["上午是否缺卡"] == "是").sum()), "pm": int((g["下午是否缺卡"] == "是").sum())})
    return ok({
        "by_branch": sorted(by_branch, key=lambda x: -x["total"]),
        "ratio": {"am": int((df["上午是否缺卡"] == "是").sum()), "pm": int((df["下午是否缺卡"] == "是").sum())},
        "by_date": by_date,
    })


@app.route("/api/export")
def export():
    """导出按分公司拆分的 Excel（多 Sheet 汇总工作簿）。"""
    df = MEMORY_STORE.get("result")
    if df is None:
        return fail("请先上传并计算")
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="全量明细")
        for br, g in df.groupby("分公司"):
            safe = str(br).replace("/", "_")[:31]
            g.to_excel(writer, index=False, sheet_name=safe)
    buf.seek(0)
    return send_file(
        buf, as_attachment=True, download_name="缺卡明细_按分公司.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.route("/api/batches")
def batches():
    return ok(db.list_batches() if db.check_ready() else [])


if __name__ == "__main__":
    init_db()
    port = int(os.getenv("PORT", "5000"))
    print(f"[INFO] Q1 Web 服务已启动：http://127.0.0.1:{port}")
    # 监听 0.0.0.0 以便微信小程序/手机 APP 通过局域网 IP 访问；本机仍可用 127.0.0.1
    app.run(host="0.0.0.0", port=port, debug=False)
