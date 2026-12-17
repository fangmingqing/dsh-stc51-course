#!/usr/bin/env python3
"""progress.py -- 课程进度档案（唯一状态源）

用法:
  python progress.py init --name 张三 --class 电子2301
  python progress.py status
  python progress.py gate --level 3 --gate knowledge --score 80 --pass
  python progress.py gate --level 3 --gate lab --score 88 --pass --evidence evidence/L03.mp4
  python progress.py gate --level 3 --gate lab --score 55 --no-pass --fail-type logic
  python progress.py unlock --level 3
  python progress.py report --student
  python progress.py report --all D:\\students
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import sys
from datetime import datetime

# ---- 命名空间隔离 ----------------------------------------------------
# 多个学习路径技能包共用工作区时，各自使用独立档案文件名，避免互相覆盖。
# 旧版 course-progress.json 首次访问时按 course 关键字判断归属并自动迁移。
SKILL_ID = "stc51-course"
COURSE_KEYWORDS = ("STC89C52RC", "STC89C52", "51单片机")
PROGRESS = f"course-progress.{SKILL_ID}.json"
LEGACY_PROGRESS = "course-progress.json"
LEVEL_TITLES = {
    1: "点亮一个LED", 2: "跑马灯", 3: "一位数码管 0-F", 4: "四位数码管 0000-9999",
    5: "定时器 1s/3s", 6: "外部中断与PWM呼吸灯", 7: "独立按键控制LED",
    8: "4x4键盘与数码管", 9: "8x8点阵姓名滚动", 10: "综合：交通灯",
}
LAB_DIR = {
    1: "L01_blink", 2: "L02_marquee", 3: "L03_seg7", 4: "L04_seg4", 5: "L05_timer",
    6: "L06_pwm", 7: "L07_keys", 8: "L08_matrix", 9: "L09_dotmatrix", 10: "L10_traffic",
}
FAIL_TYPES = {"compile", "logic", "hardware", "structure", "evidence", "understanding"}


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def session_id() -> str:
    """DSH 为每个会话注入的唯一 ID；命令行/建班脚本无此变量时返回空。"""
    return (os.environ.get("DSH_SESSION_ID") or "").strip()


def workdir_of(args) -> str:
    """学生工作区：有会话 ID 时严格落在 sessions/<session-id>/<skill>/ 下。"""
    base = os.path.abspath(args.dir)
    sid = session_id()
    if not sid:
        return base
    sid = re.sub(r"[^A-Za-z0-9_.-]", "_", sid)
    return os.path.join(base, "sessions", sid, SKILL_ID)


def _inherit_from(base: str, dest: str) -> bool:
    """新会话首次运行时，从最近一次会话继承档案，保证跨会话进度连续。"""
    if os.path.exists(os.path.join(dest, PROGRESS)):
        return False
    candidates = [os.path.join(base, PROGRESS), os.path.join(base, LEGACY_PROGRESS)]
    sessions_root = os.path.join(base, "sessions")
    if os.path.isdir(sessions_root):
        for sid in sorted(os.listdir(sessions_root), reverse=True):
            p = os.path.join(sessions_root, sid, SKILL_ID, PROGRESS)
            if os.path.exists(p):
                candidates.append(p)
    for src in candidates:
        if os.path.exists(src):
            try:
                d = json.load(open(src, encoding="utf-8-sig"))
                if str(d.get("skill_id", "")) == SKILL_ID or any(k in str(d.get("course", "")) for k in COURSE_KEYWORDS):
                    os.makedirs(dest, exist_ok=True)
                    shutil.copyfile(src, os.path.join(dest, PROGRESS))
                    print(f"ℹ️ 已从上次会话继承进度档案: {src}")
                    return True
            except (OSError, ValueError):
                continue
    return False


def progress_path(workdir: str) -> str:
    """返回本技能档案绝对路径；必要时把归属于本技能的旧档案迁移过来。"""
    namespaced = os.path.join(workdir, PROGRESS)
    legacy = os.path.join(workdir, LEGACY_PROGRESS)
    if os.path.exists(namespaced):
        return namespaced
    if os.path.exists(legacy):
        try:
            data = json.load(open(legacy, encoding="utf-8-sig"))
            course = str(data.get("course", ""))
            skill_id = str(data.get("skill_id", ""))
            if skill_id == SKILL_ID or any(k in course for k in COURSE_KEYWORDS):
                os.replace(legacy, namespaced)
                print(f"ℹ️ 已将旧档案迁移为 {PROGRESS}")
                return namespaced
        except (OSError, ValueError):
            pass
    return namespaced


def _progress_filename_in(workdir: str) -> bool:
    """该目录是否存在本技能档案（含可迁移的旧档案）。"""
    return os.path.exists(progress_path(workdir))


def new_level() -> dict:
    return {
        "state": "knowledge",
        "knowledge": {"attempts": 0, "best": 0, "passed": False, "last_errors": []},
        "lab": {"attempts": 0, "best": 0, "passed": False, "fail_types": [], "evidence": []},
        "passed_at": "",
    }


def load(path: str) -> dict:
    if not os.path.exists(path):
        raise SystemExit(f"没有档案: {path}（先运行 init）")
    return json.load(open(path, encoding="utf-8-sig"))


def save(path: str, data: dict) -> None:
    data["updated_at"] = now()
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def cmd_init(args) -> int:
    work = workdir_of(args)
    os.makedirs(work, exist_ok=True)
    _inherit_from(os.path.abspath(args.dir), work)
    path = os.path.join(work, PROGRESS)
    if os.path.exists(path) and not args.force:
        print(f"档案已存在: {path}（--force 覆盖）")
        return 1
    data = {
        "schema": 1,
        "skill_id": SKILL_ID,
        "course": "STC89C52RC 单片机技术与应用",
        "student": {"name": args.name, "class": args.class_, "student_id": args.sid},
        "board": {"model": args.board, "verified": False, "verified_by": "", "date": ""},
        "diagnostic": {"score": 0, "max": 12, "tags": [], "start_level": 1, "done": False, "at": ""},
        "current_level": 1,
        "levels": {"1": new_level()},
        "history": [],
        "minutes_spent": 0,
        "updated_at": now(),
        "course_complete": False,
    }
    os.makedirs(work, exist_ok=True)
    save(path, data)

    # 建工作区骨架 + 复制板卡头文件
    for sub in ("evidence", "reports"):
        os.makedirs(os.path.join(work, sub), exist_ok=True)
    os.makedirs(os.path.join(work, LAB_DIR[1]), exist_ok=True)
    board_src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "board.h")
    board_dst = os.path.join(work, "board.h")
    if os.path.exists(board_src) and not os.path.exists(board_dst):
        shutil.copyfile(board_src, board_dst)
    print(f"档案已建立: {path}")
    print("下一步：做入学诊断（12 题），然后 gate --gate diagnostic；或直接开始第 1 级知识关。")
    return 0


def cmd_status(args) -> int:
    data = load(progress_path(workdir_of(args)))
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    s = data["student"]
    print(f"课程: {data['course']}   学生: {s['name'] or '(未填)'} {s['class']}")
    d = data["diagnostic"]
    print(f"入学诊断: {d['score']}/{d['max']}  标签 {','.join(d['tags']) or '-'}  起点 L{d['start_level']}")
    print(f"当前: L{data['current_level']} {LEVEL_TITLES[data['current_level']]}")
    print("-" * 56)
    for k in sorted(data["levels"], key=int):
        lv = data["levels"][k]
        kn, lab = lv["knowledge"], lv["lab"]
        print(f"L{int(k):>2} {LEVEL_TITLES[int(k)]:<16} "
              f"知识 {'✅' if kn['passed'] else '..'} {kn['best']:>3}  "
              f"实训 {'✅' if lab['passed'] else '..'} {lab['best']:>3}  "
              f"{lv['state']}")
    print("-" * 56)
    print(f"记录事件 {len(data['history'])} 条，最后更新 {data['updated_at']}")
    return 0


def cmd_gate(args) -> int:
    path = progress_path(workdir_of(args))
    data = load(path)
    key = str(args.level)
    if key not in data["levels"]:
        print(f"第 {args.level} 级还没有解锁")
        return 1
    lv = data["levels"][key]
    gate = lv["knowledge"] if args.gate == "knowledge" else lv["lab"]

    missing = [e for e in args.evidence if not os.path.exists(os.path.join(workdir_of(args), e))]
    if missing:
        print("证据文件不存在，不能记入档案: " + ", ".join(missing))
        return 1

    gate["attempts"] += 1
    gate["best"] = max(gate["best"], args.score)
    gate["passed"] = bool(args.pass_)
    if not args.pass_:
        if args.gate == "lab":
            if args.fail_type not in FAIL_TYPES:
                print(f"--fail-type 必须是 {sorted(FAIL_TYPES)} 之一")
                return 1
            gate["fail_types"].append(args.fail_type)
        else:
            gate["last_errors"] = args.note.split("|") if args.note else gate["last_errors"]
    for e in args.evidence:
        if e not in gate.get("evidence", []):
            gate.setdefault("evidence", []).append(e)

    if args.gate == "knowledge":
        lv["state"] = "lab" if args.pass_ else "knowledge"
    else:
        lv["state"] = "lab_gate" if args.pass_ else "lab"

    data["history"].append({
        "at": now(), "level": args.level, "event": f"{args.gate}_gate",
        "score": args.score, "passed": bool(args.pass_), "note": args.note,
    })
    save(path, data)
    print(f"L{args.level} {args.gate}：{args.score} 分，{'通过' if args.pass_ else '未通过'}")
    if args.pass_ and args.gate == "lab":
        print(f"可以解锁下一级：python progress.py unlock --level {args.level}")
    return 0


def cmd_unlock(args) -> int:
    path = progress_path(workdir_of(args))
    data = load(path)
    key = str(args.level)
    lv = data["levels"].get(key)
    if not lv:
        print(f"第 {args.level} 级不存在")
        return 1
    if not (lv["knowledge"]["passed"] and lv["lab"]["passed"]):
        print("两关都通过才能解锁：知识 "
              f"{'过' if lv['knowledge']['passed'] else '未过'}，实训 "
              f"{'过' if lv['lab']['passed'] else '未过'}")
        return 1
    lv["state"] = "passed"
    lv["passed_at"] = now()

    if args.level >= 10:
        data["course_complete"] = True
        print("🎉 十级全部完成，生成结课报告：python progress.py report --student")
    else:
        nxt = str(args.level + 1)
        data["levels"].setdefault(nxt, new_level())
        data["levels"][nxt]["state"] = "knowledge"
        data["current_level"] = args.level + 1
        os.makedirs(os.path.join(workdir_of(args), LAB_DIR[args.level + 1]), exist_ok=True)
        print(f"已解锁 L{args.level + 1} {LEVEL_TITLES[args.level + 1]}，目录 {LAB_DIR[args.level + 1]}/")
    save(path, data)
    return 0


def cmd_diag(args) -> int:
    path = progress_path(workdir_of(args))
    data = load(path)
    data["diagnostic"].update({
        "score": args.score, "tags": [t for t in args.tags.split(",") if t],
        "start_level": args.start_level, "done": True, "at": now(),
    })
    if args.start_level > 1:
        for n in range(1, args.start_level):
            lv = data["levels"].setdefault(str(n), new_level())
            lv["state"] = "passed"
            lv["knowledge"].update({"best": 90, "passed": True, "attempts": 1})
            lv["lab"].update({"best": 85, "passed": True, "attempts": 1})
            lv["passed_at"] = now()
        data["levels"].setdefault(str(args.start_level), new_level())
        data["current_level"] = args.start_level
        os.makedirs(os.path.join(workdir_of(args), LAB_DIR[args.start_level]), exist_ok=True)
    save(path, data)
    print(f"诊断已记录：{args.score}/12，起点 L{args.start_level}，标签 {args.tags}")
    return 0


def _next_action(data: dict) -> str:
    """根据档案推断"下一步该做什么"，用于会话交接卡。"""
    lv = data["levels"].get(str(data["current_level"]), {})
    k = lv.get("knowledge", {})
    lab = lv.get("lab", {})
    if not k.get("passed"):
        if k.get("attempts"):
            return f"知识关未过（最高 {k.get('best', 0)} 分）：补学后换题重考"
        return "知识关未开始：先讲三级目标，再出 5 题"
    if not lab.get("passed"):
        if not lab.get("attempts"):
            return "知识已过：发任务书 + 拨码说明，开始实训"
        fails = ",".join(lab.get("fail_types", [])) or "-"
        return f"实训未过（{lab['attempts']} 次，类型 {fails}）：定向补练后重交"
    return "两关已过：运行 unlock 解锁下一级"


def cmd_resume(args) -> int:
    """输出一张紧凑的交接卡：新会话只看这个，不要回放聊天记录。"""
    work = workdir_of(args)
    os.makedirs(work, exist_ok=True)
    _inherit_from(os.path.abspath(args.dir), work)
    path = progress_path(workdir_of(args))
    data = load(path)
    n = data["current_level"]
    lv = data["levels"].get(str(n), new_level())
    k, lab = lv["knowledge"], lv["lab"]
    s = data["student"]

    print("=== 课程交接卡 ===")
    print(f"学生: {s['name'] or '(未填)'} {s['class']}   档案更新: {data['updated_at']}")
    if not data.get("board", {}).get("verified"):
        print("⚠️ 板卡映射未核对：现象不符先看 references/board.md")
    print(f"进度: L{n} {LEVEL_TITLES.get(n, '')} / 10   已通过 {sum(1 for v in data['levels'].values() if v['state'] == 'passed')} 级")
    print(f"知识关: {'✅' if k['passed'] else '❌'} {k['best']} 分（{k['attempts']} 次）")
    print(f"实训关: {'✅' if lab['passed'] else '❌'} {lab['best']} 分（{lab['attempts']} 次）"
          + (f"  失败类型 {','.join(lab['fail_types'])}" if lab['fail_types'] else ""))
    if lab.get("evidence"):
        print(f"证据: {', '.join(lab['evidence'])}")
    print(f"下一步: {_next_action(data)}")
    last = data.get("last_session")
    if last:
        print(f"上次会话({last['at']}): {last['summary']}")
        print(f"上次留下的下一步: {last.get('next')}")
    print(f"取本级内容: python level.py {n} --brief")
    print(f"判分: python grade.py --level {n} --src L{n:02d}_xxx/")
    return 0


def cmd_checkpoint(args) -> int:
    """会话结束/上下文将满时写交接：档案 + reports/上次会话.md。"""
    path = progress_path(workdir_of(args))
    data = load(path)
    entry = {
        "at": now(),
        "level": data["current_level"],
        "summary": args.summary,
        "next": args.next or _next_action(data),
        "minutes": args.minutes,
    }
    data.setdefault("sessions", []).append(entry)
    data["sessions"] = data["sessions"][-50:]
    data["last_session"] = entry
    data["minutes_spent"] = data.get("minutes_spent", 0) + args.minutes
    save(path, data)

    out_dir = os.path.join(workdir_of(args), "reports")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"上次会话.{SKILL_ID}.md")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(f"""# 上次会话交接

