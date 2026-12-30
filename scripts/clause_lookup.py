#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""标准条款原文检索闸门（ISO 9001:2026 征求意见稿内置原文）。

用途
----
引用任何标准条款前必须先检索原文，杜绝凭记忆复述条款内容。
条款不存在时以退出码 1 阻断，不得用相近条款顶替。

用法
----
    python scripts/clause_lookup.py --clause 9.3
    python scripts/clause_lookup.py --clause 9.3.2
    python scripts/clause_lookup.py --clause A.9.3
    python scripts/clause_lookup.py --list
    python scripts/clause_lookup.py --sources
    python scripts/clause_lookup.py --search 管理评审     # 关键词命中的条款号

退出码
------
    0 = 正常；1 = 条款不存在或参数错误；2 = 未找到内置原文。
"""

import argparse
import os
import re
import sys

BASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                        "references", "01-标准原文")

# 条款编号：9.3 / 9.3.2 / A.9.3 / A.4.1
CLAUSE_RE = re.compile(r"^(A\.)?\d+(\.\d+)*$")
# 形如 "## 9.3.2 管理评审输入" / "## A.9.3 管理评审"
HEAD_RE = re.compile(r"^(#{1,4})\s+((?:A\.)?\d+(?:\.\d+)*)\s*(.*)$")


def iter_entries():
    """遍历内置原文，产出 (条款号, 标题, 行级别, 文件, 起始行号)。"""
    if not os.path.isdir(BASE_DIR):
        sys.stderr.write("未找到内置原文目录：%s\n" % os.path.abspath(BASE_DIR))
        sys.exit(2)
    files = sorted(f for f in os.listdir(BASE_DIR) if f.endswith(".md"))
    if not files:
        sys.stderr.write("内置原文目录为空：%s\n" % os.path.abspath(BASE_DIR))
        sys.exit(2)
    for fname in files:
        path = os.path.join(BASE_DIR, fname)
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        for idx, line in enumerate(lines):
            m = HEAD_RE.match(line.strip())
            if m:
                level = len(m.group(1))
                yield m.group(2), m.group(3).strip(), level, fname, idx


def load(fname):
    with open(os.path.join(BASE_DIR, fname), encoding="utf-8") as fh:
        return fh.read().splitlines()


def dump(clause):
    hits = [e for e in iter_entries() if e[0] == clause]
    if not hits:
        sys.stderr.write(
            "条款 %s 不存在于内置原文中。\n"
            "请核对条款号；不得猜测条款内容或用相近条款顶替。\n" % clause)
        sys.exit(1)

    for number, title, level, fname, start in hits:
        lines = load(fname)
        out = ["=" * 68,
               "条款：%s %s" % (number, title),
               "出处：references/01-标准原文/%s" % fname,
               "=" * 68]
        for i in range(start, len(lines)):
            raw = lines[i]
            if i > start:
                m = HEAD_RE.match(raw.strip())
                if m:
                    # 子条款（9.3 → 9.3.1/9.3.2…）继续输出，其余标题终止
                    if not m.group(2).startswith(number + "."):
                        break
            out.append(raw)
        print("\n".join(out).rstrip())
        print()

    print("提示：内置原文为 GB/T 19001 征求意见稿（非标准正式出版文本），"
          "作为对外正式文件依据时须回正式版核对。")


def list_all():
    seen = []
    for number, title, level, fname, _ in iter_entries():
        seen.append((number, title, fname))
    if not seen:
        sys.stderr.write("未解析到任何条款标题。\n")
        sys.exit(2)
    print("共 %d 条可检索条款：\n" % len(seen))
    for number, title, fname in seen:
        print("%-10s %-28s %s" % (number, title[:26], fname))


def sources():
    files = [f for f in sorted(os.listdir(BASE_DIR)) if f.endswith(".md")] \
        if os.path.isdir(BASE_DIR) else []
    if not files:
        sys.stderr.write("未找到内置原文。\n")
        sys.exit(2)
    print("内置标准原文（references/01-标准原文/）：\n")
    for f in files:
        n = sum(1 for e in iter_entries() if e[3] == f)
        print("- %s（%d 条条款标题）" % (f, n))
    print("\n版本状态：GB/T 19001 质量管理体系 要求 征求意见稿（ISO 9001:2026 对应稿）。")
    print("溯源说明：原文带 <!-- [P页码] --> 物理页标记，可回溯源 PDF 页码。")


def search(keyword):
    hits = []
    for number, title, level, fname, start in iter_entries():
        lines = load(fname)
        body = []
        for i in range(start, len(lines)):
            if i > start:
                m = HEAD_RE.match(lines[i].strip())
                if m:
                    break
            body.append(lines[i])
        if keyword in "\n".join(body) or keyword in title:
            hits.append((number, title))
    if not hits:
        print("未命中关键词：%s" % keyword)
        return
    print("关键词「%s」命中 %d 条：" % (keyword, len(hits)))
    for number, title in hits:
        print("- %s %s" % (number, title))


def main():
    ap = argparse.ArgumentParser(description="ISO 9001:2026 内置标准条款检索")
    ap.add_argument("--clause", help="条款号，如 9.3 / 9.3.2 / A.9.3")
    ap.add_argument("--list", action="store_true", help="列出全部可检索条款号")
    ap.add_argument("--sources", action="store_true", help="列出内置标准清单")
    ap.add_argument("--search", help="按关键词检索条款")
    args = ap.parse_args()

    if args.clause:
        clause = args.clause.strip().rstrip(". 。")
        if not CLAUSE_RE.match(clause):
            sys.stderr.write("条款号格式不正确：%s\n" % args.clause)
            sys.exit(1)
        dump(clause)
    elif args.list:
        list_all()
    elif args.sources:
        sources()
    elif args.search:
        search(args.search.strip())
    else:
        ap.print_help()
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:      # 管道被 head 等命令提前关闭，属正常
        sys.stdout.close()
    except KeyboardInterrupt:
        sys.exit(130)
