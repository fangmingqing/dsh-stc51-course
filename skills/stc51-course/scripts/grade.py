#!/usr/bin/env python3
"""grade.py -- 单片机课程实训"机器初筛"

只做两件事：**编译 + 静态规则**。它给出 60 分（编译 20 + 结构 30 + 规范 10），
剩下的 40 分（运行证据 30 + 追问 10）必须由教练人工给。

用法:
  python grade.py --level 5 --src L05_timer/
  python grade.py --level 1 --src L01_blink/main.c --json
  python grade.py --level 7 --src L07_keys/ --evidence evidence/L07.mp4 --interview 8
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from dataclasses import dataclass, field
from difflib import SequenceMatcher

SDCC_DEFAULT = r"D:\SDCC\bin\sdcc.exe"
ROM_LIMIT = 8192
PASS = 80


@dataclass
class Check:
    id: str
    weight: int
    ok: bool
    detail: str = ""


@dataclass
class Result:
    level: int
    compile_ok: bool = False
    compile_log: str = ""
    rom: int = 0
    checks: list[Check] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    score: int = 0

    @property
    def pass_(self) -> bool:
        return self.score >= PASS and self.compile_ok


def strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    text = re.sub(r"//[^\n]*", " ", text)
    return text


def load_sources(path: str) -> tuple[list[str], str]:
    cs: list[str] = []
    if os.path.isdir(path):
        for root, _dirs, files in os.walk(path):
            for f in files:
                if f.lower().endswith(".c"):
                    cs.append(os.path.join(root, f))
    elif path.lower().endswith(".c"):
        cs = [path]
    if not cs:
        raise SystemExit(f"没有找到 .c 文件: {path}")
    raw = "\n".join(open(p, encoding="utf-8", errors="replace").read() for p in cs)
    return sorted(cs), raw


REG52_SHIM = """/* 兼容层：让 Keil C51 风格源码能在 SDCC 下编译（grade.py 自动生成） */
#ifndef REG52_SHIM_H
#define REG52_SHIM_H
#include <8051.h>
#ifndef __interrupt
#define interrupt __interrupt
#endif
#define using
#define code __code
#define xdata __xdata
#define idata __idata
#define pdata
#define bdata
#define bit __bit
#endif
"""


def keil_to_sdcc(text: str) -> tuple[str, list[str]]:
    """把 Keil C51 的写法转成 SDCC 能编译的写法。

    只做**语法层**转换，不改逻辑；每处改动都记进 notes，判分时提示学生。
    重点：SDCC 的中断关键字是 `__interrupt(0)`（两个下划线），
    Keil 是 `interrupt 0`（无下划线），学生混用会导致编译失败。
    """
    notes: list[str] = []
    out_lines: list[str] = []
    for line in text.splitlines(keepends=True):
        code, sep, comment = line.partition("//")
        orig = code

        # interrupt 0 / _interrupt 0 / interrupt(0) -> __interrupt(0)
        code = re.sub(r"(?<!__)(?<![A-Za-z0-9_])_?interrupt\s*\(?\s*(\d+)\s*\)?",
                      r"__interrupt(\1)", code)
        if code != orig:
            notes.append("interrupt -> __interrupt")

        # using 1 -> 删除
        code2 = re.sub(r"\busing\s+\d+", "", code)
        if code2 != code:
            notes.append("using -> 删除（SDCC 不支持寄存器组选择）")
            code = code2

        # sbit LED = P2^0;  ->  __sbit __at (0xA0) LED;
        def _sbit(m: re.Match) -> str:
            name, port, bitno = m.group(1), int(m.group(2)), int(m.group(3))
            return f"__sbit __at (0x{0x80 + 0x10 * port + bitno:02X}) {name};"
        code2 = re.sub(r"\bsbit\s+(\w+)\s*=\s*P([0-3])\s*\^\s*([0-7])\s*;", _sbit, code)
        if code2 != code:
            notes.append("sbit -> __sbit __at(...)")
            code = code2

        # sfr P0 = 0x80;  ->  __sfr __at (0x80) P0;
        code2 = re.sub(r"\bsfr\s+(\w+)\s*=\s*(0x[0-9A-Fa-f]+)\s*;",
                       r"__sfr __at (\2) \1;", code)
        if code2 != code:
            notes.append("sfr -> __sfr __at(...)")
            code = code2

        # 存储类型（只改"声明上下文"，避免误改注释/变量名）
        for kw in ("code", "xdata", "idata", "pdata", "bdata"):
            code2 = re.sub(
                rf"\b{kw}\b(?=\s+(?:unsigned|signed|char|short|int|long|float|const|volatile|static|extern|struct))",
                f"__{kw}", code)
            if code2 != code:
                notes.append(f"{kw} -> __{kw}")
                code = code2

        # bit 类型（只改 bit name; 这种声明）
        code2 = re.sub(r"\bbit\b(?=\s+\w+\s*[;=])", "__bit", code)
        if code2 != code:
            notes.append("bit -> __bit")
            code = code2

        # 头文件：reg52.h / at89x52.h -> 兼容层
        code2 = re.sub(r"#\s*include\s*[<\"](?:reg52|at89x52|stc89c52)\.h[>\"]",
                       '#include "reg52.h"', code, flags=re.I)
        if code2 != code:
            notes.append('reg52.h -> 兼容层 "reg52.h"')
            code = code2

        out_lines.append(code + sep + comment)

    # 去重但保持顺序
    seen = set()
    uniq = [n for n in notes if not (n in seen or seen.add(n))]
    return "".join(out_lines), uniq


def compile_with_sdcc(sources: list[str], sdcc: str, extra_includes: list[str] | None = None,
                      compat: bool = True) -> tuple[bool, str, int, list[str]]:
    if not os.path.exists(sdcc):
        return False, f"找不到 SDCC: {sdcc}（可用 --sdcc 指定，或改用 Keil 后手工勾选编译通过）", 0, []
    dirs = {os.getcwd()}
    for s in sources:
        d = os.path.dirname(os.path.abspath(s))
        dirs.add(d)
        dirs.add(os.path.dirname(d))
    for d in (extra_includes or []):
        dirs.add(os.path.abspath(d))

    try:
        tmp = os.path.join(os.getcwd(), "stc51build-" + uuid.uuid4().hex[:10])
        os.makedirs(tmp)
    except OSError:
        tmp = tempfile.mkdtemp(prefix="stc51build-")
    flags = ["-mmcs51", "--model-small", "--iram-size", "256",
             "--code-size", "8192", "--opt-code-size", "--std-c99"]
    notes: list[str] = []
    try:
        # 把源码与头文件复制进构建目录，SDCC 在 cwd 下不留中间文件到学生工程
        for s in sources:
            txt = open(s, encoding="utf-8", errors="replace").read()
            if compat:
                txt, n = keil_to_sdcc(txt)
                notes.extend(n)
            with open(os.path.join(tmp, os.path.basename(s)), "w", encoding="utf-8") as fh:
                fh.write(txt)
        for d in sorted(dirs):
            if not os.path.isdir(d):
                continue
            for f in os.listdir(d):
                if f.endswith(".h"):
                    dst = os.path.join(tmp, f)
                    if not os.path.exists(dst):
                        shutil.copy2(os.path.join(d, f), dst)
        # 兼容层头文件（始终生成，避免 include 找不到）
        shim = os.path.join(tmp, "reg52.h")
        if not os.path.exists(shim):
            with open(shim, "w", encoding="utf-8") as fh:
                fh.write(REG52_SHIM)

        rels = []
        for src in sources:
            base = os.path.basename(src)
            p = subprocess.run([sdcc] + flags + ["-c", base], cwd=tmp,
                               capture_output=True, text=True)
            rel = os.path.join(tmp, os.path.splitext(base)[0] + ".rel")
            if p.returncode != 0 or not os.path.exists(rel):
                return False, (p.stdout + p.stderr).strip()[:4000], 0, notes
            rels.append(os.path.basename(rel))

        p = subprocess.run([sdcc] + flags + ["-o", "fw.ihx"] + rels, cwd=tmp,
                           capture_output=True, text=True)
        log = (p.stdout + p.stderr).strip()
        if p.returncode != 0 or not os.path.exists(os.path.join(tmp, "fw.ihx")):
            return False, log[:4000], 0, notes
        rom = estimate_rom(os.path.join(tmp, "fw.mem"))
        if rom and rom > ROM_LIMIT:
            return False, log + f"\n固件 {rom} 字节，超过 {ROM_LIMIT} 字节 Flash", rom, notes
        return True, log[:2000], rom, notes
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def estimate_rom(mem_path: str) -> int:
    try:
        for line in open(mem_path, encoding="utf-8", errors="replace"):
            if "ROM/EPROM" in line:
                m = re.search(r"FLASH\s+(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\s+(\d+)", line)
                if m:
                    return int(m.group(3))
    except OSError:
        pass
    return 0


# ---------------------------------------------------------------- 各级规则
# 每项: (id, 权重, 描述, 判定函数)  判定函数入参是去掉注释后的源码
def has(pattern: str):
    return lambda s: re.search(pattern, s) is not None


def count_at_least(pattern: str, n: int):
    return lambda s: len(re.findall(pattern, s)) >= n


def table_len_at_least(n: int):
    def f(s: str) -> bool:
        for m in re.finditer(r"\{([^{}]*)\}", s):
            items = [x for x in m.group(1).split(",") if x.strip()]
            if len(items) >= n:
                return True
        return False
    return f


def table_items_at_least(n: int):
    """所有大括号初始化项之和（例如两个字模数组各 8 字节，合计 16）"""
    def f(s: str) -> bool:
        total = 0
        for m in re.finditer(r"\{([^{}]*)\}", s):
            total += len([x for x in m.group(1).split(",") if x.strip()])
        return total >= n
    return f


def func_count(n: int):
    def f(s: str) -> bool:
        defs = re.findall(
            r"^\s*(?:static\s+)?(?:void|unsigned\s+char|unsigned\s+int|signed\s+char|int|char|bit)\s+\w+\s*\(",
            s, re.M)
        return len(defs) >= n
    return f


RULES: dict[int, list[tuple[str, int, str, callable]]] = {
    1: [
        ("port_write", 15, "对端口寄存器或引脚有写操作", has(r"\b(?:P[0-3]|LED_PORT|SEG_PORT|DIG_PORT|MATRIX_PORT)\s*=[^=]")),
        ("delay", 10, "有延时（函数或循环）", has(r"delay|for\s*\(|while\s*\(")),
        ("main", 3, "有 main 函数", has(r"\bmain\s*\(")),
    ],
    2: [
        ("shift_or_table", 12, "使用移位或图案表", has(r"<<|>>|\[\s*\]\s*=|code\s+\w+\s*\[")),
        ("loop", 8, "循环里刷新端口", has(r"for\s*\(|while\s*\(")),
        ("port_write", 6, "有端口赋值", has(r"\b(?:P[0-3]|LED_PORT|SEG_PORT|DIG_PORT|MATRIX_PORT)\s*=[^=]")),
        ("multi_pattern", 4, "至少两种花样（>=3 个函数）", func_count(3)),
    ],
    3: [
        ("seg_table", 15, "段码表 >= 16 项", table_len_at_least(16)),
        ("seg_out", 10, "向段口输出", has(r"\b(?:P[0-3]|LED_PORT|SEG_PORT|DIG_PORT|MATRIX_PORT)\s*=[^=]")),
        ("loop_16", 5, "循环覆盖 0-F 或 16 次", has(r"<\s*16|%s*16|0x0F")),
    ],
    4: [
        ("digit_select", 11, "存在位选（数组或循环切换）", has(r"digit|weixuan|DIG|位选|\[\s*i\s*\]")),
        ("seg_table", 9, "存在段码表", table_len_at_least(10)),
        ("both_in_loop", 6, "同一次循环里先选位再送段", has(r"for\s*\(|while\s*\(")),
        ("count_value", 4, "有计数值变量（0-9999）", has(r"count|num|value|cnt")),
    ],
    5: [
        ("tmod", 5, "配置 TMOD", has(r"\bTMOD\s*=")),
        ("th_tl", 5, "装载 TH0/TL0 或 TH1/TL1", has(r"\bTH[01]\s*=|\bTL[01]\s*=")),
        ("two_isr", 10, "两个定时器中断服务", lambda s: len(re.findall(r"interrupt\s*\(?\s*[13]\s*\)?", s)) >= 2),
        ("ea", 4, "开总中断 EA=1", has(r"\bEA\s*=\s*1")),
        ("counters", 6, "有两个独立计数变量凑长定时",
         lambda s: len(re.findall(r"\w*(?:cnt|count)\w*\s*(?:\+\+|\+=)", s)) >= 2),
    ],
    6: [
        ("ex", 5, "使能外部中断 EX0/EX1", has(r"\bEX[01]\s*=\s*1")),
        ("it", 5, "设置触发方式 IT0/IT1", has(r"\bIT[01]\s*=")),
        ("isr", 9, "外部中断服务（0/2）", lambda s: len(re.findall(r"interrupt\s*\(?\s*[02]\s*\)?", s)) >= 1),
        ("pwm", 11, "PWM 占空比变量与比较", has(r"duty|pwm|占空")),
    ],
    7: [
        ("key_read", 10, "读取按键引脚", has(r"P[0-3]_[0-7]|KEY|key")),
        ("debounce", 10, "消抖（延时或状态机）", has(r"delay|10ms|20ms|debounce|state")),
        ("led_map", 10, "按键映射到 LED 控制", has(r"LED_PORT|\^=|=~|LED")),
    ],
    8: [
        ("matrix_mask", 10, "行列掩码扫描（0x0F/0xF0）", has(r"0x0[Ff]|0x[Ff]0")),
        ("key_table", 10, "16 项键值映射表", table_len_at_least(16)),
        ("seg_out", 10, "键值送段码显示", has(r"\b(?:P[0-3]|LED_PORT|SEG_PORT|DIG_PORT|MATRIX_PORT)\s*=[^=]|seg")),
    ],
    9: [
        ("font", 10, "字模数据 >= 16 字节", table_items_at_least(16)),
        ("scan", 10, "列扫描循环", has(r"for\s*\(|while\s*\(")),
        ("pause", 6, "滚动/暂停标志", has(r"pause|run|滚动|暂停")),
        ("reset", 4, "复位到首帧的逻辑", has(r"reset|offset\s*=\s*0|offset\s*=\s*0u")),
    ],
    10: [
        ("state", 10, "状态变量 + 状态转移", has(r"switch\s*\(|state\s*=\s*\w+|STATE")),
        ("timer", 5, "定时器时基", has(r"\bTMOD\s*=|interrupt")),
        ("countdown", 10, "倒计时变量送数码管", has(r"count|down|time|sec|数码|seg")),
        ("modules", 5, ">=3 个函数（模块化）", func_count(3)),
    ],
}


def style_score(raw: str) -> tuple[int, list[str]]:
    notes = []
    score = 0
    if len(re.findall(r"//|/\*", raw)) >= 3:
        score += 4
    else:
        notes.append("注释过少（<3 处）")
    if func_count(2)(raw):
        score += 3
    else:
        notes.append("除 main 外没有独立函数（未模块化）")
    if not any(len(l) > 120 for l in raw.splitlines()):
        score += 3
    else:
        notes.append("有超过 120 字符的行")
    return score, notes


def similarity_flag(sources: list[str], level: int, template_dir: str) -> str | None:
    tpl = os.path.join(template_dir, f"L{level:02d}.c")
    if not os.path.exists(tpl) or not sources:
        return None
    ref = strip_comments(open(tpl, encoding="utf-8", errors="replace").read())
    stu = strip_comments("\n".join(open(s, encoding="utf-8", errors="replace").read() for s in sources))
    norm = lambda t: re.sub(r"\s+", "", t)
    ratio = SequenceMatcher(None, norm(ref), norm(stu)).ratio()
    if ratio > 0.85:
        return f"与参考实现相似度 {ratio:.0%}（>85%），需当面讲解"
    return None


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--level", type=int, required=True, choices=range(1, 11))
    ap.add_argument("--src", required=True)
    ap.add_argument("--sdcc", default=os.environ.get("SDCC", SDCC_DEFAULT))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--evidence", action="append", default=[])
    ap.add_argument("--interview", type=int, default=0, choices=range(0, 11))
    ap.add_argument("--include", action="append", default=[], help="额外头文件目录")
    ap.add_argument("--template-dir", default=os.path.join(os.path.dirname(__file__), "templates"))
    ap.add_argument("--no-compat", action="store_true",
                    help="关闭 Keil->SDCC 语法兼容（默认开启：interrupt/sbit/code 等自动转换）")
    args = ap.parse_args(argv)

    sources, raw = load_sources(args.src)
    clean = strip_comments(raw)
    res = Result(level=args.level)

    ok, log, rom, compat_notes = compile_with_sdcc(sources, args.sdcc, args.include, not args.no_compat)
    res.compile_ok, res.compile_log, res.rom = ok, log, rom
    if compat_notes:
        res.flags.append("已自动转成 SDCC 语法: " + "；".join(compat_notes))
    if ok:
        res.checks.append(Check("compile", 20, True, f"编译通过，{rom or '?'} B"))
    else:
        res.checks.append(Check("compile", 20, False, log.splitlines()[-1][:160] if log else "编译失败"))

    for cid, weight, desc, fn in RULES[args.level]:
        try:
            passed = bool(fn(clean))
        except Exception as exc:  # 规则写错不能拖垮判分
            passed = False
            desc = f"{desc}（规则异常: {exc}）"
        res.checks.append(Check(cid, weight, passed, desc))

    sscore, snotes = style_score(raw)
    res.checks.append(Check("style", 10, sscore >= 6, f"{sscore}/10" + ("；" + "；".join(snotes) if snotes else "")))

    sim = similarity_flag(sources, args.level, args.template_dir)
    if sim:
        res.flags.append(sim)

    evidence_ok = bool(args.evidence) and all(os.path.exists(e) for e in args.evidence)
    if args.evidence and not evidence_ok:
        res.flags.append("证据文件不存在: " + ", ".join(e for e in args.evidence if not os.path.exists(e)))

    machine = sum(c.weight for c in res.checks if c.ok)
    human = (30 if evidence_ok else 0) + args.interview
    res.score = min(100, machine + human)
    if not evidence_ok:
        res.flags.append("无有效运行证据：最高只能给 60 分，不能通过")

    if args.json:
        print(json.dumps({
            "level": args.level,
            "score": res.score,
            "machine": machine,
            "human": human,
            "pass": res.pass_,
            "rom": res.rom,
            "checks": [c.__dict__ for c in res.checks],
            "flags": res.flags,
            "compile_log": res.compile_log,
        }, ensure_ascii=False, indent=2))
        return 0 if res.pass_ else 1

    print(f"L{args.level} 机器初筛：{machine}/60  总分 {res.score}/100  "
          f"{'通过' if res.pass_ else '未通过'}")
    print(f"编译：{'✅' if res.compile_ok else '❌'}  ROM {res.rom or '?'} B")
    for c in res.checks:
        mark = "✅" if c.ok else "❌"
        print(f"  {mark} [{c.weight:>2}] {c.id:<14} {c.detail}")
    if not evidence_ok:
        print("  ⚠️ 运行证据（视频/串口日志/现场）缺失 → 不能通过")
    for f in res.flags:
        mark = "ℹ️" if f.startswith("已自动") else "⚠️"
        print(f"  {mark} {f}")
    if not res.compile_ok and res.compile_log:
        print("\n编译错误（前 20 行）:")
        print("\n".join(res.compile_log.splitlines()[:20]))
    return 0 if res.pass_ else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
