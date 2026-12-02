#!/usr/bin/env python3
"""资源规范自检。

比对人、map、配置表三方，检查 6 类问题。
硬错误（会让运行时崩溃或改名断链）返回退出码 1，其余只告警。

工程目录按优先级解析：命令行参数 > WORKFLOW_CLIENT_ROOT > profiles/*/local.json。

用法:
    python3 check-assets.py                       # 用配置里的路径
    python3 check-assets.py /path/to/resources    # 指定 resources 目录
    python3 check-assets.py /path/to/client       # 传工程根目录也能识别
"""

import glob
import json
import os
import re
import sys
from collections import defaultdict

IMG_FMT = (".jpg", ".jpeg")
KEY_LIKE = re.compile(r"^[A-Za-z]{1,2}-[A-Za-z0-9-]+$")


def _config_paths():
    """所有候选配置：profiles/<技术栈>/local.json。
    多套 profile 并存时，取第一个填了 client_root 的。"""
    prof = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "profiles")
    if not os.path.isdir(prof):
        return []
    return [os.path.join(prof, d, "local.json")
            for d in sorted(os.listdir(prof))
            if os.path.exists(os.path.join(prof, d, "local.json"))]


def project_root(arg=None):
    """定位工程根：参数 > 环境变量 > profiles/*/local.json > 报错。"""
    cand = arg or os.environ.get("WORKFLOW_CLIENT_ROOT")
    if not cand:
        for cfg in _config_paths():
            try:
                with open(cfg, encoding="utf-8") as f:
                    cand = (json.load(f) or {}).get("client_root")
            except (json.JSONDecodeError, OSError):
                continue
            if cand:
                break
    if not cand:
        print("找不到工程目录。按优先级任选一种方式指定：\n"
              "  1. 命令行  python3 scripts/check-assets.py /path/to/client\n"
              "  2. 环境变量 export WORKFLOW_CLIENT_ROOT=/path/to/client\n"
              "  3. 配置文件 cp profiles/<技术栈>/local.example.json "
              "profiles/<技术栈>/local.json 后填 client_root",
              file=sys.stderr)
        sys.exit(2)
    return os.path.abspath(os.path.expanduser(cand))


def locate(arg):
    """兼容传入 resources 目录或工程根目录。"""
    base = project_root(arg)
    for cand in (base, os.path.join(base, "assets", "resources"),
                 os.path.join(base, "resources")):
        if os.path.isdir(os.path.join(cand, "json")):
            return cand
    sys.exit(f"找不到 resources 目录: {base}")


def load_map(root):
    path = os.path.join(root, "json", "resourcesMap.json")
    if not os.path.exists(path):
        sys.exit(f"找不到映射表: {path}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def scan_disk(root):
    """返回 资源无扩展名相对路径 -> (uuid, 扩展名)。"""
    assets = {}
    for pat in ("images/**/*.png", "images/**/*.jpg", "images/**/*.jpeg",
                "prefabs/**/*.prefab"):
        for p in glob.glob(os.path.join(root, pat), recursive=True):
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            noext, ext = rel.rsplit(".", 1)
            meta = p + ".meta"
            uid = None
            if os.path.exists(meta):
                try:
                    with open(meta, encoding="utf-8") as f:
                        uid = json.load(f).get("uuid")
                except (json.JSONDecodeError, OSError):
                    pass
            assets[noext] = (uid, "." + ext.lower())
    return assets


def scan_uuids(root):
    """预制体/场景里出现的 uuid。"""
    used = set()
    pats = ("prefabs/**/*.prefab", "scene/*.scene")
    for pat in pats:
        for f in glob.glob(os.path.join(root, pat), recursive=True):
            with open(f, encoding="utf-8", errors="ignore") as fh:
                used.update(re.findall(r'"__uuid__":\s*"([0-9a-f-]+)', fh.read()))
    return used


def scan_fnt(root):
    return {os.path.basename(p).rsplit(".", 1)[0]
            for p in glob.glob(os.path.join(root, "images/**/*.fnt"), recursive=True)}


def scan_tables(root):
    """返回 字符串值 -> 出现的表文件名集合。"""
    vals = defaultdict(set)
    for f in glob.glob(os.path.join(root, "tables/*.json")):
        try:
            with open(f, encoding="utf-8") as fh:
                data = json.load(fh)
        except (json.JSONDecodeError, OSError):
            print(f"  ! 解析失败: {os.path.basename(f)}")
            continue
        name = os.path.basename(f)

        def walk(o):
            if isinstance(o, str):
                vals[o].add(name)
            elif isinstance(o, dict):
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)

        walk(data)
    return vals


