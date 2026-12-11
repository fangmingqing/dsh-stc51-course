#!/usr/bin/env python3
"""level.py -- 只输出某一级的课程内容，避免整份 curriculum.md 塞进上下文

会话里教练应当：
  1. 先 `progress.py resume` 拿到交接卡
  2. 再 `level.py N` 只加载当前这一级（约 2KB，而不是整门课 25KB）

用法:
  python level.py 5
  python level.py --list
  python level.py 5 --brief     # 只要三级目标 + 任务书 + 过关标准
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CURRICULUM = os.path.join(HERE, "..", "references", "curriculum.md")

TITLES = {
    1: "点亮一个 LED", 2: "跑马灯", 3: "一位数码管 0-F", 4: "四位数码管 0000-9999",
    5: "定时器 0/1", 6: "外部中断与 PWM 呼吸灯", 7: "独立按键控制 LED",
    8: "4x4 键盘与数码管", 9: "8x8 点阵姓名滚动", 10: "综合：交通灯",
}
SW1 = {
    1: "DP1 ON，其余 OFF（8 个 LED 接地）",
    2: "DP1 ON，其余 OFF",
    3: "DP2 ON，其余 OFF（第 1 位公共端接地，P0 不编程）",
    4: "DP3~DP6 ON，DP1/DP2 OFF（4 位公共端由 P0.0~P0.3 控制）",
    5: "DP1 ON，其余 OFF",
    6: "DP1 ON，其余 OFF",
    7: "DP1 ON，其余 OFF",
    8: "DP2 ON，DP1/DP3~DP6 OFF（1 位静态显示）",
    9: "DP1~DP6 全 OFF（P0 列、P1 行）",
    10: "DP3~DP6 ON，DP1/DP2 OFF（4 位数码管）",
}


def load_sections() -> dict[int, str]:
    text = open(CURRICULUM, encoding="utf-8", errors="replace").read()
    parts = re.split(r"^## 第 (\d+) 级[^\n]*\n", text, flags=re.M)
    sections: dict[int, str] = {}
    for i in range(1, len(parts), 2):
        sections[int(parts[i])] = parts[i + 1].strip("\n")
    return sections


def brief(body: str) -> str:
    """只保留三级目标 + 任务书 + 过关标准 + 常见错误"""
    keep = []
    taking = False
    for line in body.splitlines():
        if line.startswith("**知识目标**") or line.startswith("**能力目标**") \
                or line.startswith("**素质目标**") or line.startswith("**实训任务书**") \
                or line.startswith("**过关标准**") or line.startswith("**常见错误**"):
            taking = True
            keep.append(line)
            continue
        if taking:
            if line.startswith("**知识过关题**"):
                taking = False
                continue
            keep.append(line)
    return "\n".join(keep).strip()


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("level", nargs="?", type=int)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--brief", action="store_true")
    args = ap.parse_args(argv)

    sections = load_sections()
    if args.list or not args.level:
        for n in sorted(sections):
            print(f"L{n:02d}  {TITLES.get(n, '')}")
        return 0

    n = args.level
    if n not in sections:
        print(f"没有第 {n} 级", file=sys.stderr)
        return 1

    print(f"# 第 {n} 级 · {TITLES.get(n, '')}")
    print(f"> 拨码 SW1：{SW1.get(n, '按 references/board.md')}")
    print("> 本文件只含这一级；整门课的地图见 curriculum.md 第 0 节。\n")
    print(brief(sections[n]) if args.brief else sections[n])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
