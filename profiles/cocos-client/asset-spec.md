# 资源规范

> 适用范围：Cocos Creator 3.x 项目的 `assets/resources/`。**规则跨项目通用；前缀字母表属于基线，可以整体换掉。**
> 定位：**规范**，不是流程。随时查，不需要触发。
> 数字来源：`baseline.md`（2026-12-02 实测：169 图 + 23 预制体，映射表 160 条）。

**怎么读这篇**：文中「现状」「现在」一律指基线快照，用来证明规则不是空谈，**不是标准值**。第一节是机制，后面是命名。机制讲「加载链怎么走」——这条链决定了所有命名规则，换个项目只要重新确认这条链，规则大概率原样成立。命名部分的**字母前缀表**是单个项目的约定，属于基线：`A`/`B`/`C` 各代表什么没有普适性，但「前缀要能表达归属」「一个前缀只对一个目录」「新模块从空闲字母取」这三条是规则。

全文的规则都从一个问题推出来：**资源是怎么被加载的**。先讲机制，再讲命名，否则规则记不住。

## 一、加载机制

这一节是前提。命名、前缀、目录、map，所有约束的成因都在这里。

### 唯一入口

`script/core/common/ResourceManager.ts`，全局单例，三个行为：

1. 首次调用时异步载入 `json/resourcesMap.json`，之后所有 `loadSprite` / `loadPrefab` 都查这张表
2. **查不到直接抛错**，不是返回 null：`throw new Error('Resource key not found: xxx')`
3. 加载结果进 LRU 缓存，上限 100 条，超出按最久未用 `resources.release` 释放

```ts
Box.get(ResourceManager).loadSprite(config.icon)        // key 来自配置表
Box.get(ResourceManager).loadSprite(item.icon)          // key 来自配置表
Box.get(ResourceManager).loadPrefab("WidgetRoomItem")   // key 是代码字面量
```

全工程**没有**按路径拼字符串加载的写法（已全量搜索确认）。走 `resources.load` 的只有 `TableManager` 读配置表，不读图片。这条结论很重要：改名时只需要同步 map，不需要改代码。

### key 就是文件名

160 条映射，key 与文件名不一致的 **0 条**。这是既有约定，现在固化为规则：

```
"B-gradeBrown": "images/B-bag/B-gradeBrown"
 └─ key           └─ 路径，不带扩展名
```

推论两条，都容易踩：

- **图片和预制体共用同一个名字空间**。`loadSprite` 和 `loadPrefab` 查的是同一张表，所以不能存在同名资源。
- **key 是唯一契约**。`loadSprite` 认的是 key，不是文件。改了文件名而没改 key，代码照样能找到「B-gradeBrown」这个名字，但路径指向的文件已经不在了。

### 表里存的是 key

`entrance.json`、`function.json`、`item.json`、`role.json`、`const.json` 的图标字段存的都是 key：

```json
"icon": "L-lobbyIcon1"                    // entrance.json
"image": "R-Architect-icon"               // role.json
"ITEM_QUALITY": { "1": "B-gradeBrown" }   // const.json
```

所以「新增一张图」的真实动作是**三处对齐**：加文件 → 加 map 条目 → 表里填 key。少任何一处，崩在运行时，而且要到打开那个界面才暴露。

### 三种引用，只有一种怕改名

| 引用方式 | 存什么 | 改名后果 |
|---|---|---|
| 预制体里拖上去 / 场景里摆的节点 | uuid | 安全，编辑器自动跟上 |
| 代码或表按 key 取 | 名字 | **断，且只在运行时暴露** |
| `.fnt` 位图字体引用的贴图 | 文件名 | 安全，但文件不能删 |

## 二、现状盘点

**这一节是基线快照。** 换项目时整表替换，判断方法不变：跑一次 `check-assets.py`，它给出的四列和这张表一致。