def scan_code_keys(client_root):
    """代码里的字符串字面量（用于识别 loadPrefab('xxx') 这类 key）。"""
    keys = set()
    pat = os.path.join(client_root, "assets", "script", "**", "*.ts")
    for f in glob.glob(pat, recursive=True):
        with open(f, encoding="utf-8", errors="ignore") as fh:
            keys.update(re.findall(r'["\']([A-Za-z][A-Za-z0-9-]{2,40})["\']', fh.read()))
    return keys


def find_client_root(start):
    """从 resources 目录向上找，直到该层存在 assets/script。

    不依赖目录叫什么名字——原来靠 basename == "client"，换个工程名就失效。
    """
    cur = start
    while True:
        if os.path.isdir(os.path.join(cur, "assets", "script")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return None
        cur = parent


def main():
    root = locate(sys.argv[1] if len(sys.argv) > 1 else None)
    client_root = find_client_root(root)
    if client_root is None:
        print("  ! 找不到 assets/script，跳过代码字面量比对（只查 map 与配置表）")
        client_root = root

    resmap = load_map(root)
    assets = scan_disk(root)
    uuids = scan_uuids(root)
    fnt = scan_fnt(root)
    tables = scan_tables(root)
    code = scan_code_keys(client_root)

    errors, warns = [], []

    # 1. map 悬空：路径不存在
    for k, v in resmap.items():
        if v not in assets:
            errors.append(f"[悬空] {k} -> {v}  (文件不存在，调用即崩)")

    # 2. key 与文件名不一致
    for k, v in resmap.items():
        base = v.rsplit("/", 1)[-1]
        if k != base:
            warns.append(f"[key≠文件名] {k} -> {v}")

    # 3. 表里引用了磁盘上存在、但没登记的资源 -> loadSprite 抛 key not found
    for val, src in tables.items():
        hits = [p for p in assets if p.rsplit("/", 1)[-1] == val]
        if hits and val not in resmap:
            errors.append(f"[表引用未登记] {val}  出现于 {', '.join(sorted(src))}")

    # 4. 表里像资源 key、但磁盘和 map 都没有 -> 配置写错
    for val, src in tables.items():
        if not KEY_LIKE.match(val):
            continue
        if val in resmap or any(p.rsplit("/", 1)[-1] == val for p in assets):
            continue
        errors.append(f"[表引用不存在] {val}  出现于 {', '.join(sorted(src))}")

    # 5. 命名问题
    seen_mod = set()
    for p in sorted(assets):
        if not p.startswith("images/"):
            continue
        base = p.rsplit("/", 1)[-1]
        mod = p.split("/")[1]
        ext = assets[p][1]
        if mod not in seen_mod:
            seen_mod.add(mod)
            if mod[0].islower():
                warns.append(f"[目录小写] images/{mod}")
        if ext in IMG_FMT:
            warns.append(f"[非PNG] {p}{ext}")
        if "-" not in base:
            warns.append(f"[无前缀] {p}{ext}")
            continue
        prefix = base.split("-", 1)[0]
        if prefix.islower():
            warns.append(f"[前缀小写] {p}{ext}")
        if prefix.upper() != mod.split("-", 1)[0].upper():
            warns.append(f"[前缀与目录不符] {p}{ext}  (目录 {mod})")

    # 6. 无引用图片：不进 map、无 uuid 引用、不被 .fnt 引用、代码里没字面量
    map_paths = set(resmap.values())
    orphans = []
    for p, (uid, ext) in sorted(assets.items()):
        if not p.startswith("images/"):
            continue
        base = p.rsplit("/", 1)[-1]
        if p in map_paths or base in fnt:
            continue
        if uid and uid in uuids:
            continue
        if base in code or base in tables:
            continue
        orphans.append(p + ext)

    # 输出
    print(f"资源目录: {root}")
    print(f"映射表 {len(resmap)} 条 / 磁盘资源 {len(assets)} 个\n")

    if errors:
        print(f"硬错误 {len(errors)} 条（运行时会崩，必须处理）")
        for e in errors:
            print("  " + e)
        print()

    if warns:
        print(f"告警 {len(warns)} 条（不崩，但不合规）")
        for w in warns:
            print("  " + w)
        print()

    if orphans:
        print(f"无引用图片 {len(orphans)} 张（可删候选，人工确认后再动）")
        for p in orphans:
            print("  " + p)
        print()

    if not (errors or warns or orphans):
        print("全部通过。")
        return 0

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
