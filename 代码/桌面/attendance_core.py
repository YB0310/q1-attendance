# -*- coding: utf-8 -*-
"""
打卡信息处理核心算法（Q1 基础考题 / exe / Web / Flask 系统共用）

设计思路：
1. 自适应表头：既支持题目给出的「标准列结构」（员工ID/姓名/分公司/部门、日期/打卡时间、
   开始日期/结束日期），也兼容实际导出的考勤表（Ihr新编号 / ihr编号 / IHR账号 / OA账号、
   考勤日期 / 签到时间 / 本次状态 / 考勤开始时间、请假时间 / 出差时间带「上午/下午」区间）。
2. 半天粒度：把每条打卡归入上午(AM)或下午(PM)；把请假、出差区间展开为「日期+半天」集合。
3. 缺卡判定：员工某天某半天「无打卡记录」或「记录内状态直接为缺勤/迟到」→ 缺卡；
   若该半天命中请假或出差豁免集合 → 不判缺卡。
4. 分公司归类：优先取打卡明细自带的所属班组/分公司，其次用全员明细映射，最后归入「未分配」；
   输出时按分公司拆分为多个 Excel，并另出一份多 Sheet 汇总工作簿。

所有文件读写显式指定 UTF-8，所有字段先 strip 去除制表符与首尾空白。
"""
from __future__ import annotations

import os
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Dict, Iterable, List, Optional, Set, Tuple

import pandas as pd

# ---------------------------------------------------------------- 表头候选词
EMP_ID_KEYS = ["员工ID", "Ihr新编号", "ihr编号", "IHR编号", "IHR账号", "工号", "编号"]
NAME_KEYS = ["姓名", "申请人", "员工姓名"]
BRANCH_KEYS = ["分公司", "所属班组", "部门", "所属组织", "申请部门", "申请单位"]
PUNCH_DATE_KEYS = ["日期", "考勤日期", "打卡日期"]
PUNCH_TIME_KEYS = ["打卡时间", "签到时间", "考勤开始时间"]
STATUS_KEYS = ["本次状态", "状态", "考勤状态", "打卡状态"]
START_KEYS = ["开始日期", "起始日期", "开始时间"]
END_KEYS = ["结束日期", "终止日期", "结束时间"]
RANGE_KEYS = ["请假时间", "出差时间", "时间段", "起止时间"]

# 明确判为缺卡的状态关键字
MISS_KEYWORDS = ("缺勤", "迟到", "缺卡", "未签到", "旷工")

# 区间字符串：2026-08-24-上午--2026-08-25-下午 或 2026-08-24-上午---2026-08-28-下午
HALF_DAY_RE = re.compile(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})\s*[-\s]*(上午|下午|AM|PM)")
DATE_RE = re.compile(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})")


class ValidationError(ValueError):
    """输入文件缺失、为空或格式不正确时抛出，供 GUI/Web 友好提示。"""


def _clean(v) -> str:
    """统一清理：去制表符、换行和首尾空白。"""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    try:
        if pd.isna(v):
            return ""
    except (TypeError, ValueError):
        pass
    return str(v).replace("\t", "").replace("\r", "").replace("\n", "").strip()


def _find_col(columns: Iterable[str], candidates: Iterable[str]) -> Optional[str]:
    """在列名中按候选词精确匹配，再退化为包含匹配。"""
    cols = [str(c).strip() for c in columns]
    for cand in candidates:
        for c in cols:
            if c == cand:
                return c
    for cand in candidates:
        for c in cols:
            if cand in c:
                return c
    return None


def _read_table(path: str, label: str) -> pd.DataFrame:
    """读取 Excel 或 CSV，自动选择含数据最多的 Sheet。"""
    if not path or not os.path.isfile(path):
        raise ValidationError(f"{label}文件不存在：{path}")
    if os.path.getsize(path) == 0:
        raise ValidationError(f"{label}文件为空：{path}")
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext in (".xls", ".xlsx", ".xlsm"):
            xl = pd.ExcelFile(path)
            if not xl.sheet_names:
                raise ValidationError(f"{label}工作簿无有效 Sheet")
            # 请假表第一个 Sheet 用 OA 账号，第二个 Sheet 用 IHR 账号；全部读取后合并
            frames = []
            for sh in xl.sheet_names:
                df = pd.read_excel(path, sheet_name=sh, dtype=str)
                if not df.empty and len(df.columns) >= 2:
                    frames.append(df)
            if not frames:
                raise ValidationError(f"{label}未读到有效数据行")
            return pd.concat(frames, ignore_index=True) if len(frames) > 1 else frames[0]
        if ext == ".csv":
            for enc in ("utf-8-sig", "gbk", "utf-8"):
                try:
                    return pd.read_csv(path, dtype=str, encoding=enc)
                except UnicodeDecodeError:
                    continue
            raise ValidationError(f"{label}CSV 编码无法识别")
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError(f"{label}格式错误或无法解析：{exc}") from exc
    raise ValidationError(f"{label}不支持的文件类型：{ext}")


