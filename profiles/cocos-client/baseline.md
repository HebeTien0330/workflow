# 基线 · Cocos 2D 客户端

> 采集日期：2026-12-02　采集方式：脚本输出 + 人工核对
> 这是本仓库自带的一个**实例**。它证明三篇规范在真实工程上跑得通，也提供一套可对照的参照值。
> 换项目时不必改它，复制 `_template.md` 另建一份即可。

## 一、工程身份

| 项 | 值 | 从哪看 |
|---|---|---|
| 引擎 | Cocos Creator 3.8.5 | `package.json` → `creator.version` |
| 类型 | 2D UI（无 3D 场景节点） | 场景里只有 `Canvas` / `Camera` |
| 设计分辨率 | 1344 × 750 | `settings/v2/packages/project.json` → `general.designResolution` |
| 适配方式 | 等比缩放，一套图适配所有屏幕 | 见 `asset-spec.md` 第九节 |
| 工程根 | `<本机绝对路径>` | `local.json` |
| 脚本语言 | TypeScript | `assets/script/**/*.ts` |

## 二、目录约定

```
assets/
├── script/
│   ├── core/        基础设施：auth / box / common / event / logger
│   │                monitor / network / storage / timer
│   ├── module/      业务界面：arena / bag / common / component / effect
│   │                lobby / player / practice
│   ├── config/      常量与配置
│   └── @type/       类型声明
└── resources/
    ├── prefabs/     arena / bag / common / component / main / practice / start
    ├── images/      A-arena / B-background / B-bag / C-common / F-font
    │                G-grid / I-icon / L-lobby / R-role / S-start / p-practice
    ├── json/        resourcesMap.json（key → 路径）
    ├── tables/      配置表
    └── scene/       SceneMain / SceneStart
```

## 三、三条核心机制

三篇规范里的每条规则，追到底都是这三条链之一。**换项目时先读自己的代码确认这三条，再决定规则要不要改。**

### 3.1 资源加载：缺 key 直接 throw

```
配置表 icon 字段 / 代码字符串字面量
        ↓
ResourceManager.loadSprite(key) · loadPrefab(name)
        ↓
resourcesMap.json[key] → 相对路径
        ↓
缺 key：抛异常（不返回 null、不返回空图）
```

- 映射表由 `tools/genImagePathMap.py` 从磁盘扫出，也可手改；两者不一致时会漂。
- **派生规则**：新增资源必须登记 map，否则运行时崩；改名必须同时改 map 的 key 和路径。
- 反例价值：静态引用（Prefab 按 uuid 引用）不查 map。所以「没登记 map 的图」能在编辑器里正常显示，只在代码按 key 取它时才炸。这个缺口正是 `asset-spec.md` 里 `S-start` 那 25 张图的隐患。

### 3.2 界面创建：只挂载，不排版

```
UIManager.create(name)
        ↓ 按名字前缀分派
Panel* → Canvas/PanelLayer　Toast* → 顶层　Widget* → 指定 parent
        ↓
loadPrefab → instantiate → addChild → active = true
        ↓
不设 position、不设 size、不设 anchor、不设 scale
```

- **派生规则**：根节点的几何只能在 Prefab 里定死，代码没有补救机会。
- 前缀不匹配时返回 `undefined`，不报错。所以类名和文件名对不上，表现是「界面不出现」，不是异常。

### 3.3 依赖获取：全局容器

```
Box.get(XxxManager)  → 已经注册的实例
Box.add(instance)    → 在入口脚本里注册一次
```

- 派生规则：组件之间不互相持有引用，一律走 `Box`；跨组件通信靠事件，不靠字段。

## 四、命名约定

| 对象 | 规则 | 例子 |
|---|---|---|
| 场景 | PascalCase，`Scene<用途>` | `SceneMain`、`SceneStart` |
| 预制体 | PascalCase，`Panel*` / `Widget*` 前缀 | `PanelBag`、`WidgetWaiting` |
| 图片 | `<前缀>-<模块>-<名字>` | `A-arena-add`、`C-common` 下 `C-clock` |
| 类 / 文件 | PascalCase，两者同名 | `WidgetWaiting.ts` → `WidgetWaiting` |
| 节点 | camelCase，按用途带前缀 | `btnClose`、`imgLoading`、`txtName` |

`Panel*` / `Widget*` 不只是命名习惯，是 3.2 的分派依据。改名会直接切到另一条挂载分支。

## 五、实测规模

| 项 | 数量 | 命令 |
|---|---|---|
| 脚本文件 | 54 | `find assets/script -name "*.ts" \| wc -l` |
| 脚本行数 | 5524 | `find assets/script -name "*.ts" \| xargs cat \| wc -l` |
| 组件类（`@ccclass`） | 30 | `grep -rl "@ccclass" assets/script \| wc -l` |
| `@property` 声明 | 127 处，其中 29 个脚本的 105 个字段被绑定脚本校验 | `check-prefab-binding.py` |
| 预制体 | 23 | `find …/prefabs -name "*.prefab" \| wc -l` |
| 预制体节点 | 290，最大层级 5 | `check-prefab.py` |
| `cc.Button` | 0（点击全走代码 `node.on`） | `check-prefab.py` |
| 图片 | 170 | `find …/images -name "*.png" \| wc -l` |
| 映射表条目 | 193（170 图 + 23 Prefab，全量登记） | `check-assets.py` |
| `tween` 调用 | 8 处，全部存 `Tween<` 引用可停 | `grep -rn "tween(" assets/script` |
| `try/catch` | 15 处，全部在 `core/` 的 IO 边界 + `NetworkUI` | `grep -rn "try {" assets/script` |
| `schedule` / `setTimeout` | 12 / 13，**全部在 `core/`**，业务层 0 | `grep -rn "schedule(\|setTimeout" assets/script` |
| 引擎组件（Prefab 内） | `BlockInputEvents` 10、`Mask` 4、`ProgressBar` 4、`EditBox` 3、`ScrollView` 2 | 解析 `.prefab` 的 `__type__` |

## 六、存量问题索引

只指位置，不复述内容。判据统一是**会不会在运行时出错**。

| 类别 | 位置 | 当前状态 |
|---|---|---|
| 代码 | `code-spec.md` 第十八节 | 已清理 `WidgetProgressBar2.ts`；`@property` 类型收紧 8 处；tween 未停 4 处、`removeAllChildren` 2 处、裸字符串事件 1 处均已修 |
| 资源 | `asset-spec.md` 第十三节 | 0 条硬错误、0 条告警；22 张可删候选；品质 7 超范围（代码已兜底，待策划定档） |
| 预制体 | `prefab-spec.md` 第十七节 | 0 条硬错误、11 条告警（全是放大拼尺寸 + 1 处动态赋图）、10 条提示 |
| 命名 | 同上两篇 | `A-fouce.png` / `A-modeFouce.png` 拼写待改（P3） |

三篇规范的「存量」章节写的是这份快照下的判断。**新项目的基线里，这三节应该全是空的**——不是规范要求你有缺陷，而是这个工程当时确实有。

## 七、采集命令

```bash
cp local.example.json local.json   # 首次

python3 scripts/check-assets.py            # 资源与映射表
python3 scripts/check-prefab.py            # 预制体结构
python3 scripts/check-prefab-binding.py    # @property 绑定
python3 scripts/check-index.py             # 索引自身
```
