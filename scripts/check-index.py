#!/usr/bin/env python3
"""校验 INDEX.md 与磁盘上的流程文件是否一致。

检查三类问题：
  断链 —— 索引里写了，文件不存在
  遗漏 —— 文件存在，索引里没有
  待写 —— 索引标记待写但文件已存在（忘了改状态）

用法：python3 scripts/check-index.py
退出码：0 一致，1 有问题
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "INDEX.md"

IGNORE_NAMES = {"INDEX.md", "README.md", "AGENTS.md"}


def scan_files():
    """收集所有流程文件，返回相对路径集合。

    跳过：任意层级的 README / INDEX、下划线开头的骨架、scripts 目录、git 内部。
    """
    found = set()
    for path in ROOT.rglob("*.md"):
        rel = path.relative_to(ROOT)
        if rel.name in IGNORE_NAMES or rel.name.startswith("_"):
            continue
        if "scripts" in rel.parts or ".git" in rel.parts:
            continue
        found.add(str(rel).replace("\\", "/"))
    return found


def parse_index(text):
    """从索引表格中提取 (路径, 状态)。"""
    entries = {}
    row = re.compile(r"^\|\s*(.+?)\s*\|\s*`(.+?\.md)`\s*\|\s*(.+?)\s*\|\s*$")
    for line in text.splitlines():
        m = row.match(line.strip())
        if m:
            entries[m.group(2).strip()] = m.group(3).strip()
    return entries


def main():
    if not INDEX.exists():
        print(f"找不到索引文件：{INDEX}")
        return 1

    indexed = parse_index(INDEX.read_text(encoding="utf-8"))
    actual = scan_files()

    broken = sorted(
        p for p, status in indexed.items()
        if p not in actual and "待写" not in status
    )
    pending = sorted(
        p for p, status in indexed.items()
        if p not in actual and "待写" in status
    )
    missing = sorted(p for p in actual if p not in indexed)
    stale = sorted(
        p for p, status in indexed.items()
        if "待写" in status and p in actual
    )

    if not (broken or missing or stale):
        print(f"索引一致，共 {len(indexed)} 条流程。")
        if pending:
            print(f"其中 {len(pending)} 条标记为待写，尚未沉淀：")
            for p in pending:
                print(f"  · {p}")
        return 0

    if broken:
        print(f"\n断链 {len(broken)} 条（索引里有，文件不在）：")
        for p in broken:
            print(f"  - {p}")

    if missing:
        print(f"\n遗漏 {len(missing)} 条（文件在，索引没收录）：")
        for p in missing:
            print(f"  + {p}")

    if stale:
        print(f"\n状态过期 {len(stale)} 条（标了待写但文件已存在）：")
        for p in stale:
            print(f"  ! {p}")

    print(f"\n索引共 {len(indexed)} 条，磁盘共 {len(actual)} 个文件。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