| 目录 | 图片 | 进 map | 仅静态引用 | 无引用 |
|---|---|---|---|---|
| `A-arena` | 23 | 23 | 0 | 0 |
| `B-background` | 8 | 8 | 0 | 0 |
| `B-bag` | 18 | 18 | 0 | 0 |
| `C-common` | 29 | 25 | 1 | 3 |
| `F-font` | 1 | 0 | 1 | 0 |
| `G-grid` | 7 | 7 | 0 | 0 |
| `I-icon` | 2 | 2 | 0 | 0 |
| `L-lobby` | 17 | 17 | 0 | 0 |
| `R-role` | 31 | 31 | 0 | 0 |
| `S-start` | 25 | 0 | 21 | 4 |
| `p-practice` | 8 | 4 | 1 | 3 |
| **合计** | **169** | **135** | **24** | **10** |

三个结论，都影响后面怎么写：

**一、map 实际上是「全量登记」，不是「按需登记」。** 除 `S-start` 外，每个模块的图全部登记了。但 160 条里有 **89 条**在配置表和代码里都搜不到 key——它们只被预制体静态引用，登记是多余的。真正被代码/表按 key 加载的只有 71 条（表 51 + 代码字面量 20）。

**二、`S-start` 一条都没登记。** 25 张图全靠预制体静态引用。这是隐患：哪天表里写一个 `"icon": "S-btnLogin"`，运行时立刻抛 key not found。

**三、登记口径不统一，比登记多了更危险。** 新人看 `A-arena` 学会「全部登记」，看 `S-start` 学会「不用登记」，两种做法都能找到先例。

## 三、目录结构

```
assets/resources/
├── images/          按模块分，目录名 = <大写字母>-<模块名>
├── prefabs/         按模块分，目录名 = <小写模块名>
├── scene/           场景
├── json/            resourcesMap.json
└── tables/          配置表
```

图片目录 `A-arena`，预制体目录 `arena`，同一套模块划分、大小写不同。这是现状，跟着走，不要自创第三种写法。

图片模块目录**必须大写字母开头**。当前 `p-practice` 是小写，属于历史遗留，新增不要模仿。

### 目录边界就是将来的分包边界

计划后续分包，`images/` 下每个模块目录将来大概率对应一个 bundle：

- **不要建「临时」「杂项」「test」目录**，它们会变成一个谁也不敢删的包
- 新增目录先想清楚归哪个分包，想不清就先放进最接近的现有模块
- 目录一旦被当作加载单元，再拆分就要改路径，而改路径必须改 map

## 四、图片命名

### 格式

```
<前缀>-<名称>[-<变体>].png
```

三段，连字符连接，扩展名小写。

```
C-btnGreen.png              前缀 C + 名称 btnGreen
C-btnGreen-Press.png        加状态后缀
R-Architect-icon.png        加用途后缀
```

### 前缀与目录一一对应

规则三条，与具体字母无关：

1. 前缀决定文件归哪个模块，**必须和目录首字母一致**——看到文件名就知道去哪个目录找。
2. 一个前缀只对一个目录，不共用。同字母出现在两个目录（下面 `B` 就是），说明分类出问题了。
3. 新模块从空闲字母里取，取完登记回这张表，别临时造后缀。

下面这张表是**基线项目的分配现状**，换项目整体替换。第四列是按 `resourcesMap` 核对出来的**未登记数**——它就是缺口本身，比文件数有用：

| 前缀 | 目录 | 文件数 | 未进 map | 备注 |
|---|---|---|---|---|
| `A` | `A-arena` | 23 | 0 | 其中 `add.png` 没有前缀，key 就叫 `add` |
| `B` | `B-background` | 8 | 0 | **前缀冲突，整改中，见第五节**；map 里有 1 条指向已删文件 |
| `B` | `B-bag` | 18 | 0 | 保留 |
| `C` | `C-common` | 29 | **4** | `C-btnReturn`、`C-clock`、`C-timeLine`、`C-timeLineBg` |
| `F` | `F-font` | 1 | 1 | 位图字体贴图，**本就不用进**，见第七节 |
| `G` | `G-grid` | 7 | 0 | |
| `I` | `I-icon` | 2 | 0 | |
| `L` | `L-lobby` | 17 | 0 | |
| `P` | `p-practice` | 8 | **4** | `P-lose`、`P-settleBg`、`P-timeBg`、`P-win`；目录待改大写 |
| `R` | `R-role` | 31 | 0 | |
| `S` | `S-start` | 25 | **25** | 整个目录没登记 |