- 时间：{entry['at']}
- 级别：L{entry['level']} {LEVEL_TITLES.get(entry['level'], '')}
- 用时：{entry['minutes']} 分钟

## 这次做到哪
{entry['summary']}

## 下次从哪里开始
{entry['next']}

## 新会话开场白
> 继续学习（先读 {PROGRESS} 与 reports/上次会话.{SKILL_ID}.md）
""")
    print(f"交接已保存: {out}")
    print(f"下次建议: {entry['next']}")
    return 0


def cmd_report(args) -> int:
    if args.all:
        rows = []
        for root, _dirs, files in os.walk(args.all):
            if _progress_filename_in(root):
                try:
                    rows.append(json.load(open(os.path.join(root, PROGRESS), encoding="utf-8-sig")))
                except (OSError, ValueError):
                    continue
        if not rows:
            print("没有找到任何档案")
            return 1
        level = max(r["current_level"] for r in rows)
        out = os.path.join(args.all, "班级学情汇总.csv")
        with open(out, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            w.writerow(["姓名", "班级", "当前级", "已过级", "诊断分", "知识均分", "实训均分",
                        "主要卡点", "失败类型"])
            for r in rows:
                passed = [int(k) for k, v in r["levels"].items() if v["state"] == "passed"]
                kn = [v["knowledge"]["best"] for v in r["levels"].values() if v["knowledge"]["attempts"]]
                lb = [v["lab"]["best"] for v in r["levels"].values() if v["lab"]["attempts"]]
                fails = []
                for v in r["levels"].values():
                    fails += v["lab"]["fail_types"]
                top = max(set(fails), key=fails.count) if fails else ""
                w.writerow([
                    r["student"]["name"], r["student"]["class"], r["current_level"],
                    ",".join(map(str, passed)), r["diagnostic"]["score"],
                    round(sum(kn) / len(kn), 1) if kn else 0,
                    round(sum(lb) / len(lb), 1) if lb else 0,
                    f"L{level}", top,
                ])
        print(f"已生成 {out}（{len(rows)} 人）")
        return 0

    data = load(progress_path(workdir_of(args)))
    out_dir = os.path.join(workdir_of(args), "reports")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "课程学习报告.md")
    s = data["student"]
    lines = [
        f"# {data['course']} 学习报告", "",
        f"- 学生：{s['name']}（{s['class']}）",
        f"- 生成时间：{now()}",
        f"- 当前进度：L{data['current_level']} / 10",
        f"- 入学诊断：{data['diagnostic']['score']}/12，标签 {','.join(data['diagnostic']['tags']) or '无'}",
        f"- 学习素养：已过级 {sum(1 for v in data['levels'].values() if v['state'] == 'passed')} 级",
        "", "## 分级明细", "",
        "| 级 | 主题 | 知识 | 实训 | 状态 | 失败类型 |",
        "|---|---|---|---|---|---|",
    ]
    for k in sorted(data["levels"], key=int):
        v = data["levels"][k]
        lines.append(f"| {k} | {LEVEL_TITLES[int(k)]} | {v['knowledge']['best']} | "
                     f"{v['lab']['best']} | {v['state']} | {'/'.join(v['lab']['fail_types']) or '-'} |")
    lines += ["", "## 事件记录", ""]
    for h in data["history"][-20:]:
        lines.append(f"- {h['at']}  L{h['level']} {h['event']} {h['score']} 分 "
                     f"{'通过' if h['passed'] else '未通过'} {h.get('note') or ''}")
    lines += ["", "## 最近会话", ""]
    sessions = data.get("sessions", [])[-5:]
    if sessions:
        for s in sessions:
            lines.append(f"- {s['at']}  L{s['level']}（{s['minutes']} 分钟）{s['summary']}")
            lines.append(f"  - 下次：{s['next']}")
    else:
        lines.append("（还没有 checkpoint 记录）")

    lines += ["", "## 综合评价", "",
              "（由教练按 assessment.md 第 6 节填写：知识/实训/综合/素养四项与建议）"]
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"已生成 {out}")
    return 0


STATE_CN = {
    "locked": "待解锁", "knowledge": "知识学习中", "knowledge_gate": "知识待复核",
    "lab": "实训中", "lab_gate": "实训待复核", "passed": "已完成",
}


def _lazy_docx():
    try:
        import docx  # noqa: F401
        from docx.shared import Pt, Cm  # noqa: F401
        from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: F401
        from docx.oxml.ns import qn  # noqa: F401
        from docx.oxml import OxmlElement  # noqa: F401
        return True
    except ImportError:
        print("缺少 python-docx：pip install python-docx", file=sys.stderr)
        return False


def _style_run(run, size: float, bold: bool = False, name: str = "宋体"):
    from docx.shared import Pt
    from docx.oxml.ns import qn
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    rpr = run._element.get_or_add_rPr()
    rpr.get_or_add_rFonts().set(qn("w:eastAsia"), name)
    return run


def _shade(cell, color: str = "DCE6F1"):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), color)
    tc_pr.append(shd)


def _advice(data: dict) -> list[str]:
    """按失败类型与进度生成 2~3 条可执行建议（规则化，不编故事）。"""
    fails: list[str] = []
    for v in data["levels"].values():
        fails += v["lab"].get("fail_types", [])
    top = max(set(fails), key=fails.count) if fails else ""
    tips = {
        "logic": "逻辑错误偏多：下一级开始前，先画时序图/状态图再写代码，写完先手工走一遍边界。",
        "compile": "编译错误偏多：先把报错行读懂再改，一次只改一类错误；注意 Keil 与 SDCC 的关键字差异。",
        "hardware": "接线/电平问题偏多：接线前先看原理图，按“电源→地→信号→极性”顺序核对，改线必断电。",
        "structure": "代码组织偏弱：把扫描、显示、业务拆成独立函数，每个函数只做一件事。",
        "evidence": "证据提交不完整：每级至少留 10~30 秒一镜到底的视频，串口日志保留时间戳。",
        "understanding": "能做出但讲不清：每次过关前用自己的话复述 3 个关键概念，讲不出就回看知识点。",
    }
    out = []
    if top:
        out.append(tips[top])
    passed = sum(1 for v in data["levels"].values() if v["state"] == "passed")
    if passed <= 2:
        out.append("当前处于入门阶段：先把 L1~L3 的端口、延时、段码打牢，再追求花样。")
    elif passed < 6:
        out.append("已进入外设阶段：定时器与中断是后面所有实训的基础，建议每个参数都算一遍、测一遍。")
    else:
        out.append("进入综合阶段：重点是模块划分与联调，先让每一块单独跑通，再拼系统。")
    out.append("按当前节奏，剩余 {} 级预计还需 {} 至 {} 次会话。".format(
        10 - passed, max(1, (10 - passed) * 2 - 2), (10 - passed) * 2 + 2))
    return out[:3]


def build_report_doc(data: dict, comment: str = ""):
    """生成一页纸的课程学习报告（DOCX Document）。"""
    from docx import Document
    from docx.shared import Pt, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    for attr in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(sec, attr, Cm(1.6))

    normal = doc.styles["Normal"]
    normal.font.name = "宋体"
    normal.font.size = Pt(10)
    normal.element.get_or_add_rPr().get_or_add_rFonts().set(
        __import__("docx").oxml.ns.qn("w:eastAsia"), "宋体")

    # 标题
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _style_run(p.add_run("《STC89C52RC 单片机技术与应用》课程学习报告"), 15, True, "黑体")

    s = data["student"]
    info = doc.add_paragraph()
    _style_run(info.add_run(
        f"学生：{s['name'] or '________'}    班级：{s['class'] or '________'}    "
        f"学号：{s['student_id'] or '________'}    生成日期：{now()[:10]}"), 10)

    passed = [int(k) for k, v in data["levels"].items() if v["state"] == "passed"]
    kn = [v["knowledge"]["best"] for v in data["levels"].values() if v["knowledge"]["attempts"]]
    lb = [v["lab"]["best"] for v in data["levels"].values() if v["lab"]["attempts"]]
    summary = (f"当前进度：L{data['current_level']} / 10    已完成：{len(passed)} 级    "
               f"入学诊断：{data['diagnostic']['score']}/{data['diagnostic']['max']}    "
               f"知识均分：{(sum(kn) / len(kn)):.1f}    "
               f"实训均分：{(sum(lb) / len(lb)):.1f}" if kn and lb else
               f"当前进度：L{data['current_level']} / 10    已完成：{len(passed)} 级    "
               f"入学诊断：{data['diagnostic']['score']}/{data['diagnostic']['max']}")
    q = doc.add_paragraph()
    _style_run(q.add_run(summary), 10, True)

    # 分级明细表
    head = ["级", "主题", "知识", "实训", "状态", "失败类型"]
    table = doc.add_table(rows=1, cols=6)
    table.style = "Table Grid"
    table.autofit = False
    widths = [Cm(1.3), Cm(5.6), Cm(1.8), Cm(1.8), Cm(2.9), Cm(4.0)]
    # 固定列宽 + 表格占满版心
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    tbl_pr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)
    table.columns[0].width = widths[0]
    for i, w in enumerate(widths):
        table.columns[i].width = w

    for i, h in enumerate(head):
        cell = table.rows[0].cells[i]
        cell.text = ""
        _style_run(cell.paragraphs[0].add_run(h), 9.5, True)
        cell.width = widths[i]
        _shade(cell)

    for n in range(1, 11):
        lv = data["levels"].get(str(n), {})
        k = lv.get("knowledge", {})
        lab = lv.get("lab", {})
        row = table.add_row().cells
        vals = [
            f"L{n}", LEVEL_TITLES.get(n, ""),
            str(k.get("best", "")) if k.get("attempts") else "-",
            str(lab.get("best", "")) if lab.get("attempts") else "-",
            STATE_CN.get(lv.get("state", "locked"), "待解锁"),
            ",".join(lab.get("fail_types", [])) or "-",
        ]
        for i, v in enumerate(vals):
            row[i].text = ""
            _style_run(row[i].paragraphs[0].add_run(v), 9)
            row[i].width = widths[i]

    # 最近会话
    doc.add_paragraph()
    h = doc.add_paragraph()
    _style_run(h.add_run("最近会话"), 11, True)
    for item in data.get("sessions", [])[-3:]:
        p = doc.add_paragraph(style="List Bullet")
        _style_run(p.add_run(
            f"{item['at'][5:]}  L{item['level']}（{item['minutes']} 分钟）{item['summary']}"), 9)

    # 学习建议（按失败类型给 2~3 条）
    doc.add_paragraph()
    h = doc.add_paragraph()
    _style_run(h.add_run("学习建议"), 11, True)
    for tip in _advice(data):
        p = doc.add_paragraph(style="List Bullet")
        _style_run(p.add_run(tip), 9)

    # 教师评语
    doc.add_paragraph()
    h = doc.add_paragraph()
    _style_run(h.add_run("教师评语"), 11, True)
    comment = comment or data.get("teacher_comment", "")
    p = doc.add_paragraph()
    _style_run(p.add_run(comment or "（从学习主动性、调试能力、规范意识、团队协作四方面简评）"), 10)
    for _ in range(2):
        p = doc.add_paragraph()
        _style_run(p.add_run("_" * 118), 9)

    grade = doc.add_paragraph()
    _style_run(grade.add_run("综合评价：   □ 优秀      □ 良好      □ 合格      □ 待提高"), 10)

    sign = doc.add_paragraph()
    sign.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _style_run(sign.add_run("教师签字：____________    日期：____________"), 10)
    return doc


def _docx_to_pdf(src: str, dst: str) -> bool:
    """DOCX -> PDF：用本机 LibreOffice（不自动拉起 Word，避免弹窗/卡住）。

    没有 LibreOffice 时返回 False，由调用方提示"用 Word 另存为 PDF"，
    或让 DSH 用 office_convert 工具转换。
    """
    import shutil as _sh
    import subprocess

    exe = _sh.which("soffice") or ""
    for cand in (r"C:\Program Files\LibreOffice\program\soffice.exe",
                 r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"):
        if not exe and os.path.exists(cand):
            exe = cand
    if not exe:
        return False
    outdir = os.path.dirname(os.path.abspath(dst))
    subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir", outdir,
                    os.path.abspath(src)], check=False, timeout=120,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    produced = os.path.join(outdir, os.path.splitext(os.path.basename(src))[0] + ".pdf")
    if os.path.exists(produced) and produced != dst:
        os.replace(produced, dst)
    return os.path.exists(dst)


def _export_one(data: dict, out: str, fmt: str, comment: str) -> tuple[bool, str]:
    doc = build_report_doc(data, comment)
    docx_path = out if out.lower().endswith(".docx") else out + ".docx"
    os.makedirs(os.path.dirname(os.path.abspath(docx_path)) or ".", exist_ok=True)
    doc.save(docx_path)
    if fmt == "pdf":
        pdf_path = os.path.splitext(docx_path)[0] + ".pdf"
        if _docx_to_pdf(docx_path, pdf_path):
            return True, pdf_path
        return False, docx_path
    return True, docx_path


def cmd_export(args) -> int:
    if not _lazy_docx():
        return 1

    if args.all:
        targets = []
        for root, _dirs, files in os.walk(args.all):
            if _progress_filename_in(root):
                try:
                    targets.append((root, json.load(open(os.path.join(root, PROGRESS),
                                                          encoding="utf-8-sig"))))
                except (OSError, ValueError):
                    continue
        if not targets:
            print("没有找到任何档案")
            return 1
        outdir = args.outdir or os.path.join(args.all, "reports", "export")
        os.makedirs(outdir, exist_ok=True)
        ok = 0
        for _root, data in targets:
            name = data["student"]["name"] or data["student"]["student_id"] or "学生"
            safe = "".join(ch for ch in name if ch not in '\\/:*?"<>|')
            out = os.path.join(outdir, f"{safe}_学习报告")
            good, path = _export_one(data, out, args.format, "")
            print(("✅ " if good else "⚠️ ") + path)
            ok += 1 if good else 0
        print(f"共 {len(targets)} 人，成功 {ok} 份 → {outdir}")
        return 0 if ok == len(targets) else 1

    path = progress_path(workdir_of(args))
    data = load(path)
    if args.comment:
        data["teacher_comment"] = args.comment
        save(path, data)
    out = args.out or os.path.join(workdir_of(args), "reports",
                                   f"{(data['student']['name'] or '学生')}_学习报告")
    good, result = _export_one(data, out, args.format, args.comment)
    if good:
        print(f"已导出: {result}")
    else:
        print(f"已生成 DOCX；PDF 需要本机 LibreOffice，或用 Word 打开另存为 PDF"
              f"（也可让 DSH 用 office_convert 转换）: {result}")
    return 0 if good else 1


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=".")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init")
    p.add_argument("--name", default="")
    p.add_argument("--class", dest="class_", default="")
    p.add_argument("--sid", default="")
    p.add_argument("--board", default="")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("status")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("gate")
    p.add_argument("--level", type=int, required=True)
    p.add_argument("--gate", choices=["knowledge", "lab"], required=True)
    p.add_argument("--score", type=int, required=True)
    p.add_argument("--pass", dest="pass_", action="store_true")
    p.add_argument("--no-pass", dest="pass_", action="store_false")
    p.add_argument("--evidence", action="append", default=[])
    p.add_argument("--fail-type", default="")
    p.add_argument("--note", default="")
    p.set_defaults(func=cmd_gate, pass_=False)

    p = sub.add_parser("unlock")
    p.add_argument("--level", type=int, required=True)
    p.set_defaults(func=cmd_unlock)

    p = sub.add_parser("diag")
    p.add_argument("--score", type=int, required=True)
    p.add_argument("--tags", default="")
    p.add_argument("--start-level", type=int, default=1)
    p.set_defaults(func=cmd_diag)

    p = sub.add_parser("resume")
    p.set_defaults(func=cmd_resume)

    p = sub.add_parser("checkpoint")
    p.add_argument("--summary", required=True, help="这次做到哪")
    p.add_argument("--next", default="", help="下次从哪开始（不填则自动推断）")
    p.add_argument("--minutes", type=int, default=0)
    p.set_defaults(func=cmd_checkpoint)

    p = sub.add_parser("export")
    p.add_argument("--format", choices=["docx", "pdf"], default="docx")
    p.add_argument("--out", default="")
    p.add_argument("--outdir", default="")
    p.add_argument("--all", default="")
    p.add_argument("--comment", default="")
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("report")
    p.add_argument("--student", action="store_true")
    p.add_argument("--all", default="")
    p.set_defaults(func=cmd_report)

    args = ap.parse_args(argv)
    if args.cmd == "gate" and not (0 <= args.score <= 100):
        print("score 必须在 0~100")
        return 1
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
