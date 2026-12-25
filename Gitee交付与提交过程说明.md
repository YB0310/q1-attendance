# Q1 打卡信息处理系统 · Gitee 代码交付与提交过程说明

> 对应考题「**三、Gitee 代码交付与提交过程（40 分）**」；本文件按评分标准逐项给出可核查证据。
> 生成时间：2026-12-25 18:15

---

## 一、仓库信息

| 项 | 内容 |
|---|---|
| 托管平台 | **Gitee（码云）** |
| 仓库地址 | `https://gitee.com/yang-bin99/q1-attendance` |
| 可读方式 | **公开只读**，匿名 `git ls-remote https://gitee.com/yang-bin99/q1-attendance.git HEAD` 返回 master HEAD（2026-12-25 实测无需账号），可对外只读共享 |
| 同步镜像 | `https://github.com/YB0310/q1-attendance`（`origin` 配置双 `pushurl`，一次 `git push origin` 同时推 Gitee + GitHub） |
| 主分支 | `master`（稳定交付，标签均打在此分支） |
| 迭代分支 | `dev`（简要分支示例） |
| 已跟踪文件 | 43 个（源码、文档、脱敏样例、离线图表库），无二进制安装包 |

## 二、分支策略（个人项目，简要分支示例）

```
831225e ─ 8e9c645 ─┬─ b1dca28 ─ 0ab85f7   (dev：创建迭代分支并完成 Web/Flask 功能)
                    └─ d45fcd7 (merge 回 master) ─ 053e84e ─ … ─ e50b100 (master)
```

- `b1dca28 chore: 创建dev分支用于迭代示例` —— 从主干切出迭代分支；
- `0ab85f7 feat: 完成Web可视化与Flask+MySQL系统(进阶2/3)` —— 在 dev 上完成；
- `d45fcd7 merge: 合并dev分支完整功能` —— 合回 master；
- 之后所有修复与文档提交在 master 上线性推进，形成清晰可追溯的线性历史；
- 未引入复杂 GitFlow，符合"因个人项目，简要分支示例即可"；Gitee 与 GitHub 的 `master` / `dev` 指向完全一致。

## 三、完整 commit 演进（12 次有序提交，按时间先后）

| # | 时间 | commit | 提交说明 | 对应能力 / 得分点 |
|---|---|---|---|---|
| 1 | 12-25 09:29 | `831225e` | `docs: 初始化项目说明、接口文档与脱敏样例` | 仓库规范、.gitignore、README、脱敏样例 |
| 2 | 12-25 09:29 | `8e9c645` | `feat: 实现缺卡判定核心算法与桌面GUI(进阶1)` | 基础算法 + Windows 桌面工具 |
| 3 | 12-25 09:29 | `b1dca28` | `chore: 创建dev分支用于迭代示例` | 分支策略 |
| 4 | 12-25 09:29 | `0ab85f7` | `feat: 完成Web可视化与Flask+MySQL系统(进阶2/3)` | Web 可视化 + 后端系统 |
| 5 | 12-25 09:29 | `d45fcd7` | `merge: 合并dev分支完整功能` | 分支合并 |
| 6 | 12-25 09:31 | `053e84e` | `docs: 补充完整思路说明与运行说明` | 说明清晰 |
| 7 | 12-25 10:29 | `153801f` | `feat: 四端加量 - uni-app 小程序/H5/Android 源码与 pywebview 桌面壳` | 四端同构 |
| 8 | 12-25 11:04 | `a3941b4` | `chore: 忽略二进制 APK，避免入库` | **安全意识**（二进制不入库） |
| 9 | 12-25 13:07 | `6f2dbc6` | `fix(app): APP platform uses LAN IP instead of 127.0.0.1` | 修复留痕 |
| 10 | 12-25 13:46 | `82eacc9` | `docs: add system user guide for Q1 attendance system` | 系统使用说明 |
| 11 | 12-25 17:07 | `e50b100` | `release: v1.0.0 最终交付版`（含中文版本备注正文） | 版本演进 |
| 12 | 本次 | 见 `git log -1` | `chore(delivery): harden .gitignore and add Gitee delivery process doc (v1.0.1)` | **交付规范与数据安全补齐** |

> 提交说明统一采用 `docs / feat / fix / chore / merge / release` 前缀的规范化写法，中文简述功能与对应得分点；`release` 提交附多段中文版本备注。可用 `git log --reverse --pretty=format:'%h %ad %s' --date=iso` 完整复核。

## 四、版本演进

| 版本 | 标签对象 | 指向 | 备注 |
|---|---|---|---|
| `v1.0.0` | 附注标签（annotated，多段中文备注） | `e50b100` | 考题对应关系、五个得分点、四端加量、已知遗留 |
| `v1.0.1` | 附注标签（多段中文备注） | 本次提交 | 交付规范完善：强化 .gitignore、新增交付过程说明与逐项自评 |

