#!/usr/bin/env python3
"""Prefab 组装规范自检。

扫描 assets/resources/prefabs 下的所有 .prefab，检查「结构层面」的问题。
与 check-prefab-binding.py 的分工：

    check-prefab-binding.py   看 @property 槽有没有绑对（代码 ↔ Prefab 字段）
    check-prefab.py           看 Prefab 自己的几何、命名、层级、组件组合

后者查的是编辑器里手滑出来的问题：根节点被拖偏了、九宫格忘了改 CUSTOM、
同一个组件挂了两遍、Widget 的父节点没 UITransform——这些都不报错，只是显示不对。

工程目录按优先级解析：命令行参数 > WORKFLOW_CLIENT_ROOT > profiles/*/local.json。

用法:
    python3 check-prefab.py                  # 用配置里的路径
    python3 check-prefab.py /path/to/client
退出码: 0 无硬错误 / 1 有硬错误 / 2 找不到目录
"""

import glob
import json
import os
import re
import sys
from collections import Counter

# 引擎默认节点名。出现说明是编辑器里点了「创建节点」之后没改名
DEFAULT_NODE_NAMES = {
    "Node", "Label", "Sprite", "Button", "Layout", "ScrollView", "Mask",
    "ProgressBar", "Graphics", "EditBox", "Toggle", "Slider", "New Node",
    "Camera", "Canvas", "Widget",
}

# EditBox 自动生成的子节点，改名会让组件找不到它们
ENGINE_CHILD_NAMES = {"PLACEHOLDER_LABEL", "TEXT_LABEL"}

MAX_DEPTH = 5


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
              "  1. 命令行  python3 scripts/check-prefab.py /path/to/client\n"
              "  2. 环境变量 export WORKFLOW_CLIENT_ROOT=/path/to/client\n"
              "  3. 配置文件 cp profiles/<技术栈>/local.example.json "
              "profiles/<技术栈>/local.json 后填 client_root",
              file=sys.stderr)
        sys.exit(2)
    return os.path.abspath(os.path.expanduser(cand))


def find_root(arg=None):
    base = project_root(arg)
    for cand in (base, os.path.join(base, "assets", "resources")):
        if os.path.isdir(os.path.join(cand, "assets", "resources", "prefabs")):
            return cand
        if os.path.basename(cand) == "resources" and os.path.isdir(os.path.join(cand, "prefabs")):
            return os.path.dirname(os.path.dirname(cand))
    return None


