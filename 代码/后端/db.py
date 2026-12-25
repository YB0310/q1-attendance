# -*- coding: utf-8 -*-
"""数据库访问层：MySQL 连接、建表校验、结果入库与查询。"""
import os
from contextlib import contextmanager
from datetime import datetime

import pymysql

DB_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", "123456"),
    "database": os.getenv("MYSQL_DB", "attendance_db"),
    "charset": "utf8mb4",
}


@contextmanager
def get_conn():
    conn = pymysql.connect(**DB_CONFIG, autocommit=False)
    try:
        yield conn
    finally:
        conn.close()


def check_ready() -> bool:
    """检查数据库与表是否就绪，不就绪时上层降级为纯内存计算。"""
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM import_batch")
                cur.fetchone()
        return True
    except Exception:
        return False


def save_batch(batch_no, filenames, result_df, summary) -> int:
    """把一次计算结果写入 import_batch + attendance_result，返回批次ID。"""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO import_batch
                   (batch_no, emp_file, punch_file, leave_file, trip_file,
                    total_rows, am_missing, pm_missing, branch_count)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    batch_no, filenames[0], filenames[1], filenames[2], filenames[3],
                    summary["total_rows"], summary["am_missing"],
                    summary["pm_missing"], summary["branch_count"],
                ),
            )
            batch_id = cur.lastrowid
            sql = """INSERT INTO attendance_result
                     (batch_id, branch, emp_id, stat_date, am_missing, pm_missing)
                     VALUES (%s,%s,%s,%s,%s,%s)"""
            cur.executemany(
                sql,
                [
                    (
                        batch_id, r["分公司"], r["员工ID"], r["日期"],
                        r["上午是否缺卡"], r["下午是否缺卡"],
                    )
                    for _, r in result_df.iterrows()
                ],
            )
        conn.commit()
    return batch_id


def query_records(branch="", stat_date="", am="", pm="", keyword="", page=1, size=50):
    """带筛选与分页的结果查询。"""
    where, args = ["1=1"], []
    if branch:
        where.append("branch = %s"); args.append(branch)
    if stat_date:
        where.append("stat_date = %s"); args.append(stat_date)
    if am:
        where.append("am_missing = %s"); args.append(am)
    if pm:
        where.append("pm_missing = %s"); args.append(pm)
    if keyword:
        where.append("(emp_id LIKE %s OR branch LIKE %s)")
        args.extend([f"%{keyword}%", f"%{keyword}%"])
    w = " AND ".join(where)
    offset = (max(1, page) - 1) * max(1, min(size, 500))
    with get_conn() as conn:
        with conn.cursor(pymysql.cursors.DictCursor) as cur:
            cur.execute(f"SELECT COUNT(*) AS cnt FROM attendance_result WHERE {w}", args)
            total = cur.fetchone()["cnt"]
            cur.execute(
                f"""SELECT id, batch_id, branch AS '分公司', emp_id AS '员工ID',
                           DATE_FORMAT(stat_date,'%%Y-%%m-%%d') AS '日期',
                           am_missing AS '上午是否缺卡', pm_missing AS '下午是否缺卡'
                    FROM attendance_result WHERE {w}
                    ORDER BY branch, emp_id, stat_date LIMIT %s OFFSET %s""",
                args + [size, offset],
            )
            rows = cur.fetchall()
    return total, rows


def query_charts(batch_id=None):
    """为三类图表提供聚合数据。"""
    where = "WHERE 1=1"
    args = []
    if batch_id:
        where += " AND batch_id = %s"
        args.append(batch_id)
    with get_conn() as conn:
        with conn.cursor(pymysql.cursors.DictCursor) as cur:
            cur.execute(
                f"""SELECT branch AS name, SUM(am_missing='是') AS am, SUM(pm_missing='是') AS pm,
                           SUM(am_missing='是' OR pm_missing='是') AS total
                    FROM attendance_result {where} GROUP BY branch ORDER BY total DESC""",
                args,
            )
            by_branch = cur.fetchall()
            cur.execute(
                f"""SELECT SUM(am_missing='是') AS am, SUM(pm_missing='是') AS pm
                    FROM attendance_result {where}""",
                args,
            )
            ratio = cur.fetchone() or {"am": 0, "pm": 0}
            cur.execute(
                f"""SELECT DATE_FORMAT(stat_date,'%%Y-%%m-%%d') AS d,
                           SUM(am_missing='是') AS am, SUM(pm_missing='是') AS pm
                    FROM attendance_result {where} GROUP BY stat_date ORDER BY stat_date""",
                args,
            )
            by_date = cur.fetchall()
    return {"by_branch": by_branch, "ratio": ratio, "by_date": by_date}


def list_batches():
    with get_conn() as conn:
        with conn.cursor(pymysql.cursors.DictCursor) as cur:
            cur.execute("SELECT * FROM import_batch ORDER BY id DESC LIMIT 20")
            return cur.fetchall()
