# INDEX — 流程索引

> 唯一入口。每行一条：任务里出现左列的词，就去读右列那份文件。
> 改流程文件时必须同步改这里，跑 `python3 scripts/check-index.py` 校验。

## 使用规则

1. 只按左列关键词匹配，不要通读整张表就下结论。
2. 命中多条时选**最具体**的一条，不要合并多篇一起读。
3. 一条都没命中 → **不要套用任何流程**，按通用能力直接做。
4. 状态为「待写」的，说明流程尚未沉淀，按通用能力做，不要凭空编造步骤。
5. 一次任务最多读 2 篇，超过说明任务该先拆。

## 设计

| 任务特征 | 文件 | 状态 |
|---|---|---|
| 切图、散图、2x、九宫格、参数表、UI 交图、资源导出 | `design/ui-slice-handoff.md` | 已写 |
| 命名、文件名规范、前缀、下划线、路径约定 | `design/asset-naming.md` | 待写 |
| 锚点、边距、控件参数、引擎配置、Atlas | `design/cocos-param-sheet.md` | 待写 |
| 走查、还原度、像素对不齐、视觉验收 | `design/ui-walkthrough.md` | 待写 |

## 开发

| 任务特征 | 文件 | 状态 |
|---|---|---|
| 协议、字段、msg id、pb、双端同步、兼容 | `development/protocol-change.md` | 已写 |
| 分支、合并、冲突、code review、回滚 | `development/feature-branch.md` | 待写 |
| 提测、自测、回归、冒烟、用例 | `development/self-test.md` | 待写 |
| 打包、出包、版本号、热更、渠道包、Jenkins | `development/build-release.md` | 待写 |

## 产品

| 任务特征 | 文件 | 状态 |
|---|---|---|
| 需求评审、要不要做、范围、五个问题 | `product/requirement-review.md` | 已写 |
| 排期、里程碑、人力、延期、砍需求 | `product/version-plan.md` | 待写 |
| 验收、上线检查、提审、公告 | `product/acceptance.md` | 待写 |

## 维护

```bash
# 校验索引与文件是否一致
python3 scripts/check-index.py

# 新增流程
cp _skeleton.md design/新流程名.md
# 然后回来加一行
```
