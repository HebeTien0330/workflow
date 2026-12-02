# workflow

一套给 AI 和人共用的工作流。**方法跨项目复用，标准跟着技术栈走，事实跟着项目走。**

## 三层结构

这是整个仓库的设计前提，先看清再往下读：

| 层 | 位置 | 里面是什么 | 换项目 / 换技术栈 |
|---|---|---|---|
| **协议** | `AGENTS.md` | AI 怎么干活：必须做什么、必须停在哪、交付什么格式 | 不动 |
| **流程** | `core/` `design/` `development/` `product/` | 怎么做事、怎么算做完 | 原样带走 |
| **标准** | `profiles/<技术栈>/` | 这个技术栈什么算对 + 这个项目实测是多少 | 换一份 |

分三层的理由很具体：如果规范里写「现状 23 个组件」，下一个项目有 40 个，读的人会以为 40 是不合规的。规则和事实混写，文档就只能在原地用。

判断某句话属于哪层：**换一个技术栈，它还成立吗？** 成立进流程层，不成立进 `profiles/`。

## 怎么用

```
AGENTS.md  →  INDEX.md  →  命中那篇流程  →  （流程提到时才看 profiles/）
   30 秒        10 秒          按需             按需
```

**不要为了"了解背景"通读。** `profiles/` 里几百行都是某个项目的细节，跟本次任务通常无关。

## 目录

```
AGENTS.md                  AI 工作协议：唯一入口，每次开工必读
INDEX.md                   关键词索引：任务特征 → 文件
_skeleton.md               流程模板（六段结构）

core/                      通用流程，不含任何技术名词
├── task-intake.md         接活：分类、判据、边界
├── before-change.md       摸底：现状、先例、影响面、假设
├── verify.md              验证：L0 能跑 / L1 自检 / L2 行为 / L3 影响面
├── deliver.md             交付：固定五节
└── spec-writing.md        怎么写规范（元规则）

design/                    设计：切图交付、命名
development/               开发：协议、分支、客户端、服务端
product/                   产品：需求评审、排期、验收

profiles/                  技术栈标准，按项目加载
└── cocos-client/          Cocos Creator 3.x：三篇规范 + 基线 + 脚本

scripts/                   自检脚本
```

`development/` 再分一层，因为两端流程几乎不重合。跨端流程（协议、分支、自测）留在根目录——放进子目录的话，做客户端的人不会去翻服务端目录，最后两边各做一套。

## 流程和标准不是一回事

这是最容易混的一点，也是这套东西能不能复用的关键：

| | 流程 | 标准 |
|---|---|---|
| 回答 | 怎么走：先做什么、产出什么 | 什么算对：命名、结构、格式 |
| 例子 | 接切图 → 核对参数表 → 替换控件 → 自检 | 控件节点用 `Btn-` 前缀，根坐标归零 |
| 换个引擎 | 照样成立 | 作废 |
| 放哪 | `core/` `design/` `development/` `product/` | `profiles/` |

举个具体的：`development/client/ui-implementation.md` 讲「接切图到上线」这条路径（流程）；控件怎么命名、Prefab 层级怎么摆，在 `profiles/cocos-client/`（标准）。

## 一个流程长什么样

每个流程 `.md` 固定六段，顺序不要调。模板见 `_skeleton.md`：

1. **触发条件** — 什么时候该启动
2. **输入** — 开始前必须拿到什么，缺了怎么办
3. **步骤** — 执行顺序，每步一个动作
4. **产出** — 交付物、位置、格式
5. **验收** — 什么算做完
6. **常见坑** — 踩过的，写下来避免重犯

六段里最有价值的是**输入**和**常见坑**。步骤谁都会写，但「上游没给参数表就开工」这类教训，不写下来每次都会重犯。

## 索引是唯一入口

`INDEX.md` 按「任务特征」关键词索引，AI 拿到任务先查它再决定读哪篇。

索引要短（80 行内），因为每次任务都会读；细节都在具体文件里。索引一旦写成流水账，等于把全库加载回来。

改了流程却不改索引，是最常见的腐坏方式。所以有 `scripts/check-index.py`——比对索引与磁盘，报断链、遗漏、状态过期。

## 自检脚本

```bash
python3 scripts/check-index.py                        # 索引一致性（任何项目都跑）
python3 scripts/check-assets.py     [客户端根目录]     # 资源与映射表三方比对
python3 scripts/check-prefab.py     [客户端根目录]     # Prefab 结构、几何、命名
python3 scripts/check-prefab-binding.py [客户端根目录] # @property 与 Prefab 绑定
```

后三个不写死路径，按「命令行参数 > `WORKFLOW_CLIENT_ROOT` > `profiles/*/local.json`」找工程，找不到就报错退出，不会拿别的项目的数凑。

**`check-assets.py`** 抓「映射表指向不存在的文件」——调用的那一刻才崩，编辑器里一切正常。

**`check-prefab-binding.py`** 守最容易静默失效的一环：组件字段以「字段名 = key」存储，改了字段名却不同步 Prefab，槽位变 `null`，运行时不报错，直到访问它才崩。

**`check-prefab.py`** 守 Prefab 自己的几何与结构：根节点被拖偏、九宫格忘了改 `CUSTOM`、同一组件挂两遍。这些都不报错，只是"看着不对"，人眼查不出来。

## 加一个流程

```bash
cp _skeleton.md core/新流程名.md     # 通用方法
cp _skeleton.md design/新流程名.md   # 某职能的流程
```

写完回 `INDEX.md` 对应分区加一行，跑 `python3 scripts/check-index.py`。

先看 `core/spec-writing.md`：每条规则要能说出违反后的**具体现象**，说不出来的删掉。判断文档该放哪层，用同一个问题——换技术栈还成立吗。

## 换项目 / 换技术栈

**同技术栈换项目**——只换 `profiles/cocos-client/baseline.md`：

```bash
cp profiles/cocos-client/_template.md profiles/cocos-client/baseline.md   # 按表填事实
cp profiles/cocos-client/local.example.json profiles/cocos-client/local.json
# 填 client_root，跑三个脚本，把输出填进基线的「规模」和「存量」
```

三篇规范一个字不用改——它们只引用基线，不复制数字。

**换技术栈**——在 `profiles/` 下新建目录，照 `cocos-client/` 的结构放标准、基线、脚本，回 `INDEX.md` 加一节。上层 `core/`、`design/`、`development/`、`product/` 全部不动。

细节见 `profiles/README.md`。

## 和技能仓库的关系

这里写的是**人能读的流程**：能评审、能贴进周会。
`~/git/workbuddy-skills` 里是**AI 能执行的版本**：`SKILL.md` 格式，带 frontmatter 和 allowed-tools。

一个流程通常先在这里跑通、改顺，再压缩成 skill。顺序别反——没跑通的流程写成 skill，只会让它更稳定地犯错。