**已占用**：`A B C F G I L P R S`
**预留给整改**：`D`
**空闲**：`E H J K M N O Q T U V W X Y Z`

新增模块必须从空闲字母取，取完登记回这张表。

### 名称

**PascalCase**，从第二个词起首字母大写，2–4 段：

```
✅ btnGreen   centerBg   expBarBg   gradeBlue
❌ btn_green  btn-green  Btngreen   btn_green_big
```

超过 4 段说明这个元素该拆，或者该用预制体而不是单图。

### 状态与变体后缀

状态用**语义词**，不用数字：

| 后缀 | 含义 |
|---|---|
| 无 | 默认态 |
| `-Press` | 按下 |
| `-Focus` | 选中/焦点 |
| `-Gray` | 置灰不可用 |
| `-Hover` | 悬停 |

**数字只允许表达「并列序列」，不允许表达「另一个版本」**：

```
✅ A-mode1 / A-mode2              两种模式，地位平等
✅ L-expLine1 / L-expLine2        两条装饰线
❌ C-btnGreen-2                   第二个绿色按钮——它叫什么？
```

判断方法：把数字换成字母，语义是否还成立。`mode1` → `modeA` 成立，是序列；`btnGreen-2` → `btnGreen-B` 说不通，是模糊变体，应该给它一个真名。

**一条现状提醒**：按钮的按压态和置灰态当前**不是用图实现的**。置灰走 `utils.ts` 的 `setGray`，切 `ui-sprite-gray-material` 内置材质；`PanelStart` 里也没有 `cc.Button`（用的是自定义组件），没有配 pressedSprite。所以 `S-btnLoginPress`、`S-btnLoginGray`、`S-btnGuestPress` 是旧方案残留，不是漏接。新增按钮不要再导这两种状态图，除非确认改成上图方案。

## 五、B 前缀整改

`B` 被 `B-background` 和 `B-bag` 共用，是当前唯一的硬冲突：搜 `B-bag` 会同时带出背景图，合图和分包都没法按前缀分组。

核对内容后发现，实际问题是**两个**：

| 目录 | 文件 | 实际情况 |
|---|---|---|
| `B-background` | 8 | 其中 `B-bagBg` 是背包底板，放错了目录 |
| `B-bag` | 18 | 前缀正确 |

所以整改分两步，比单纯换前缀更彻底：

```bash
cd assets/resources/images

# 第一步：B-bagBg 归位到 B-bag（它是背包资源）
mv B-background/B-bagBg.png      B-bag/
mv B-background/B-bagBg.png.meta B-bag/

# 第二步：B-background 剩下 7 个改 D 前缀
for f in B-background/B-*; do
  base=$(basename "$f")
  mv "$f" "B-background/D-${base#B-}"
done
mv B-background D-background
```

改完 `json/resourcesMap.json` 的 8 条 value：

```
B-bagBg               images/B-background/B-bagBg   ->  images/B-bag/B-bagBg
B-FightInfoBg         images/B-background/...       ->  images/D-background/...
B-arenaBg1 / B-glass / B-loadingBg1 / B-lobbyBg / B-lobbySky / B-screenDimmed  同上
```

**为什么安全**：这 8 个文件全部同时被预制体静态引用（`PanelBag`、`PanelLobby`、`PanelPracticeGame`、`WidgetNetworkError` 等）。改名只动文件名，**meta 内容不动，uuid 不变**，静态引用自动跟上。全工程也没有拼路径加载的代码，所以不需要改任何 `.ts`。

**两个必须知道的坑**：

