# baseline — 项目基线

> 一层放**不变的规则**，一层放**可替换的事实**。
> 规范只讲「为什么这么做」，这里放「在这个项目里，具体是多少」。

## 为什么单独一层

`development/client/` 下三篇规范里的规则是可以跨项目搬的：

- 根节点坐标必须归零，因为 `addChild` 不会重置
- 九宫格必须配 `CUSTOM`，否则边框被拉伸
- `@property` 改名必须同步 Prefab，否则槽位静默变 `null`

换一个 Cocos 项目，这三条照样成立。

但支撑它们的**数字**搬不动：设计分辨率多少、几百个节点里多少个漏了 `UITransform`、哪个字段从来没绑上、哪个 key 在 map 里悬空。

这两种东西写在一起，规范就只能在原地用。写成两层，规范可以整包复制到下一个项目，基线重新采一遍即可。

## 目录

| 文件 | 用途 | 进 git |
|---|---|---|
| `_template.md` | 空白基线模板。新项目复制它 | 是 |
| `client-cocos2d.md` | 当前实例的基线，`docs` 里三篇规范的数字全部出自这里 | 是 |
| `local.json` | 本机工程路径，脚本用它定位目录 | 否（机器相关） |
| `local.example.json` | `local.json` 的样例 | 是 |

## 新项目三步

```bash
# 1. 复制模板，填事实（每一项都标了「从哪看」，不用猜）
cp baseline/_template.md baseline/<项目名>.md

# 2. 告诉脚本工程在哪
cp baseline/local.example.json baseline/local.json
$EDITOR baseline/local.json

# 3. 跑三遍自检，把输出贴进基线的「规模」和「存量」两节
python3 scripts/check-assets.py
python3 scripts/check-prefab.py
python3 scripts/check-prefab-binding.py
```

**三篇规范一个字都不用改。** 它们只引用基线，不复制基线的数字。基线换了，规范读到的就是新项目的数。

## 脚本怎么找到工程

三个自检脚本按优先级解析路径，不写死任何目录：

| 优先级 | 方式 | 例子 |
|---|---|---|
| 1 | 命令行参数 | `python3 scripts/check-prefab.py /path/to/client` |
| 2 | 环境变量 | `export WORKFLOW_CLIENT_ROOT=/path/to/client` |
| 3 | `baseline/local.json` | `{"client_root": "~/develop/client"}` |
| 4 | 都没有 | 报错退出（码 2），列出上面三种写法 |

`local.json` 存本机路径，换机器就不对了，所以只提交 `local.example.json`。

## 基线会过期

基线里的数字是**快照**，不是承诺。唯一有效的判断方式是重新跑一遍脚本。

凡是带日期的段落，都是那天的实测结果。发现对不上就地改，不要留着两套数字——文档写错比没写更糟，因为它会被照着执行。
