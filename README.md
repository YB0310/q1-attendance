# Q1 打卡信息处理系统（数智AI开发技能比武）

一套核心算法覆盖全部五个得分点：基础代码、Windows exe、Web 可视化、Flask + MySQL 系统、Gitee 规范交付。

## 目录结构
```
代码/
├─ 桌面/  attendance_core.py（核心算法）+ attendance_gui.py（GUI）+ build.bat（打包 exe）
├─ Web/   static/index.html + app.js + style.css + echarts.min.js（离线图表库）
└─ 后端/  app.py（Flask 接口）+ db.py（MySQL 访问）+ core.py + sql/init.sql + 样例数据/
```

## 核心规则
1. 上午/下午缺卡：对应半天无打卡记录，或记录状态为「缺勤/迟到」；
2. 豁免：请假/出差时间段内的「日期+半天」不判缺卡（支持跨天半天粒度）；
3. 按全员明细的分公司/部门归类，拆分为多个 Excel + 一份多 Sheet 汇总；
4. 自适应表头：既支持题目标准列结构，也兼容实际导出的 IHR/组织/时段格式。

## 快速开始
- 桌面 exe：`cd 代码\桌面 && build.bat`，双击 `dist\AttendanceTool.exe`；
- Web / Flask 系统：`cd 代码\后端 && pip install -r requirements.txt && python app.py`，
  浏览器打开 `http://127.0.0.1:5000`，拖入 4 个文件即可；
- MySQL：`mysql -uroot -p < 代码\后端\sql\init.sql`（未启动时自动降级内存模式）。

面向实际操作与评审演示的完整步骤见 `系统使用说明.md`；**Gitee 交付过程、完整 commit 演进、分支策略、脱敏策略与评分标准逐项自评见 `Gitee交付与提交过程说明.md`**；环境启动细则见 `启动说明.md`、`代码\后端\启动说明.md`。

## 数据安全
本仓库仅含 `代码\后端\样例数据\` 中的脱敏样例，不含任何原始业务数据或计算结果。