1. `.png` 和 `.png.meta` 必须**同名一起改**。只改 png，编辑器会当成删了旧图加了新图，uuid 变，预制体全丢图。
2. **转格式不能用改名做到**。`B-glass.jpg` 在 `PanelPracticeGame` 里有静态引用，把 jpg 转成 png 等于删一个建一个，uuid 会变、引用会断。要转就在编辑器里用「替换贴图」的方式，或者接受重新指定。

改完跑自检（第十二节），确认 `[悬空]` 和 `[前缀与目录不符]` 都清零。

## 六、预制体命名

`<类型><模块><用途>.prefab`，PascalCase。

| 类型前缀 | 用途 |
|---|---|
| `Panel` | 全屏面板，独占一层 |
| `Widget` | 局部组件，可嵌入 |
| `Item` | 列表项，会被复用多个 |

```
PanelArena.prefab          竞技场主面板
WidgetRoomItem.prefab      房间列表项
WidgetPopup.prefab         通用弹窗
```

这套命名项目里执行得很好，保持即可。23 个预制体全部已登记 map，一一对应。

## 七、什么资源要进 map

**当前结论：全量登记。** 新增图片默认加一条，不管它是不是走 key 加载。

理由是不对称的代价：

| 做法 | 出错的后果 |
|---|---|
| 漏登记，后来有人按 key 用它 | 运行时抛 key not found，崩在打开界面那一刻 |
| 多登记，实际只被预制体静态引用 | 多一行 json，只让改名时多同步几条 |

前者是线上问题，后者是维护成本。选前者。

判断依据（决定「这张图会不会被按名字取」）：

```
它的名字会不会出现在 tables/*.json 或 .ts 里？
  会  -> 必须进 map，且必须和 key 完全一致
  不会 -> 仍然进 map，作为兜底
```

反例是 `S-start`：25 张图一条没登记，靠「反正都在预制体里」撑着。这种做法在单模块能活，一旦表里引用就崩。**这一条需要补齐**，见第十三节。

### 当前的登记缺口

按目录核对（160 条 map ↔ 192 个资源 + 23 个 Prefab，2026-12-02）：

| 目录 | 文件 | 未登记 | 说明 |
|---|---|---|---|
| `S-start` | 25 | **25** | 整个目录没进 map |
| `C-common` | 29 | **4** | `C-btnReturn`、`C-clock`、`C-timeLine`、`C-timeLineBg` |
| `p-practice` | 8 | **4** | `P-lose`、`P-settleBg`、`P-timeBg`、`P-win` |
| `F-font` | 1 | 1 | 位图字体贴图，由 `BitmapFont` 按 uuid 引用，**本来就不该进** |
| 其余 8 个目录 | 118 | 0 | |

`S-start` 显眼，但 `C-common` 那 4 张更危险：`C-btnReturn` 这个名字看起来就像按钮在用的，实际上 map 里没有——哪天有人写 `loadSprite("C-btnReturn")`，崩在打开界面的那一刻。**名字像被引用 ≠ 已经登记。**

`F-font` 那一张是唯一的合法例外：字体贴图由字体资源间接引用，按 key 取不到也不需要取。除它之外，"全量登记"没有第二个例外。

## 八、改名会断什么

### 静态引用——改名安全

预制体里拖上去的贴图存的是 uuid。在编辑器里改名，或手工同时改 png 和 meta（内容不动），引用自动跟上。

### 走 map 的 key 加载——改名必断

map 存的是**路径**。改文件名或移目录必须同步改 value，否则运行时才报错，而且报错只说 key not found，不告诉你 map 哪条过期了。

**规则：动完文件立刻改 map，不要留到「等会儿一起改」。**

### 改名前检查清单

```bash
# 1. 这个文件被哪些预制体静态引用（有输出就是 uuid 在保护它，改名安全但别改 meta）
# 2. 这个 key 有没有进 map
# 3. map 里有没有别的 key 指向同一路径（共用路径的情况）
```

第 3 条容易漏：两个 key 指向同一个文件时，改名只改一条，另一条就悬空了。

### 现存 2 条悬空

