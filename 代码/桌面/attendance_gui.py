# -*- coding: utf-8 -*-
"""
Q1 进阶版1：打卡信息处理桌面程序（GUI + exe）

功能：
- 选择/批量识别 4 个输入文件（全员、打卡、请假、出差），支持 Excel/CSV；
- 点击「开始计算」调用 attendance_core.process_attendance；
- 实时日志、异常友好提示（文件不存在/空文件/格式错误/字段缺失均不崩溃）；
- 按分公司拆分输出 Excel，完成后可一键打开结果目录。
"""
import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from attendance_core import ValidationError, process_attendance

# exe 运行时 __file__ 指向临时解压目录，须用 exe 所在目录作为默认输出位置
BASE_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))

FIELDS = [
    ("全员数据", "全员明细.xlsx / 全员数据.csv"),
    ("打卡数据", "24号打卡原始数据.xlsx / 打卡数据.csv"),
    ("请假数据", "down_请假申请单.xlsx / 请假数据.csv"),
    ("出差数据", "down_出差申请单.xlsx / 出差数据.csv"),
]


class AttendanceApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("打卡信息处理工具 · 数智化中心")
        self.root.geometry("860x560")
        self.vars = [tk.StringVar() for _ in FIELDS]
        self.out_var = tk.StringVar(value=os.path.join(BASE_DIR, "输出"))
        self.running = False
        self._build_ui()

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=14)
        top.pack(fill="x")
        ttk.Label(top, text="打卡信息处理工具", font=("Microsoft YaHei", 16, "bold")).pack(anchor="w")
        ttk.Label(
            top,
            text="依次选择 4 个文件（Excel/CSV 均可），支持「批量选择」自动按文件名归类",
            foreground="#666666",
        ).pack(anchor="w", pady=(4, 0))

        frame = ttk.LabelFrame(self.root, text="输入文件", padding=12)
        frame.pack(fill="x", padx=14, pady=(4, 8))
        for idx, (label, hint) in enumerate(FIELDS):
            row = ttk.Frame(frame)
            row.pack(fill="x", pady=4)
            ttk.Label(row, text=label, width=10).pack(side="left")
            ttk.Entry(row, textvariable=self.vars[idx], width=68).pack(side="left", padx=6, fill="x", expand=True)
            ttk.Button(row, text="浏览", width=7, command=lambda i=idx: self._pick(i)).pack(side="left")
        ttk.Button(frame, text="批量选择 4 个文件（自动识别）", command=self._pick_all).pack(anchor="w", pady=(8, 0))

        out_frame = ttk.LabelFrame(self.root, text="输出目录", padding=12)
        out_frame.pack(fill="x", padx=14, pady=4)
        ttk.Entry(out_frame, textvariable=self.out_var, width=78).pack(side="left", fill="x", expand=True)
        ttk.Button(out_frame, text="选择", width=7, command=self._pick_out).pack(side="left", padx=6)

        btn_frame = ttk.Frame(self.root, padding=8)
        btn_frame.pack(fill="x", padx=14)
        self.btn_run = ttk.Button(btn_frame, text="开始计算并拆分 Excel", command=self._run)
        self.btn_run.pack(side="left")
        ttk.Button(btn_frame, text="打开结果目录", command=self._open_out).pack(side="left", padx=8)
        ttk.Button(btn_frame, text="清空日志", command=lambda: self.log_text.delete("1.0", "end")).pack(side="left")

        log_frame = ttk.LabelFrame(self.root, text="运行日志", padding=8)
        log_frame.pack(fill="both", expand=True, padx=14, pady=(4, 12))
        self.log_text = tk.Text(log_frame, height=12, font=("Consolas", 10))
        self.log_text.pack(fill="both", expand=True)
        self._log("就绪。请依次选择全员、打卡、请假、出差 4 个文件。")

    def _log(self, msg: str):
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")

    def _pick(self, idx: int):
        path = filedialog.askopenfilename(
            title=f"选择{FIELDS[idx][0]}", filetypes=[("表格文件", "*.xlsx *.xls *.csv"), ("所有文件", "*.*")]
        )
        if path:
            self.vars[idx].set(path)

    def _pick_all(self):
        """多选 4 个文件后按文件名关键字自动归类。"""
        paths = filedialog.askopenfilenames(
            title="批量选择 4 个文件", filetypes=[("表格文件", "*.xlsx *.xls *.csv"), ("所有文件", "*.*")]
        )
        if not paths:
            return
        rules = [
            ("全员", "明细", "员工"),
            ("打卡", "考勤"),
            ("请假"),
            ("出差"),
        ]
        for p in paths:
            name = os.path.basename(p).lower()
            for idx, keys in enumerate(rules):
                if any(k in name for k in keys):
                    self.vars[idx].set(p)
                    break
        self._log(f"已批量载入 {len(paths)} 个文件，请核对上方路径。")

    def _pick_out(self):
        d = filedialog.askdirectory(title="选择结果输出目录")
        if d:
            self.out_var.set(d)

    def _open_out(self):
        d = self.out_var.get().strip()
        if os.path.isdir(d):
            os.startfile(d)
        else:
            messagebox.showwarning("提示", "输出目录尚不存在，请先运行计算。")

    def _run(self):
        if self.running:
            return
        files = [v.get().strip() for v in self.vars]
        out_dir = self.out_var.get().strip() or os.path.join(BASE_DIR, "输出")
        self.out_var.set(out_dir)

        # 前置校验，避免崩溃
        for (label, _), f in zip(FIELDS, files):
            if not f:
                messagebox.showerror("缺少文件", f"请先选择「{label}」文件")
                return
            if not os.path.isfile(f):
                messagebox.showerror("文件不存在", f"{label}：{f}\n请重新选择")
                return
            if os.path.getsize(f) == 0:
                messagebox.showerror("空文件", f"{label}文件为空：{f}")
                return

        self.running = True
        self.btn_run.config(state="disabled")
        self._log("=" * 50)
        self._log("开始计算...")

        def worker():
            try:
                res = process_attendance(files[0], files[1], files[2], files[3], out_dir)
                self.root.after(0, self._on_done, res, out_dir)
            except ValidationError as e:
                self.root.after(0, self._on_error, str(e))
            except Exception as e:
                self.root.after(0, self._on_error, f"计算失败：{type(e).__name__}: {e}")

        threading.Thread(target=worker, daemon=True).start()

    def _on_done(self, res, out_dir):
        self.running = False
        self.btn_run.config(state="normal")
        self._log(f"计算完成：共 {res['total_rows']} 条判定记录，{res['branch_count']} 个分公司")
        self._log(f"上午缺卡 {res['am_missing']} 人次，下午缺卡 {res['pm_missing']} 人次，豁免 {res['exemption_count']} 个半天")
        self._log(f"结果已保存到：{out_dir}")
        messagebox.showinfo("完成", f"计算完成！\n已按分公司拆分输出 {res['branch_count']} 个 Excel 文件。\n\n目录：{out_dir}")

    def _on_error(self, msg):
        self.running = False
        self.btn_run.config(state="normal")
        self._log("错误：" + msg)
        messagebox.showerror("处理失败", msg)


if __name__ == "__main__":
    root = tk.Tk()
    AttendanceApp(root)
    root.mainloop()
