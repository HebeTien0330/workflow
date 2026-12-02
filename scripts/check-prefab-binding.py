#!/usr/bin/env python3
"""校验 @property 声明与 Prefab 序列化数据是否对得上。

Cocos 的 Prefab 里，组件的 @property 字段是以「字段名 = key」存的：

    { "__type__": "bedf55bCZ5Gr469YF99J4kf",
      "detailColor": { "__id__": 259 } }

于是有三种静默失败：

1. 代码改了字段名，Prefab 还是旧 key  → 槽变空，运行时 null
2. 代码改了字段类型，Prefab 仍指向节点 → 类型不符，槽变空
3. Prefab 有字段但代码已删           → 无害，编辑器保存时丢弃

前两种会真的在运行时崩，且没有任何报错提示。本脚本把它们提前查出来。

工程目录按优先级解析：命令行参数 > WORKFLOW_CLIENT_ROOT > profiles/*/local.json。

用法:
    python3 check-prefab-binding.py            # 用配置里的路径
    python3 check-prefab-binding.py /path/to/client
退出码: 0 无问题 / 1 有问题 / 2 路径不对
"""

import glob
import json
import os
import re
import sys

# 引擎组件短名 -> 序列化里的 __type__
CC_TYPES = {
    "Sprite": "cc.Sprite",
    "Label": "cc.Label",
    "ProgressBar": "cc.ProgressBar",
    "Button": "cc.Button",
    "ScrollView": "cc.ScrollView",
    "Layout": "cc.Layout",
    "Widget": "cc.Widget",
    "UIOpacity": "cc.UIOpacity",
    "UITransform": "cc.UITransform",
    "RichText": "cc.RichText",
    "EditBox": "cc.EditBox",
    "Toggle": "cc.Toggle",
    "Animation": "cc.Animation",
    "ParticleSystem2D": "cc.ParticleSystem2D",
    "Node": "cc.Node",
    "Prefab": "cc.Prefab",
    "Scene": "cc.Scene",
    "SpriteFrame": "cc.SpriteFrame",
    "Material": "cc.Material",
}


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
              "  1. 命令行  python3 scripts/check-prefab-binding.py /path/to/client\n"
              "  2. 环境变量 export WORKFLOW_CLIENT_ROOT=/path/to/client\n"
              "  3. 配置文件 cp profiles/<技术栈>/local.example.json "
              "profiles/<技术栈>/local.json 后填 client_root",
              file=sys.stderr)
        sys.exit(2)
    return os.path.abspath(os.path.expanduser(cand))


def find_root(arg=None):
    base = project_root(arg)
    for cand in (base,):
        if os.path.isdir(os.path.join(cand, "assets", "resources", "json")):
            return cand
    return None


