# workflow

一套可以搬到下个项目的工作流骨架。**规则跨项目复用，事实跟着项目走。**

## 两层结构

这是整个仓库的设计前提，先看清再往下读：

| 层 | 目录 | 里面是什么 | 换项目怎么办 |
|---|---|---|---|
| **规则** | `design/` `development/` `product/` | 流程步骤、判断标准、常见坑 | 原样带走 |
| **基线** | `baseline/` | 设计分辨率、目录约定、核心机制、实测数字、存量清单 | 重新采一遍 |

三篇规范（代码 / 资源 / Prefab）在规则层，但它们的**数字全部引自基线**。所以换项目时规范一个字不用改，只换基线——这是两层的全部意义。

分不开的话，规范里的「现状 23 个 Prefab」就变成了标准，下一个项目 40 个 Prefab 会觉得"不合规"。

## 目录

| 目录 | 中文 | 覆盖范围 |
|---|---|---|
| `design/` | 设计 | 视觉稿、UI 切图、交付命名、走查 |
| `development/` | 开发 | 协议、分支、自测；下分前端与后端 |
| `product/` | 产品 | 需求、排期、验收 |
| `baseline/` | 基线 | 项目事实，不是流程 |
| `scripts/` | 自检 | 把规范变成可执行检查 |

`development/` 再分一层，因为两端的流程几乎不重合：

```
development/
├── protocol-change.md   跨两端，留在根
├── client/              前端 · 客户端
└── server/              后端 · 服务端
```

跨职能的流程放在**发起方**那一侧。例如「切图交付」由设计发起、开发接收，放在 `design/`。

跨端的流程放在 `development/` 根目录，不放进任何一端。放在子目录里的跨端流程，做客户端的人不会去翻服务端目录，最后两边各做一套。

## 一个工作流长什么样

每个 `.md` 是一个独立流程，固定六段，顺序不要调。模板见 `_skeleton.md`：

1. **触发条件** — 什么时候该启动这个流程
2. **输入** — 开始前必须拿到的东西，缺了怎么办
3. **步骤** — 执行顺序，每步一个动作
4. **产出** — 交付物、存放位置、格式要求
5. **验收** — 什么算做完了，谁签字
6. **常见坑** — 之前踩过的，写在这里避免重复

六段里最有价值的是**输入**和**常见坑**。步骤谁都会写，但「上游没给参数表就开工」和「切图命名带空格导致打包失败」这类教训，不写下来每次都会重犯。

规范类文档（`code-spec` / `asset-spec` / `prefab-spec`）不走六段，它们是随时查阅的判定标准，不是有始有终的流程。

## 命名约定

`<动作>-<对象>.md`，动词在前，全小写连字符。

```
ui-slice-handoff.md      切图交付
protocol-change.md       协议改动
requirement-review.md    需求评审
```

不要用 `设计流程v2最终版.md` 这种名字。版本由 git 管，文件名只描述它是什么。

## 新增一个流程

```bash
cp _skeleton.md development/client/asset-loading.md
```

`_` 开头的文件不参与流程索引，只在复制时用。

写完必须回 `INDEX.md` 对应分类加一行，否则等于没建——AI 和我自己都找不到它。加完跑一次校验：

```bash
python3 scripts/check-index.py
```

## 索引是唯一入口

`INDEX.md` 是这套东西能自动运转的关键。它按「任务特征」关键词索引每个流程，AI 拿到任务后先查它、再决定读哪一篇。

索引要短（控制在 80 行内），因为每次任务都会读它；细节都在具体流程文件里，按需展开。索引一旦写成流水账，就等于把全库加载回来了。

改了流程文件却不改索引，是最常见的腐坏方式。所以有了 `scripts/check-index.py`——它比对索引和磁盘，报断链（索引有、文件没）、遗漏（文件有、索引没）、状态过期（标了待写但文件已在）。

## 基线

三篇规范里的每个数字、每条路径，出处都在 `baseline/client-cocos2d.md`。换项目时：

```bash
cp baseline/_template.md baseline/<项目名>.md   # 填事实
cp baseline/local.example.json baseline/local.json   # 指路径
```

细节见 `baseline/README.md`。一句话：**基线是可替换的实测快照，不是标准。**

## 自检脚本

四个脚本。前三个都不写死路径，按「命令行参数 > `WORKFLOW_CLIENT_ROOT` > `baseline/local.json`」的顺序找工程：

```bash
python3 scripts/check-assets.py     [客户端根目录]   # 资源与映射表三方比对
python3 scripts/check-prefab.py     [客户端根目录]   # Prefab 结构、几何、命名
python3 scripts/check-prefab-binding.py [客户端根目录]  # @property 与 Prefab 绑定
python3 scripts/check-index.py                      # 索引自身一致性
```

**`check-assets.py`** 比对人、映射表、配置表三方。抓的是「映射表指向不存在的文件」这类问题——调用的那一刻才崩，编辑器里一切正常。

**`check-prefab-binding.py`** 守 Cocos 里最容易静默失效的一环。Prefab 里组件字段以「字段名 = key」存储，改了字段名或类型却不同步 Prefab，槽位变 `null`，**运行时不报错，直到访问它的属性才崩**。它查三种情况：字段缺失、类型不符、残留已删字段。

**`check-prefab.py`** 守 Prefab 自己的几何与结构：根节点被拖偏、九宫格忘了改 `CUSTOM`、同一组件挂两遍、`Widget` 的父节点没 `UITransform`。这些都不报错，只是"看着不对"，人眼在编辑器里查不出来。

三个脚本都不假设工程目录叫什么名字，也不假设设计分辨率——`check-prefab.py` 从工程设置里读，读不到就跳过那项检查，不会拿上一个项目的数套过来。

基线项目跑出的结果记在 `baseline/client-cocos2d.md` 第六节，附存量清单。

## 搬到新项目

1. 复制整个仓库（或 `git clone` 到新位置）
2. `cp baseline/_template.md baseline/<新项目>.md`，按表填。每项都标了「从哪看」，不用猜
3. `cp baseline/local.example.json baseline/local.json`，把 `client_root` 指到工程目录
4. 跑三个自检，把输出填进基线的「规模」和「存量」
5. 删掉 `baseline/client-cocos2d.md`（或留着当参照），改 `INDEX.md` 里指向基线的行
6. 如果 `workflow-router` skill 在这台机器上，改它 `SKILL.md` 里写死的仓库路径

不用改的：`design/` `development/` `product/` 下所有流程，以及三篇规范。

## 和技能仓库的关系

这里写的是**人照着做的流程**，能读、能评审、能贴进周会。
`~/git/workbuddy-skills` 里写的是**AI 照着执行的流程**，`SKILL.md` 格式，带 frontmatter 和 allowed-tools。

一个流程通常先在 `workflow/` 里跑通、改顺，再压缩成 skill。顺序别反——没跑通的流程写成 skill，只会让它更稳定地犯错。