```
B-backgroundImage-1 -> images/B-background/B-backgroundImage-1
C-ageLimit          -> images/C-common/C-ageLimit
```

指向的文件已不存在。不用就不会出事，但谁用到就是运行时崩溃。随 B 前缀整改一起清掉。

## 九、格式、尺寸与适配

### 格式

**只收 PNG。** `B-glass.jpg` 是唯一例外，不要再增加。JPG 的块状压缩痕在 UI 平铺、半透明叠加时很明显。

### 适配：等比缩放

项目按 1344×750 设计，一套图等比缩放适配所有屏幕。对资源有硬要求：

- **全屏背景必须出血**。宽度超过设计稿，否则宽屏两侧露黑边。`B-lobbyBg` 2180×613 就是出血思路，是对的。
- **需要拉伸的元素做九宫格**。按钮、面板底板、分割线不设 border，缩放后必然变形。切图侧只要把 border 留出来，`sizeMode` 和 `type` 的配对在 `prefab-spec.md` 第五节。
- **不要做像素精确对齐的装饰**。等比缩放下 1px 描边会变成 1.3px 或 0.8px，追求像素对齐必然失效。
- **文字用位图字体或引擎文本**，不要把整段文字烤进图里，缩放后会糊。

### 尺寸

- **不强行对齐 2 的幂**。231×78、272×324 这类符合 UI 实际需要，没必要凑 256。
- **单边不超过 2048**。超过要降采样或分段，移动端纹理的常见上限。
- **同功能密度一致**。一个按钮 231×78，同类按钮不要出现 300×100。

## 十、合图与分包

两个都还没做，但已经决定了目录和前缀怎么写。

### 合图

计划按模块合图。为了将来能顺利合，现在要保证：

- 同一模块的图放同一目录，**不要跨目录引用**
- 前缀与目录严格一一对应（这正是 B 前缀必须整改的原因）
- 状态图放一起且后缀一致，合图后靠区域名定位，命名乱就找不到

合图后 map 的 value 会从 `images/xxx` 变成图集内的区域名，**那时 map 会全量重写一次**。所以现在不必为将来合图调整 map 结构，只要保证文件名可预测。

### 分包

- 每个模块目录 = 一个 bundle = 一个加载单元
- 跨 bundle 引用会拖慢首次加载，尽量让引用留在同模块内
- `C-common` 会变成几乎所有包都依赖的包，**控制它的大小**（现在 29 张，是最大的公共目录）

## 十一、新增一张图的完整动作

1. 放进对应模块目录，命名 `<前缀>-<名称>.png`
2. 在 `json/resourcesMap.json` 加一条 `"<名称>": "images/<目录>/<名称>"`
3. 表里要用就填同一个 key（`icon` / `image` 字段）
4. 打开 Cocos 编辑器，确认 import 无报错
5. 跑本仓库的自检：`python3 <workflow>/scripts/check-assets.py`

第 2 步最容易省，省了当时也不会报错——因为没人按 key 取它。等到三个月后有人加配置引用，才崩。

## 十二、自检

```bash
# <workflow> 指本仓库根目录；脚本按 参数 > 环境变量 > local.json 找工程
python3 <workflow>/scripts/check-assets.py
```

六类检查，按严重程度分三档：

| 档位 | 检查内容 | 现状 |
|---|---|---|
| 硬错误（退出码 1） | map 悬空、key≠文件名、表引用了磁盘上不存在或未登记的资源 | 3 条 |
| 告警 | 无前缀、前缀小写、前缀与目录不符、非 PNG、目录小写 | 6 条 |
| 可删候选 | 既不进 map、无 uuid 引用、也不被 `.fnt` 和表引用的图 | 10 张 |

当前实际输出：