def _parse_date(s: str) -> Optional[date]:
    """容错解析 YYYY-MM-DD / YYYY/M/D / Excel 日期序列。"""
    s = _clean(s)
    if not s:
        return None
    m = DATE_RE.search(s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    try:
        return pd.to_datetime(s).date()
    except Exception:
        return None


def _half_of_time(t: str) -> Optional[str]:
    """按打卡时刻归上午/下午：12:00 之前为上午，12:00 及之后为下午。"""
    t = _clean(t)
    m = re.search(r"(\d{1,2}):(\d{2})", t)
    if not m:
        return None
    hour = int(m.group(1))
    if 0 <= hour <= 23:
        return "AM" if hour < 12 else "PM"
    return None


def _expand_range(text: str) -> Set[Tuple[date, str]]:
    """
    把请/出差时间段展开为 (日期, 半天) 集合。
    支持：
      - 2026-08-24-上午--2026-08-25-下午（含首尾半天）
      - 2026-08-24-上午---2026-08-28-下午（三个连字符）
      - 仅出现单个「上午/下午」的半天假
    """
    result: Set[Tuple[date, str]] = set()
    text = _clean(text)
    if not text:
        return result
    marks = []
    for m in HALF_DAY_RE.finditer(text):
        d = _parse_date(f"{m.group(1)}-{m.group(2)}-{m.group(3)}")
        half = "AM" if m.group(4).lower() in ("上午", "am") else "PM"
        if d:
            marks.append((d, half))
    if not marks:
        return result
    if len(marks) == 1:
        result.add(marks[0])
        return result
    # 区间按自然日从起点半天推进到终点半天（含端点）
    (start_d, start_h), (end_d, end_h) = marks[0], marks[-1]
    if end_d < start_d:
        return result
    cur_d, cur_h = start_d, start_h
    guard = 0
    while (cur_d, cur_h) <= (end_d, end_h) and guard < 400:
        result.add((cur_d, cur_h))
        guard += 1
        if cur_h == "AM":
            cur_h = "PM"
        else:
            cur_d += timedelta(days=1)
            cur_h = "AM"
    return result


# 同一分公司的不同导出别名统一归一化，避免「内黄」与「内黄分公司」被拆成两组
BRANCH_ALIASES = {
    "内黄分公司": "内黄",
    "铁西网格": "铁西",
    "内黄县": "内黄",
    "安阳县分公司": "安阳县",
    "滑县分公司": "滑县",
    "林州分公司": "林州",
    "汤阴分公司": "汤阴",
    "东区分公司": "东区",
}


def _branch_of(raw: str) -> str:
    """从组织路径中取末级并归一化分公司别名。"""
    s = _clean(raw)
    if not s:
        return ""
    parts = [p.strip() for p in re.split(r"[/\\]", s) if p.strip()]
    name = parts[-1] if parts else s
    return BRANCH_ALIASES.get(name, name)


def _build_exemption(paths: List[str], label: str) -> Set[Tuple[str, str]]:
    """解析请假/出差文件，返回 (员工ID, 'YYYY-MM-DD|AM/PM') 豁免集合。"""
    exemption: Set[Tuple[str, str]] = set()
    for p in paths:
        df = _read_table(p, label)
        id_col = _find_col(df.columns, EMP_ID_KEYS)
        range_col = _find_col(df.columns, RANGE_KEYS)
        start_col = _find_col(df.columns, START_KEYS)
        end_col = _find_col(df.columns, END_KEYS)
        status_col = _find_col(df.columns, STATUS_KEYS)
        if not id_col:
            continue
        for _, row in df.iterrows():
            emp_id = _clean(row.get(id_col))
            if not emp_id:
                continue
            # 已驳回/已撤销的申请不豁免
            status = _clean(row.get(status_col)) if status_col else ""
            if any(k in status for k in ("驳回", "撤销", "作废", "拒绝")):
                continue
            slots: Set[Tuple[date, str]] = set()
            if range_col:
                slots |= _expand_range(_clean(row.get(range_col)))
            if start_col and end_col:
                sd = _parse_date(_clean(row.get(start_col)))
                ed = _parse_date(_clean(row.get(end_col)))
                if sd and ed and ed >= sd:
                    d = sd
                    while d <= ed:
                        slots.add((d, "AM"))
                        slots.add((d, "PM"))
                        d += timedelta(days=1)
            for d, half in slots:
                exemption.add((emp_id, f"{d.isoformat()}|{half}"))
    return exemption


def process_attendance(
    emp_file: str,
    punch_file: str,
    leave_file: str,
    trip_file: str,
    output_dir: str,
) -> Dict[str, object]:
    """
    主入口：读取四个文件 → 判定缺卡 → 按分公司拆分输出 Excel。
    返回汇总信息（含结果 DataFrame、各分公司文件列表、统计字典）。
    """
    emp_df = _read_table(emp_file, "全员数据")
    punch_df = _read_table(punch_file, "打卡数据")

    # ---------- 1. 全员明细：员工ID -> 分公司
    emp_id_col = _find_col(emp_df.columns, EMP_ID_KEYS)
    emp_branch_col = _find_col(emp_df.columns, BRANCH_KEYS)
    if not emp_id_col:
        raise ValidationError("全员数据缺少员工ID列（如 员工ID / Ihr新编号 / IHR编号）")
    emp_branch: Dict[str, str] = {}
    for _, row in emp_df.iterrows():
        eid = _clean(row.get(emp_id_col))
        if not eid:
            continue
        br = _branch_of(row.get(emp_branch_col)) if emp_branch_col else ""
        if br:
            emp_branch[eid] = br

    # ---------- 2. 打卡明细：确定日期、员工、半天、状态、分公司
    p_id_col = _find_col(punch_df.columns, EMP_ID_KEYS)
    p_date_col = _find_col(punch_df.columns, PUNCH_DATE_KEYS)
    p_time_col = _find_col(punch_df.columns, PUNCH_TIME_KEYS)
    p_status_col = _find_col(punch_df.columns, STATUS_KEYS)
    p_branch_col = _find_col(punch_df.columns, BRANCH_KEYS)
    if not p_id_col or not p_date_col:
        raise ValidationError("打卡数据缺少员工ID或日期列（如 ihr编号 / 考勤日期）")

    dates: Set[date] = set()
    emp_ids: Set[str] = set(emp_branch.keys())
    # key = (员工ID, 日期, 半天) -> {'status': set, 'branch': str}
    punch_map: Dict[Tuple[str, date, str], Dict[str, object]] = defaultdict(
        lambda: {"status": set(), "branch": ""}
    )
    for _, row in punch_df.iterrows():
        eid = _clean(row.get(p_id_col))
        d = _parse_date(row.get(p_date_col))
        if not eid or not d:
            continue
        dates.add(d)
        emp_ids.add(eid)

        # 归属半天：优先用考勤开始时间（真实导出表 05:00 / 18:00），其次打卡时刻
        half = None
        if p_time_col:
            raw_time = _clean(row.get(p_time_col))
            m = re.search(r"(\d{1,2}):(\d{2})", raw_time)
            if m and 0 <= int(m.group(1)) <= 23:
                half = "AM" if int(m.group(1)) < 12 else "PM"
        if half is None:
            half = _half_of_time(row.get(p_time_col))
        if half is None:
            continue

        status = _clean(row.get(p_status_col)) if p_status_col else ""
        br = _branch_of(row.get(p_branch_col)) if p_branch_col else ""
        slot = punch_map[(eid, d, half)]
        if status:
            slot["status"].add(status)
        if br:
            slot["branch"] = br

    if not dates:
        raise ValidationError("打卡数据中没有可识别的有效日期")

    # ---------- 3. 请假 / 出差豁免集合
    exemption = _build_exemption([leave_file] if leave_file else [], "请假数据")
    exemption |= _build_exemption([trip_file] if trip_file else [], "出差数据")

    # ---------- 4. 按 员工 × 日期 × 上下午 判定缺卡
    rows: List[Dict[str, object]] = []
    sorted_dates = sorted(dates)
    for eid in sorted(emp_ids):
        # 员工所属分公司：全员明细是主数据，优先采用其「分公司/部门」；
        # 打卡表的「所属班组」表示办公地点/网格，仅用于全员表缺漏时的兜底。
        emp_branches = [
            v["branch"]
            for (k_eid, _, _), v in punch_map.items()
            if k_eid == eid and v["branch"]
        ]
        branch = emp_branch.get(eid) or (emp_branches[0] if emp_branches else "未分配")
        for d in sorted_dates:
            dstr = d.isoformat()
            am_miss = _is_missing(punch_map.get((eid, d, "AM")), eid, dstr, "AM", exemption)
            pm_miss = _is_missing(punch_map.get((eid, d, "PM")), eid, dstr, "PM", exemption)
            rows.append({
                "分公司": branch,
                "员工ID": eid,
                "日期": dstr,
                "上午是否缺卡": "是" if am_miss else "否",
                "下午是否缺卡": "是" if pm_miss else "否",
            })

    result = pd.DataFrame(rows, columns=["分公司", "员工ID", "日期", "上午是否缺卡", "下午是否缺卡"])
    result = result.sort_values(["分公司", "员工ID", "日期"]).reset_index(drop=True)

    # ---------- 5. 按分公司拆分输出 Excel
    os.makedirs(output_dir, exist_ok=True)
    files: List[str] = []
    summary_rows = []
    for br, group in result.groupby("分公司", sort=True):
        safe = re.sub(r'[\\/:*?"<>|]', "_", str(br))
        out = os.path.join(output_dir, f"缺卡明细_{safe}.xlsx")
        group.to_excel(out, index=False, sheet_name="缺卡明细")
        files.append(out)
        summary_rows.append({
            "分公司": br,
            "员工数": group["员工ID"].nunique(),
            "记录数": len(group),
            "上午缺卡数": int((group["上午是否缺卡"] == "是").sum()),
            "下午缺卡数": int((group["下午是否缺卡"] == "是").sum()),
            "缺卡人天合计": int(
                ((group["上午是否缺卡"] == "是") | (group["下午是否缺卡"] == "是")).sum()
            ),
        })
    summary = pd.DataFrame(summary_rows)
    summary_file = os.path.join(output_dir, "缺卡汇总_按分公司.xlsx")
    with pd.ExcelWriter(summary_file, engine="openpyxl") as writer:
        summary.to_excel(writer, index=False, sheet_name="分公司汇总")
        for br, group in result.groupby("分公司", sort=True):
            safe = re.sub(r'[\\/:*?"<>|]', "_", str(br))[:31]
            group.to_excel(writer, index=False, sheet_name=safe)

    return {
        "data": result,
        "summary": summary,
        "files": files,
        "summary_file": summary_file,
        "total_rows": len(result),
        "am_missing": int((result["上午是否缺卡"] == "是").sum()),
        "pm_missing": int((result["下午是否缺卡"] == "是").sum()),
        "branch_count": len(files),
        "exemption_count": len(exemption),
    }


def _is_missing(
    slot: Optional[Dict[str, object]],
    eid: str,
    dstr: str,
    half: str,
    exemption: Set[Tuple[str, str]],
) -> bool:
    """单个半天的缺卡判定：豁免优先，再看有无记录及状态。"""
    if (eid, f"{dstr}|{half}") in exemption:
        return False
    if slot is None or not slot["status"]:
        return True
    statuses = slot["status"]
    # 规则：记录内直接为缺勤、迟到即判缺卡；无正常出勤记录也判缺卡
    if any(any(k in str(s) for k in MISS_KEYWORDS) for s in statuses):
        return True
    if not any("正常" in str(s) or "出勤" in str(s) for s in statuses):
        return True
    return False


if __name__ == "__main__":
    import sys
    base = r"D:\WorkBuddy_Temp\2026-12-25_exam\人力考勤系统数据"
    out = r"D:\ContestSubmit\Q1\输出"
    r = process_attendance(
        os.path.join(base, "全员明细.xlsx"),
        os.path.join(base, "24号打卡原始数据.xlsx"),
        os.path.join(base, "down_请假申请单.xlsx"),
        os.path.join(base, "down_出差申请单.xlsx"),
        out,
    )
    print("判定行数:", r["total_rows"], "分公司数:", r["branch_count"])
    print("上午缺卡:", r["am_missing"], "下午缺卡:", r["pm_missing"], "豁免半天数:", r["exemption_count"])
    print(r["summary"].to_string(index=False))
