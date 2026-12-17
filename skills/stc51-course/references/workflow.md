# 工作流与状态文件

## 1. 学生工作区

```
<workspace>/
├─ course-progress.stc51-course.json      # 唯一状态源（教练写，学生只读）
├─ board.h                   # 从技能 assets 复制，按原理图改
├─ L01_blink/                # 每级一个目录
│  ├─ main.c
│  └─ README.md              # 学生写：现象、接线、问题、结论
├─ L02_marquee/
│  ...
├─ evidence/                 # 视频、串口日志、照片、接线图
│  ├─ L01_demo.mp4
│  └─ L05_uart.log
└─ reports/
   ├─ 课程学习报告.md
   └─ 班级学情汇总.csv       # 教师用
```

约定：**代码按级归档**，不覆盖旧版本（同一级多版用 `main_v2.c`），便于复盘与反作弊比对。

---

## 2. 状态文件 `course-progress.stc51-course.json`

```json
{
  "schema": 1,
  "course": "STC89C52RC 单片机技术与应用",
  "student": { "name": "", "class": "", "student_id": "" },
  "board": { "model": "", "verified": false, "verified_by": "", "date": "" },
  "diagnostic": {
    "score": 0, "max": 12, "tags": [], "start_level": 1, "done": false, "at": ""
  },
  "current_level": 1,
  "levels": {
    "1": {
      "state": "locked",
      "knowledge": { "attempts": 0, "best": 0, "passed": false, "last_errors": [] },
      "lab": { "attempts": 0, "best": 0, "passed": false, "fail_types": [], "evidence": [] },
      "passed_at": ""
    }
  },
  "history": [ { "at": "", "level": 1, "event": "knowledge_gate", "score": 80, "note": "" } ],
  "minutes_spent": 0,
  "updated_at": ""
}
```

`levels` 初始只有 `"1"`，通过后由脚本创建下一级（`progress.py unlock`）。

**level.state 取值**：`locked` → `knowledge`（学习中）→ `knowledge_gate` → `lab` → `lab_gate` → `passed`

### 字段规则

- `knowledge.best`：知识卷历史最高分；`attempts` 每次考试 +1。
- `lab.fail_types`：按 `assessment.md` 的分类记，用于个性化补练。
- `lab.evidence`：证据文件相对路径数组，必须能在工作区找到。
- `history`：只追加不修改，用于生成学习报告。
- **禁止**手工把 `passed` 改成 `true` —— 教练每次都要核对 `scripts/grade.py` 的输出与证据。

---

## 3. 学生说什么 → 教练做什么

| 学生说 | 教练动作 |
|---|---|
| 开始学习 / 继续 | 读状态文件：无档案→建档案并入学诊断；有档案→从 `current_level` 恢复 |
| 我想学第 N 级 | 校验前置：N 必须 ≤ 当前可学级；跳级需走"跳级测试" |
| 讲讲第 N 级 | 只讲知识目标与知识点，**不出实训答案** |
| 考我 / 知识过关 | 出 5 题（换题），逐题判分，≥80 才 `knowledge_gate` 通过 |
| 我要做实训 | 校验知识已过；给出任务书 + 引脚 + 评分点；**不给代码** |
| 提交 / 帮我检查 | 运行 `grade.py`，给机器分与问题清单；再人工复核证据与追问 |
| 我卡住了 | 按三级提示：概念提示 → 定位提示 → 最小示例（不给完整答案） |
| 看进度 | `progress.py resume` 打印交接卡（级别、两关分数、卡点、下一步） |
| 导出学习报告 / 生成一页纸报告 / 打印报告 | `progress.py export --format docx`，输出 `reports/<姓名>_学习报告.docx`；要 PDF 就 `--format pdf` |
| 结课报告 | `progress.py report --student`（Markdown）+ `progress.py export --format docx`（一页纸） |
| 教师：导出全班 | `progress.py export --all <dir> --outdir <dir>` |
| 换板子 | 改 `board.h` + 更新 `board` 字段 + 重跑 L1 自检 |

---

## 4. 每级执行的固定顺序（不可乱）

1. 读取状态，确认 `state=knowledge`。
2. 呈现本级的**知识目标 / 能力目标 / 素质目标**（来自 curriculum.md）。
3. 讲解 + 追问（至少问 1 个"为什么"）。
4. 知识过关：5 题，判分，写回 `knowledge`；<80 → 回到第 3 步。
5. 通过后进入 `lab`：给任务书、引脚表、评分点、证据要求。
6. 学生动手；教练只答疑，不代写。
7. 学生提交：运行 `grade.py --level N --src ...`；检查证据；追问 2~3 个问题。
8. 计算实训分（机器 20+30，证据 30，规范 20），≥80 且证据合格 → `lab_gate` 通过。
9. 写回 `lab`，`current_level += 1`，创建下一级条目，给"本级复盘 + 下一级预告"。
10. 全部 10 级通过 → 生成课程报告，进入"结课答辩"清单。

---

## 5. 中断、分段与交接

一门课要跨 20+ 个会话，进度**只认档案文件**，不认聊天记录。

| 时机 | 命令 | 说明 |
|---|---|---|
| 每个新会话开场 | `progress.py resume` | 输出交接卡；没有档案则先 `init` + 诊断 |
| 只取当前级内容 | `level.py N --brief` | 约 800 字；需要题库再 `level.py N` |
| 会话结束/上下文将满 | `progress.py checkpoint --summary "..." --next "..." --minutes 45` | 写 `last_session` 与 `reports/上次会话.md` |
| 隔天回来 | `resume` | 交接卡里直接有"上次做到哪、下次从哪开始" |
| 中断 ≥7 天 | `resume` + 3 题唤醒小测 | 小测不计正式成绩，记入 `history` |

`checkpoint` 的 `summary` 要写"可验证的事实"（做到哪一步、什么通过了、卡在哪），
不要写"学习了第 5 级"这种没法接续的话。

教师在 `sessions[]` 里能看到每次的 `at / level / summary / minutes`，用于还原学习轨迹。

---

## 6. 教师侧操作

| 需求 | 做法 |
|---|---|
| 改课程内容 | 编辑 `references/curriculum.md`（题目、任务书、标准） |
| 改判分规则 | 编辑 `references/assessment.md` + `scripts/grade.py` 的规则表 |
| 换开发板 | 改 `assets/board.h`，更新 `references/board.md` 的假定表 |
| 看全班情况 | 收集学生 `course-progress.stc51-course.json`，运行 `progress.py report --all <dir>` |
| 抽查 | 按 `evidence/` 里的视频与日志核对，重点看 `fail_types` 集中的学生 |
