# INDEX — 流程索引

> 唯一入口。每行一条：任务里出现左列的词，就去读右列那份文件。
> 不是流程，是「什么算对」的标准——在最后一节，按技术栈加载。

## 使用规则

1. 先读 `AGENTS.md`（协议），再用这张表找具体流程。**这两步的顺序不要反。**
2. 只按左列关键词匹配，不要通读整张表就下结论。
3. 命中多条时选**最具体**的一条，不要合并多篇一起读。
4. 一条都没命中 → **不要套用任何流程**，按通用能力直接做，也不要临时编一套步骤。
5. 状态为「待写」的，说明流程尚未沉淀，按通用能力做，不要凭空补步骤。
6. 一次任务最多读 2 篇，超过说明任务该先拆。
7. 命中的文档里出现「基线」「现状」「N 个」这类数字时，先看对应 `profiles/` 的基线。**那是某个项目的快照，不是标准值。**
8. 最后一节的「技术栈标准」只在任务明确涉及该技术栈时才读。做设计、写后端时不要读它。

## 通用流程（`core/`）

任何项目、任何职能都要走的部分。不含技术名词。

| 任务特征 | 文件 | 状态 |
| --- | --- | --- |
| 接到任务、需求不清楚、定义完成标准、定范围、判断任务类型 | `core/task-intake.md` | 已写 |
| 改代码前、看现状、找先例、查引用方、评估影响面、列假设 | `core/before-change.md` | 已写 |
| 验证、自测、证明改对了、回归、复现步骤、能不能交付 | `core/verify.md` | 已写 |
| 交付说明、写总结、提交信息、报告改了什么 | `core/deliver.md` | 已写 |
| 写规范、加规则、定判据、文档腐坏、规则和事实怎么分 | `core/spec-writing.md` | 已写 |

## 设计

| 任务特征 | 文件 | 状态 |
| --- | --- | --- |
| 切图、散图、2x、九宫格、参数表、UI 交图、资源导出 | `design/ui-slice-handoff.md` | 已写 |
| 切图包命名、交付包结构、交付清单、设计稿导出文件名 | `design/asset-naming.md` | 已写 |
| 锚点、边距、控件参数、引擎配置、Atlas | `design/cocos-param-sheet.md` | 待写 |
| 走查、还原度、像素对不齐、视觉验收 | `design/ui-walkthrough.md` | 待写 |

## 开发 · 跨前后端

| 任务特征 | 文件 | 状态 |
| --- | --- | --- |
| 协议、字段、msg id、pb、双端同步、兼容、联调 | `development/protocol-change.md` | 已写 |
| 分支、合并、冲突、code review、回滚 | `development/feature-branch.md` | 待写 |
| 提测、自测、回归、冒烟、用例 | `development/self-test.md` | 待写 |

## 开发 · 客户端（流程）

| 任务特征 | 文件 | 状态 |
| --- | --- | --- |
| UI 实现、接切图、控件替换、UI 还原、场景挂载、界面搭建 | `development/client/ui-implementation.md` | 待写 |
| 资源加载、预加载、释放、图集合并、Atlas、内存、DrawCall、卡顿 | `development/client/asset-loading.md` | 待写 |
| 热更、bundle、资源版本、MD5、下载更新 | `development/client/hot-update.md` | 待写 |
| 出包、渠道包、Jenkins、签名、安装包、模拟器、真机 | `development/client/build-release.md` | 待写 |

## 开发 · 服务端（流程）

| 任务特征 | 文件 | 状态 |
| --- | --- | --- |
| 业务模块、接口实现、逻辑服、定时任务 | `development/server/logic-module.md` | 待写 |
| 数据表、建表、字段、迁移、索引、回滚脚本 | `development/server/db-migration.md` | 待写 |
| 部署、上线、灰度、扩容、宕机、回档 | `development/server/deploy.md` | 待写 |
| 压测、并发、QPS、响应时间、容量 | `development/server/stress-test.md` | 待写 |

## 产品

| 任务特征 | 文件 | 状态 |
| --- | --- | --- |
| 需求评审、要不要做、范围、五个问题 | `product/requirement-review.md` | 已写 |
| 排期、里程碑、人力、延期、砍需求 | `product/version-plan.md` | 待写 |
| 验收、上线检查、提审、公告 | `product/acceptance.md` | 待写 |

## 技术栈标准（`profiles/`）

**这些是「什么算对」，不是「怎么走」。** 只有任务明确涉及该技术栈时才读；任务只要求走流程时不要读。

### Cocos Creator 3.x 客户端

| 任务特征 | 文件 | 状态 |
| --- | --- | --- |
| 写代码、命名、异步、isValid、日志、事件订阅、类型、格式、分层、tween、动画、定时器、节点销毁、try/catch | `profiles/cocos-client/code-spec.md` | 已写 |
| 资源命名、目录、前缀、改名、map 映射、map 登记率、格式、尺寸 | `profiles/cocos-client/asset-spec.md` | 已写 |
| Prefab 组装、节点层级、根节点、节点命名、九宫格、Widget 适配、Layout、按钮结构、嵌套预制体、ScrollView、Mask、EditBox、ProgressBar、遮罩、BlockInputEvents | `profiles/cocos-client/prefab-spec.md` | 已写 |
| 工程规模、设计分辨率、目录约定、加载链、界面创建、命名约定、存量清单 | `profiles/cocos-client/baseline.md` | 已写 |

### 新增技术栈

在 `profiles/` 下建目录，照 `profiles/cocos-client/` 的结构放标准、基线和脚本，然后回来加一节。判断某个东西该不该进这里：**换个技术栈还成立吗？** 成立放上层。

## 维护

```bash
python3 scripts/check-index.py                 # 索引与文件是否一致
cp _skeleton.md design/新流程名.md              # 新增流程，然后回来加一行
```

改流程文件必须同步改这里。不同步是这套东西最常见的腐坏方式。