def read_text(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        return f.read()


def scan_scripts(root):
    """返回 {类名: {"file": 路径, "uuid": uuid, "props": [(字段, 类型), ...]}}"""
    out = {}
    script_root = os.path.join(root, "assets", "script")
    for ts in glob.glob(os.path.join(script_root, "**", "*.ts"), recursive=True):
        src = read_text(ts)
        m = re.search(r"@ccclass\(\s*['\"]([^'\"]+)['\"]\s*\)", src)
        if not m:
            continue
        cls = m.group(1)
        meta = ts + ".meta"
        uid = None
        if os.path.exists(meta):
            try:
                with open(meta, encoding="utf-8") as f:
                    uid = json.load(f).get("uuid")
            except (json.JSONDecodeError, OSError):
                pass

        lines = src.split("\n")
        props = []
        for i, line in enumerate(lines):
            # 三种写法都认：@property、@property(Type)、@property({ 选项 })
            pm = re.match(r"\s*@property\s*(?:\((.*)\))?\s*$", line)
            if not pm:
                continue
            raw = (pm.group(1) or "").strip()
            # 带配置对象时拿不到类型（类型在声明行上），只校验字段是否存在
            ptype = raw if re.fullmatch(r"(?:cc\.)?[\w.<>\[\]]+", raw) else None
            for j in range(i + 1, min(i + 5, len(lines))):
                # 兼容 `private foo: Node`、`private foo!: Node`、`private foo?: Node`
                fm = re.match(r"\s*(?:public |private |protected )?(\w+)\s*[!?]?\s*[:=]", lines[j])
                if fm:
                    props.append((fm.group(1), ptype))
                    break
        if props:
            out[cls] = {"file": os.path.relpath(ts, root), "uuid": uid, "props": props}
    return out


def prefab_type_matches(t, cls_info, cls_name):
    """Prefab 里的 __type__ 是否就是这个脚本。"""
    if not isinstance(t, str):
        return False
    if t == cls_name:
        return True
    uid = cls_info.get("uuid")
    return bool(uid and t.startswith(uid[:5]))


def expected_type(ptype):
    """把代码里写的类型名，翻译成 Prefab 里该出现的 __type__。"""
    if not ptype:
        return None
    if ptype.startswith("cc."):
        return ptype
    if ptype in CC_TYPES:
        return CC_TYPES[ptype]
    return ptype  # 自定义组件，形如 WidgetBagItem


def main():
    root = find_root(sys.argv[1] if len(sys.argv) > 1 else None)
    if not root:
        print("找不到项目根目录（需要 assets/resources/json）")
        return 2

    scripts = scan_scripts(root)
    prefabs = glob.glob(os.path.join(root, "assets", "resources", "prefabs", "**", "*.prefab"),
                        recursive=True)

    missing, mismatch, orphan = [], [], []
    checked = 0

    for pf in prefabs:
        try:
            with open(pf, encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            print(f"[读取失败] {os.path.basename(pf)}: {e}")
            continue

        name = os.path.basename(pf)[:-7]
        info = scripts.get(name)
        if not info:
            continue

        # 找到这个脚本在本 Prefab 里的组件对象
        comps = [o for o in data
                 if isinstance(o, dict) and prefab_type_matches(o.get("__type__"), info, name)]
        if not comps:
            continue  # 嵌套预制体实例，组件不在本文件内

        for comp in comps:
            for field, ptype in info["props"]:
                checked += 1
                if field not in comp:
                    missing.append((name, field, ptype))
                    continue
                want = expected_type(ptype)
                ref = comp[field]
                if not (want and isinstance(ref, dict) and "__id__" in ref):
                    continue
                idx = ref["__id__"]
                if not (0 <= idx < len(data)):
                    mismatch.append((name, field, ptype, "索引越界"))
                    continue
                got = data[idx].get("__type__")
                if want.startswith("cc."):
                    ok = got == want
                else:
                    target = scripts.get(want)
                    ok = bool(target and prefab_type_matches(got, target, want))
                if not ok:
                    mismatch.append((name, field, ptype, got))

        # Prefab 里存在、代码里已无的字段（无害，提示即可）
        code_fields = {f for f, _ in info["props"]}
        for comp in comps:
            for k in comp:
                if k.startswith("_") or k in ("node", "__type__"):
                    continue
                if k not in code_fields:
                    orphan.append((name, k))

    print(f"扫描 {len(prefabs)} 个预制体、{len(scripts)} 个带 @property 的脚本，校验 {checked} 个字段。")

    if mismatch:
        print(f"\n[类型不符] {len(mismatch)} 处 —— 运行时这个槽是 null")
        for name, field, ptype, got in mismatch:
            print(f"  {name}.{field}  声明 {ptype}，Prefab 指向 {got}")

    if missing:
        print(f"\n[字段缺失] {len(missing)} 处 —— 代码有、Prefab 没有，槽是 null")
        for name, field, ptype in missing:
            print(f"  {name}.{field}  ({ptype or '无类型'})")

    if orphan:
        seen = set()
        uniq = []
        for name, k in orphan:
            if (name, k) not in seen:
                seen.add((name, k))
                uniq.append((name, k))
        print(f"\n[代码已无此字段] {len(uniq)} 处 —— 无害，编辑器保存时丢弃")
        for name, k in uniq[:10]:
            print(f"  {name}.{k}")
        if len(uniq) > 10:
            print(f"  ...另有 {len(uniq) - 10} 处")

    if mismatch or missing:
        print("\n结论：有会导致运行时崩溃的绑定问题，需要修。")
        return 1

    print("\n结论：@property 与 Prefab 绑定完整。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