def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def read_text(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        return f.read()


def design_resolution(root):
    """从工程设置读设计分辨率；读不到返回 None，相关检查跳过。"""
    p = os.path.join(root, "settings", "v2", "packages", "project.json")
    data = load_json(p)
    try:
        dr = data["general"]["designResolution"]
        return int(dr["width"]), int(dr["height"])
    except (TypeError, KeyError, ValueError):
        return None


def compressed_uuids(script_root):
    """脚本 uuid → 类名。Prefab 里 __type__ 存的是压缩后的 uuid（前 5 位 + base64）。"""
    b64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
    out = {}
    for meta in glob.glob(os.path.join(script_root, "**", "*.ts.meta"), recursive=True):
        data = load_json(meta)
        if not data or "uuid" not in data:
            continue
        hexs = data["uuid"].replace("-", "")
        if len(hexs) != 32:
            continue
        head, rest, enc = hexs[:5], hexs[5:], hexs[:5]
        for i in range(0, len(rest), 3):
            v = int(rest[i:i + 3], 16)
            enc += b64[v >> 6] + b64[v & 63]
        cls = None
        src = read_text(meta[:-5])
        m = re.search(r"@ccclass\(\s*['\"]([^'\"]+)['\"]\s*\)", src)
        if m:
            cls = m.group(1)
        out[enc] = cls or os.path.basename(meta)[:-8]
    return out


def type_name(t, scripts):
    if not isinstance(t, str):
        return "?"
    if t.startswith("cc."):
        return t
    return scripts.get(t, "?")


def main():
    root = find_root(sys.argv[1] if len(sys.argv) > 1 else None)
    if not root:
        print("找不到项目根目录（需要 assets/resources/prefabs）")
        return 2

    res = os.path.join(root, "assets", "resources")
    prefab_dir = os.path.join(res, "prefabs")
    scripts = compressed_uuids(os.path.join(root, "assets", "script"))
    dw, dh = design_resolution(root)

    resmap = load_json(os.path.join(res, "json", "resourcesMap.json")) or {}
    code_blob = "\n".join(
        read_text(p) for p in glob.glob(os.path.join(root, "assets", "script", "**", "*.ts"),
                                        recursive=True))

    prefabs = sorted(glob.glob(os.path.join(prefab_dir, "**", "*.prefab"), recursive=True))
    errors, warns, notes = [], [], []
    stat = Counter()

    def err(pf, msg):
        errors.append(f"{pf}: {msg}")

    def warn(pf, msg):
        warns.append(f"{pf}: {msg}")

    for path in prefabs:
        data = load_json(path)
        name = os.path.basename(path)[:-7]
        if not isinstance(data, list):
            err(name, "不是合法的 Prefab JSON，无法解析")
            continue

        root_obj = next((o for o in data if isinstance(o, dict) and o.get("__type__") == "cc.Prefab"), None)
        if not root_obj:
            err(name, "缺少 cc.Prefab 根对象")
            continue
        root_node = data[root_obj["data"]["__id__"]]

        def comps_of(node):
            out = []
            for c in node.get("_components", []):
                if isinstance(c, dict) and "__id__" in c:
                    idx = c["__id__"]
                    if 0 <= idx < len(data):
                        out.append((idx, data[idx]))
            return out

        def has(node, t):
            return any(c.get("__type__") == t for _, c in comps_of(node))

        # ---------- 1. 根节点身份 ----------
        stat["prefabs"] += 1
        if root_node.get("_name") != name:
            err(name, f"根节点名「{root_node.get('_name')}」≠ 文件名 —— "
                      f"UIManager 按名字找人，改名后 create() 静默返回 undefined")

        # ---------- 2. 根节点几何 ----------
        pos = root_node.get("_lpos") or {}
        px, py = round(pos.get("x", 0), 3), round(pos.get("y", 0), 3)
        if (px, py) != (0, 0):
            err(name, f"根节点坐标是 ({px}, {py})，必须 (0, 0) —— "
                      f"UIManager 只 addChild，不会重置位置，界面会整体偏移")

        scl = root_node.get("_lscale") or {}
        sx, sy = round(scl.get("x", 1), 3), round(scl.get("y", 1), 3)
        if (sx, sy) != (1, 1):
            err(name, f"根节点缩放是 ({sx}, {sy})，必须 (1, 1) —— 缩放会连带子节点一起变形")

        ut = next((c for _, c in comps_of(root_node) if c.get("__type__") == "cc.UITransform"), None)
        if not ut:
            warn(name, "根节点没有 UITransform —— 子节点上的 Widget 拿不到父尺寸，自适应会算错")
        elif name.startswith("Panel"):
            w = ut["_contentSize"]["width"]
            h = ut["_contentSize"]["height"]
            if dw and (round(w), round(h)) != (dw, dh):
                warn(name, f"Panel 根节点尺寸 {w:g}×{h:g}，设计分辨率是 {dw}×{dh}")

        # ---------- 3. 全屏面板要挡住下层点击 ----------
        if name.startswith("Panel") and not has(root_node, "cc.BlockInputEvents"):
            warn(name, "全屏 Panel 根节点没有 BlockInputEvents —— 点击会穿透到下层界面")

        # ---------- 4. 栈回溯：命名、重名、组件、深度 ----------
        name2idx = {i: o for i, o in enumerate(data)
                    if isinstance(o, dict) and o.get("__type__") == "cc.Node"}

        def depth_of(node):
            d, cur = 1, node
            while True:
                p = cur.get("_parent")
                if not isinstance(p, dict) or "__id__" not in p:
                    return d
                cur = data[p["__id__"]]
                d += 1

        for idx, node in name2idx.items():
            nname = node.get("_name")
            if nname in DEFAULT_NODE_NAMES:
                warn(name, f"节点用了引擎默认名「{nname}」—— 改成 lb* / img* / btn* 这类能读出用途的名字")

            if nname and not nname.isdigit() and depth_of(node) > MAX_DEPTH:
                warn(name, f"节点「{nname}」层级深度 {depth_of(node)}，超过 {MAX_DEPTH} 层 —— 通常是分组壳套分组壳")

            # 同一节点重复挂同一个脚本：两份生命周期都会跑
            ts = [type_name(c.get("__type__"), scripts) for _, c in comps_of(node)]
            dup = [t for t, n in Counter(ts).items() if n > 1 and not t.startswith("cc.")]
            if dup:
                err(name, f"节点「{nname}」重复挂载组件 {', '.join(dup)} —— 组件会被执行两遍")

            # Prefab 里不该出现 Canvas / Camera
            for _, c in comps_of(node):
                if c.get("__type__") in ("cc.Canvas", "cc.Camera"):
                    err(name, f"节点「{nname}」上挂了 {c['__type__']} —— 场景才需要，Prefab 里会重复")

            # Widget 的父节点必须有 UITransform，否则对齐基准是 0
            if has(node, "cc.Widget"):
                p = node.get("_parent")
                if isinstance(p, dict) and "__id__" in p:
                    parent = data[p["__id__"]]
                    if not any(c.get("__type__") == "cc.UITransform" for _, c in comps_of(parent)):
                        err(name, f"节点「{nname}」挂了 Widget，但父节点「{parent.get('_name')}」没有 UITransform")

            # 同级重名：getChildByName 会拿到第一个
            kids = [data[c["__id__"]] for c in node.get("_children", [])
                    if isinstance(c, dict) and "__id__" in c]
            kname = [k.get("_name") for k in kids if k.get("_name")]
            for dup_name, cnt in Counter(kname).items():
                if cnt > 1 and dup_name not in ENGINE_CHILD_NAMES:
                    err(name, f"节点「{nname}」下有 {cnt} 个同名子节点「{dup_name}」—— getChildByName 只能拿到第一个")

            # Sprite 配置
            for _, c in comps_of(node):
                if c.get("__type__") != "cc.Sprite":
                    continue
                if not c.get("_spriteFrame"):
                    warn(name, f"节点「{nname}」的 Sprite 没有图 —— 除非是代码动态塞图，否则是个空框")
                if c.get("_type") == 1 and c.get("_sizeMode") != 0:
                    err(name, f"节点「{nname}」是九宫格(SLICED)但 sizeMode≠CUSTOM —— "
                              f"边框会被拉伸变形，必须改成 CUSTOM 再手动设尺寸")
            sc = node.get("_lscale") or {}
            nx, ny = round(sc.get("x", 1), 3), round(sc.get("y", 1), 3)
            if (nx, ny) != (1, 1) and has(node, "cc.Sprite"):
                if nx > 1 or ny > 1:
                    warn(name, f"节点「{nname}」放大到 {nx}×{ny} 拼尺寸 —— "
                                f"位图会被拉虚，应该切对应尺寸的图或做九宫格")
                else:
                    stat["downscale"] += 1
                    notes.append(f"{name}: 节点「{nname}」缩小到 {nx}×{ny} —— "
                                 f"图是 2x 交付（可接受），但同一界面里别和 1x 图混着用")

            # 非整数坐标：编辑器拖拽留下的噪声，容易在换分辨率时对不齐
            lx, ly = (node.get("_lpos") or {}).get("x", 0), (node.get("_lpos") or {}).get("y", 0)
            if abs(lx - round(lx)) > 0.01 or abs(ly - round(ly)) > 0.01:
                stat["fractional"] += 1

        # ---------- 5. 注册与引用 ----------
        if name not in resmap:
            warn(name, "没有登记进 resourcesMap.json —— UIManager.create() 会在 getPathByName 抛 "
                       "Resource key not found")
        elif not resmap[name].startswith("prefabs/"):
            warn(name, f"resourcesMap 里的路径「{resmap[name]}」不在 prefabs/ 下")
        if name not in code_blob:
            warn(name, "代码里没有任何地方提到这个 Prefab 名 —— 要么是废文件，要么是漏了入口")

        # ---------- 6. 嵌套预制体的覆盖项 ----------
        for o in data:
            if isinstance(o, dict) and o.get("__type__") == "cc.PrefabInstance":
                n = len(o.get("propertyOverrides") or [])
                if n > 10:
                    notes.append(f"{name}: 嵌套预制体有 {n} 项属性覆盖 —— "
                                 f"父级改得越多，子预制体改动时越容易对不上")

    # ---------- 汇总 ----------
    print(f"Prefab 目录: {prefab_dir}")
    res_note = f"设计分辨率 {dw}×{dh}" if dw else "设计分辨率读不到（跳过尺寸检查）"
    print(f"扫描 {stat['prefabs']} 个 Prefab，{res_note}\n")

    if errors:
        print(f"硬错误 {len(errors)} 条（显示会错或运行时崩，必须改）")
        for e in errors:
            print("  " + e)
        print()

    if warns:
        print(f"告警 {len(warns)} 条（不崩，但不合规）")
        for w in warns:
            print("  " + w)
        print()

    if notes:
        print(f"提示 {len(notes)} 条")
        for n in notes:
            print("  " + n)
        print()

    if stat["fractional"]:
        print(f"另有 {stat['fractional']} 个节点坐标带小数（拖拽噪声，不影响运行）\n")

    if not errors and not warns:
        print("全部通过。")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