- `版本说明.md` 记录版本号、发布日期、分支、双仓地址、本版内容、相对上一版变更、运行要点与已知遗留；
- `release` 提交与 `v1.0.0` 标签构成"最终交付版"的版本节点，评审可直接 `git show v1.0.0` 查看备注。

## 五、仓库规范文件清单

| 文件 | 作用 |
|---|---|
| `.gitignore` | 原始数据、计算结果、打包产物、编译产物、二进制与媒体排除规则 |
| `README.md` | 项目概述、核心能力、目录树、快速开始、数据安全声明 |
| `启动说明.md` / `运行说明.md` | 环境、依赖、启动与验证步骤 |
| `思路说明.md` | 判定口径、算法设计与实现思路 |
| `接口说明.md` | 6 个 HTTP 接口的入参/出参约定 |
| `系统使用说明.md` | 面向操作者与评审演示的四端完整操作指南 |
| `版本说明.md` | 版本内容、变更、运行要点、已知遗留 |
| `代码/后端/sql/init.sql` | **数据库初始化脚本**（建表 + 演示数据） |
| `代码/后端/样例数据/样例_*.xlsx` | **脱敏样例**（4 份，见下节） |
| `代码/Web/static/echarts.min.js` | 离线图表库（无 CDN 依赖） |

## 六、数据安全与脱敏策略

### `.gitignore` 关键规则

```
输出/                          # 计算结果（22 份按分公司拆分 Excel）严禁入库
代码/后端/exports/             # 导出目录
*.xlsx *.xls *.csv            # 原始业务数据一律排除
!代码/后端/样例数据/*.xlsx     # 例外：仅放行脱敏样例
代码/桌面/dist|build/  *.spec  __pycache__/
代码/小程序/**/unpackage|node_modules/
代码/APP/*.apk  *.wmv *.mp4 *.zip *.7z *.docx *.pdf *.exe *.jar *.apk
```

### 脱敏样例内容（4 份，均已核对）

| 文件 | 脱敏处理 |
|---|---|
| `样例_24号打卡原始数据.xlsx` | 16 行，`DEMO_XXXXXXXX` 虚构编号，无真实人员信息 |
| `样例_down_出差申请单.xlsx` | 同上，虚构编号与演示地点 |
| `样例_down_请假申请单.xlsx` | 同上，虚构编号 |
| `样例_全员明细.xlsx` | 同上，仅保留部门/用工字典 |

- 组织名（安阳分公司、滑县等）为公开单位名字典，非个人隐私数据；所有人员标识均为 `DEMO_` 前缀的虚构值；
- 竞赛原始考勤 Excel、拆分输出、APK 安装包、录屏等**均未入库**；
- 仓库**仅含脱敏样例与演示账号，不含原始业务数据**，符合"严禁将原始数据公开或入库"。

## 七、对外只读共享与评审自查

```bash
# 匿名只读（无需账号）
git ls-remote https://gitee.com/yang-bin99/q1-attendance.git HEAD
git clone https://gitee.com/yang-bin99/q1-attendance.git

# 复核提交过程与版本演进
git log --reverse --date=iso --pretty=format:'%h %ad %s'
git show v1.0.0                 # 查看版本备注
git branch -a                   # master / dev
git tag -l

# 复核仓库规范与脱敏
cat .gitignore
git ls-files | grep -iE '\.(xlsx|apk|wmv|zip|jar)$'   # 应仅剩 4 份 样例_*.xlsx
```

## 八、评分标准逐项自评（40 分档）

| 优秀档要求 | 落地证据 | 结论 |
|---|---|---|
| 完整 commit 演进（含提交说明与版本演进） | 12 次有序提交、规范化前缀与中文说明、`release` 提交 + `v1.0.0`/`v1.0.1` 附注标签 + `版本说明.md` | ✅ |
| 分支策略合理 | `master` 稳定 / `dev` 迭代，含创建、开发、合并三次留痕，双平台一致 | ✅ |
| 含 `.gitignore` 与脱敏样例 | `.gitignore` 覆盖原始数据/结果/产物/二进制，4 份 `DEMO_` 虚构编号样例 | ✅ |
| 仓库结构规范 | README、启动/运行/思路/接口/使用/版本说明、`sql/init.sql`、分层源码目录齐全 | ✅ |
| 可对外只读共享 | Gitee 公开只读，匿名可 clone，无原始数据外泄 | ✅ |
| 安全意识到位 | 原始 xlsx/csv、输出目录、APK、编译产物、媒体与压缩包全部排除；`a3941b4` 专门提交忽略规则 | ✅ |
