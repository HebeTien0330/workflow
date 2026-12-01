# development — 开发工作流

开发分两端，流程基本不重合，所以在这一层再拆一次。

```
development/
├── protocol-change.md      跨两端：协议改动
├── feature-branch.md       跨两端：分支与合并
├── self-test.md            跨两端：提测自测
├── client/                 前端 · 客户端
└── server/                 后端 · 服务端
```

## 归类规则

一个流程该放根目录还是子目录，看它**改动面**：

- 只动客户端（UI 实现、图集、热更、出包）→ `client/`
- 只动服务端（业务模块、数据表、部署、压测）→ `server/`
- 必须双端一起动（协议、分支规范、联调自测）→ 留在根目录

放错地方的代价：放在子目录里的跨端流程，做客户端的人不会去翻服务端目录，反之亦然，最后两边各做一套。

## 根目录的跨端流程

| 流程 | 文件 | 状态 |
|---|---|---|
| 协议改动 | `protocol-change.md` | 已写 |
| 功能分支与合并 | `feature-branch.md` | 待写 |
| 提测自测清单 | `self-test.md` | 待写 |

## 共同约束

- **双端同源**。协议、配置、常量表以服务端为准，客户端不另起一份。
- **改动前先看影响面**。老版本客户端还在线上跑，任何字段变更都要判断兼容。
- **自测通过才提测**。提测不是「请帮我测」，是「我确认没问题，请复核」。

## 新增流程

```bash
# 在仓库根执行
cp _skeleton.md development/client/新流程名.md    # 前端
cp _skeleton.md development/server/新流程名.md    # 后端
cp _skeleton.md development/新流程名.md           # 跨两端
```

写完回 `INDEX.md` 对应分类登记一行。