```
硬错误 3 条
  [悬空] B-backgroundImage-1 -> images/B-background/B-backgroundImage-1
  [悬空] C-ageLimit -> images/C-common/C-ageLimit
  [表引用不存在] R-WaterMaster-icon  出现于 item.json

告警 6 条
  [无前缀] images/A-arena/add.png
  [无前缀] images/B-bag/iconAttack.png
  [无前缀] images/B-bag/iconDefend.png
  [前缀小写] images/C-common/c-search.png
  [非PNG] images/B-background/B-glass.jpg
  [目录小写] images/p-practice

无引用图片 10 张
  C-clock / C-timeLine / C-timeLineBg / S-ageLimit
  S-btnGuestPress / S-btnLoginGray / S-btnLoginPress
  P-lose / P-settleBg / P-win
```

**谁跑**：程序员（包括让 AI 改资源的场景）提交前跑；美术交付的图由接收方跑一次再入库。规范靠自觉守不住，尤其有 AI 参与时——AI 不会主动知道你有一份规范，除非它被写进流程或脚本。

## 十三、存量问题与待修

**同样属于基线快照，不是规范要求。** 新项目的这一节应该只有"无"——如果一上手就有几十条，先怀疑是自检脚本的判定条件没对齐项目约定，而不是资源真的烂。

| 问题 | 位置 | 影响 | 优先级 |
|---|---|---|---|
| 物品图标不存在 | `item.json` id=1016 → `R-WaterMaster-icon` | 打开背包展示该物品，`loadSprite` 抛错 | **P0** |
| 品质等级超范围 | `item.json` 1015/1016 `quality=7`，`const.json` 只有 1–6 | 取不到底色，物品框空着，且静默失败 | **P0** |
| map 悬空 2 条 | `B-backgroundImage-1`、`C-ageLimit` | 谁用到谁崩 | P1 |
| `B` 前缀冲突 | `B-background` / `B-bag` | 合图分包没法按前缀分组 | P1 |
| `S-start` 未进 map | 25 张 | 表里一引用就崩 | P1 |
| 零散未登记 8 张 | `C-common` 4 张、`p-practice` 4 张 | 名字像被引用，实际取不到；`C-btnReturn` 尤其容易被误用 | P1 |
| 旧状态图残留 | `S-btnLoginPress` / `S-btnLoginGray` / `S-btnGuestPress` | 无人引用，误导后来人 | P2 |
| 命名 6 条 | 见自检告警 | 搜索和分组容易漏 | P2 |
| 拼写 `fouce` ×2 | `A-fouce.png`、`A-modeFouce.png` | 应拼 `focus`。目前只被 Prefab 按 uuid 引用，改名不会断图，但按名字搜不到 | P3 |

**原则：新增从严，存量分批。** 排一次专项按模块改，每批改完跑自检。**不要混在功能需求里顺手改**——中途出错就是线上白屏，且很难归因。

前两条是真实的运行时缺陷，不是规范问题，建议单独提一版修掉：图标名改成 `R-WaterMaster`（文件存在），或者补一张 `R-WaterMaster-icon.png`；品质 7 需要决定是补 `ITEM_QUALITY["7"]` 还是把这两条物品降到 6。

## 十四、常见错误

| 现象 | 原因 | 怎么防 |
|---|---|---|
| 运行时 key not found | 用了没登记的 key | 新增默认登记，跑自检 |
| 物品框是空的、不报错 | 表里的品质值超出 `ITEM_QUALITY` 范围，代码提前 return | 加表值范围校验 |
| 改了名预制体全丢图 | 只改 png 没改 meta，或改了 meta 内容 | png 与 meta 同名改，内容不动 |
| 改了名运行时找不到图 | 改了文件没改 map | 改完立刻改 map |
| 图糊了 | 导出尺寸小于实际显示尺寸 | 按设计稿 1:1 导出，不缩 |
| 按钮拉伸变形 | 九宫格边距没设 | 在 spriteFrame 上设 border |
| 宽屏两侧黑边 | 背景图没做出血 | 宽度超过设计稿基准 |
| 打包后图丢失 | 文件放在 resources 外 | 只放 resources 下 |
| 内存飙高 | 单图超过 2048，或缓存命中率低 | 降采样；注意缓存上限 100 条 |
| 编辑器 import 失败 | 文件名有空格或中文 | 全 ASCII，无空格 |
