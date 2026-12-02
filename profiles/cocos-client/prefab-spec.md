# Prefab 组装规范

> 适用范围：Cocos Creator 3.x 项目的 `assets/resources/prefabs/`。**规则跨项目通用。**
> 定位：**规范**，不是教程。图怎么命名看 `asset-spec.md`，脚本怎么写看 `code-spec.md`，这里只讲「节点怎么摆」。
> 数字来源：`baseline.md`（2026-12-03 实测：23 个 Prefab、290 个节点、最大层级 5 层、`cc.Button` 为 0）。

**怎么读这篇**：内容分两类。

- **规则** —— 能搬到任何 Cocos 项目，依据是引擎行为（`addChild` 不重置变换、`Widget` 依赖父级 `UITransform`、九宫格靠 `CUSTOM` 才不拉伸）。换项目照样成立。
- **基线** —— 某个项目测出来的数（多少个 Prefab、几处漏了 `UITransform`、哪个字段没绑上）。文中「现状」「现在」一律指这份快照，只用来证明规则不是空谈、并排出整改优先级，**不是标准值**。

换项目只换基线，规则不动。凡是和基线冲突的地方，都写了实测数据和整改建议——不要求立刻全改，但**新增的 Prefab 不许再犯**。

**贯彻方式跟规范本身要分开。** 基线项目靠「自觉 + 提交前跑一次第十六节的自检」，因为 Prefab 是结构化 JSON，一次性重构比改代码危险得多，不要为了"统一"去动不相关的界面。这条取舍可以变（比如接进 CI），但"改格式单独提交、不混在功能里"不变。

## 一、和另外两份规范的分工

| 文档 | 回答什么 |
|---|---|
| `asset-spec.md` | 图叫什么名、放哪个目录、多大尺寸、什么时候做九宫格 |
| 本文 | 图摆进 Prefab 之后：根节点什么样、层级怎么分、节点怎么起名、组件怎么配 |
| `code-spec.md` | `@property` 怎么声明、组件生命周期怎么写、`UIManager` 怎么创建 |

三者有一条冲突时，以**引擎的实际行为**为准，然后回来改文档。文档写错比没写更糟，因为它会被照着执行。

一条边界先说清：**Prefab 里只放"静态结构"，不放数据。** 列表项、文本内容、图标都由代码在运行时填。Prefab 里留着的是占位和默认态——这也是为什么会有 23 个默认隐藏的节点，它们不是残留，是"初始化前不显示"的表达方式。

## 二、四个名字必须一致

这条不是所有项目都成立，它取决于**创建入口怎么找资源**。基线项目是「拿名字串去映射表查路径」，所以名字兼任了主键。如果你的项目改成「每个界面一个脚本常量引用 Prefab」，四个名字就不必一致，但下面这条链上的风险换了个地方存在——一样要在改动时核对。

```
assets/resources/prefabs/<模块>/PanelBag.prefab     ← 文件名
                              PanelBag              ← 根节点名
assets/script/module/bag/PanelBag.ts                ← @ccclass('PanelBag')
resourcesMap.json:  "PanelBag" -> "prefabs/bag/PanelBag"   ← 映射 key
```

基线 **23/23 全部一致**，这条已经守住了，别破。

为什么必须一致，链路是这样的：

```ts
// UIManager.createPanel()
const prefab = await Box.get(ResourceManager).loadPrefab(name);   // name → resourcesMap → 路径
// ResourceManager.getPathByName()
if (!path) { throw new Error(`Resource key not found: ${fileName}`); }
```

`name` 是字符串，map 的 key 也是字符串。**根节点名不参与查找**，但它参与另外两件事：`UIManager.close()` 按前缀分流（`Panel*` → `closePanel`），以及运行时排查（控制台里看到的就是节点名）。所以文件名、map key、前缀三者错了会静默失败或走错分支，根节点名错了只是难查——四个一起对齐，成本最低。

### 反例：`WidgetPopup`

```
文件名   Widgetpopup.ts        ← 小写 p
类名     @ccclass('Widgetpopup')
Prefab   WidgetPopup.prefab    ← 大写 P
map key  WidgetPopup
```

四处不一致，至今没炸——因为 Prefab 里组件的 `__type__` 存的是**脚本 uuid**，不是类名。**能跑不代表对**：以后有人按类名搜 `WidgetPopup` 搜不到这个组件，或者在编辑器里新增同类型组件时选了另一个大小写写法，就会多出一份重复逻辑。

改名成本极低：文件名、类名、Prefab 名、根节点名各改一处，`.meta` 和 uuid 都不动。下次动这个文件时顺手改。

### 目录按模块，不按类型

```
prefabs/
├── arena/       PanelArena、PanelRoom、WidgetRoomItem、WidgetGamePos…
├── bag/         PanelBag、WidgetBagItem
├── main/        PanelLobby、WidgetPlayerInfo、WidgetFunctions…
├── practice/    PanelPracticeGame、WidgetPractice…
├── start/       PanelStart
├── common/      跨模块共用（WidgetBlockClassic）
└── component/   基础设施级（WidgetPopup、WidgetWaiting、WidgetNetworkError）
```

规则与代码侧一致：**只被一个模块用 → 放那个模块目录；被两个以上模块用 → `component/`**。资源目录边界就是未来的分包边界，别把 `PanelBag` 塞进 `common/`。

### 新增 Prefab 必须三处登记

| 位置 | 漏了会怎样 |
|---|---|
| `prefabs/<模块>/` 下有 `.prefab` + `.meta` | 资源不存在，编辑器打开报丢失 |
| `resourcesMap.json` 有一条 `名字 → prefabs/模块/名字` | `create()` 走到 `getPathByName` 直接 **throw** |
| 代码里有创建入口 | 没人引用的孤岛文件 |

这条原来有个反例：`WidgetPracticeSettle.prefab` 只满足第一条——文件躺在目录里，但根节点没有任何组件、没有脚本、`resourcesMap` 里也没登记，代码和场景一次都没用过。它在 2026-12-02 被删掉了。

留下的教训是**别造半成品 Prefab**：一个只有切图、没有组件和脚本的 `.prefab`，在编辑器里点得开、看着像界面，但 `create()` 加载不到它（map 里没 key），也没人知道它该接在哪，最后就是一份谁都不敢动的死文件。要做就一次做完三步，做不完先放设计稿。

## 三、根节点七条硬约束

`UIManager` 创建界面只做三件事：`instantiate(prefab)` → `parent.addChild(node)` → `node.active = true`。**它不设位置、不设尺寸、不设锚点、不设缩放。** 所以这些都只能在 Prefab 里定死。

| 约束 | Panel | Widget | 为什么 |
|---|---|---|---|
| `UITransform` 尺寸 | `1344 × 750` | 按内容定，必须 > 0 | 设计分辨率；Panel 尺寸不对，全屏背景就铺不满 |
| 锚点 | `(0.5, 0.5)` | `(0.5, 0.5)` | 居中锚点下坐标才有"屏幕中心为原点"的直觉 |
| 坐标 | `(0, 0)` | `(0, 0)` | `addChild` 不会重置，拖歪了界面就整体偏移 |
| 缩放 | `(1, 1)` | `(1, 1)` | 根节点缩放会连带所有子节点一起变形 |
| `active` | `true` | `true` | 代码强制 `node.active = true`，Prefab 里存 `false` 没用 |
| `BlockInputEvents` | 必须有 | 弹层类必须有 | 否则点击穿透到下层界面 |
| `cc.Canvas` / `cc.Camera` | 禁止 | 禁止 | 这两个属于场景，Prefab 里再挂一份会重复渲染 |

基线：根节点坐标 23/23 是 `(0,0)`、缩放 23/23 是 `(1,1)`；7 个 Panel 里有 3 个还没有 `UITransform`，剩下 4 个尺寸都是 `1344×750`。坐标和锚点这条守住了。

### 尺寸：只有 Panel 要求铺满

```text
PanelBag 根节点
"_contentSize": { "width": 1344, "height": 750 },
"_anchorPoint": { "x": 0.5, "y": 0.5 }
```

Widget 是"挂在别人身上的一块"，尺寸跟着内容走：列表项 `850×80`、道具格 `100×100`、等待圈按图定。**都不要写成 1344×750**——那会让点击区域、Layout 计算全部按整屏算。

### 缺 UITransform 的根节点会连累子节点

单个空节点不影响显示，**但它下面的 `cc.Widget` 会算错**：`Widget` 是拿父节点的 `UITransform.contentSize` 当基准的，父节点没有这个组件，基准就是 0，对齐结果全错。

基线曾缺 6 个（`PanelRoom`、`PanelStartFight`、`PanelLobby`、`WidgetNetworkError`、`WidgetWaiting`、`WidgetPlayerInfo`），当时恰好都没在子节点上用 Widget，属于侥幸。**2026-12-03 已全部补齐**：Panel 一律 `1344×750`，Widget 按子节点包围盒算（`WidgetPlayerInfo` 389×167，`WidgetWaiting` / `WidgetNetworkError` 铺满全屏所以取 `1344×750`）。

规则：**根节点永远补一个 `UITransform`**，`Node` 类型的容器也一样。成本是一次点击，收益是以后往上加 Widget 不会踩坑。

### `BlockInputEvents`：7 个 Panel 现在全挂

它的作用是**把点击拦在这一层，不再往下传**。

| 状态 | Prefab |
|---|---|
| 有 | 全部 7 个 Panel：`PanelArena`、`PanelBag`、`PanelPracticeGame`、`PanelStart`、`PanelRoom`、`PanelStartFight`、`PanelLobby` |

之前 `PanelRoom`、`PanelStartFight`、`PanelLobby`、`PanelStart` 四个没挂，后果是面板空白区域的点击会落到下层面板。因为下层面板（通常是 `PanelLobby`）的空白区没绑点击，一直没暴露——**一旦某个下层界面在根节点挂了范围点击，就会"点上面板却触发下面板"**。2026-12-03 补齐。

规则：**全屏 `Panel*` 根节点一律挂 `BlockInputEvents`**；`Widget*` 只在它是弹层（有半透明遮罩、需要挡住背后操作）时挂。

另有 3 处挂在内部节点上，那是另一种用途——阻止点击冒泡到父节点，例如 `PanelArena.imgSearch`（搜索框，点它不该触发面板的关闭）、`WidgetGamePos.btnClose`、`WidgetFunctions.lstFunc`（滚动区域，点列表不该穿透到列表外）。这两种用法都对，区别是意图：根节点挡下层界面，内部节点挡父节点。

### `PanelArena` 根节点上的 `Mask`

`PanelArena` 是唯一一个在根节点挂 `Mask`（矩形裁剪，尺寸 = 面板尺寸）的界面。它的作用是防止子元素溢出屏幕，代价是**所有超出 `1344×750` 的部分都不显示**——如果以后给这个界面的元素加滑入滑出动画，动画在屏幕外的部分会被裁掉。加动画时记得先确认这个 Mask 还在不在。

## 四、层级与命名

### 标准骨架

```text
PanelBag                UITransform(1344×750) + PanelBag + 动画组件 + BlockInputEvents
├── bg                  UITransform + Sprite          ← 永远是第一个子节点
├── top                 UITransform                   ← 顶部栏：返回、标题
│   ├── btnReturn
│   └── lbTitle
├── status              UITransform + Layout          ← 资源条：体力/金币/钻石
│   ├── energy
│   └── gold
├── tab                 UITransform + Sprite + Layout ← 页签
│   ├── all
│   └── role
├── items               UITransform + Layout          ← 内容区，代码往里塞列表项
└── detail              UITransform                   ← 详情区
    ├── itemInfo
    └── btnUse
```

四条：

1. **第一个子节点是背景层**（`bg` / `bgImgs` / `lobbyMap`），23/24 是这个结构。背景铺在最底下，节点顺序 = 渲染顺序，后面的盖前面的。
2. **用空节点分组**。`top`、`status`、`tab`、`detail` 这些只挂 `UITransform`、不挂 `Sprite` 的节点是"分组壳"，作用是让层级可读、让代码能整块控制 `active`。不要把所有控件平铺在根节点下——`PanelBag` 平铺会有 30 多个同级节点，改一个都找不到。
3. **深度不超过 5 层**，现状最深正好 5 层（`PanelBag`、`PanelStart`、`PanelLobby`）。再多通常是分组壳套分组壳，合并掉。
4. **同级不许重名**，现状 0 处。`getChildByName` 只返回第一个，重名等于埋了一个"改 A 动 B"的坑。

### 节点命名：类型前缀 + 用途

```text
✅ lbTitle        Label
✅ imgIcon        Sprite
✅ btnReturn      点击节点
✅ bg / shadow    背景类
✅ itemInfo / modeList / starList    分组容器，用功能名
❌ label1 / node2 / sprite3          读不出用途，改代码时只能靠猜
❌ Node / Label / Sprite             引擎默认名（现状 0 处，继续保持 0）
```

前缀统一用 `lb` / `img` / `btn` / `bar`，和代码里的 `@property` 字段名对齐——`lbTitle` 节点绑到 `lbTitle` 字段，一眼能看出绑没绑错。**节点名和字段名不一致时，Prefab 结构图和代码就对不上了**，这是排查"某个元素不显示"时最费时间的一步。

### EditBox 的两个子节点不要改名

`PLACEHOLDER_LABEL`、`TEXT_LABEL` 是 `cc.EditBox` 自动生成的子节点，全大写不是命名错误，**是引擎按名字找的**。改名会让输入框的占位文字或输入内容整个消失。现状 3 个 EditBox、6 个这样的节点，都别动。

### 两处已修正

**`fouce` → `focus`（2026-12-02 已改完）。** 6 个节点名 + 1 个 `fouces`，连带这些一起动了，因为节点名和字段名是同一个词：

| 位置 | 改了什么 |
|---|---|
| `WidgetCreateRoom`、`PanelBag`、`WidgetBagItem` | 6 个节点名 `fouce` → `focus` |
| `WidgetGamePos` | 节点名 `fouces` → `focus` |
| `WidgetBagItem`、`WidgetGamePos` 的 `@property` 字段 | `fouce`/`fouces` → `focus`，Prefab 的 key 同步 |
| `PanelRoom` | 嵌套实例的属性覆盖路径 `["fouces"]` → `["focus"]` |
| `PanelBag.ts`、`WidgetCreateRoom.ts` | `getChildByName("fouce")` → `"focus"`，共 7 处 |
| `WidgetBagItem`、`PanelBag` | 方法名 `onFouce`→`onFocus`、`refreshTabFouce`→`refreshTabFocus`，8 处调用同步 |

**`PanelStart` 按本文重构（2026-12-03）。** 原先两个节点名直接用了类名（`WidgetLoginBox`、`WidgetProgressBar`），看起来像嵌套预制体，实际是内联挂组件；登录框里 12 个控件又全部平铺在背景图 `bg` 下面。现在是：

```text
PanelStart                  + BlockInputEvents
├── bg                      Sprite + Widget(45)
├── loginBox                WidgetLoginBox 组件
│   ├── bg                  Sprite，只做背景
│   ├── decor               imgAvatar(+imgNpc)、imgStar1/2、lbTitle、imgSplitLine、imgMode
│   ├── form                inputAccount、inputPassword
│   ├── actions             btnLogin、btnGuest、lbLinks
│   └── status              imgDot、lbStatus
├── topRight                Layout + Widget(33)，btnSetting、btnMail
├── cadpa                   Widget(36)，imgArt
├── lbVersion               Label + Widget(12)
└── progressBar             默认隐藏，bar(ProgressBar) + bg + content
```

**改名不需要动代码**：`@property` 存的是对象引用（`__id__`），不是节点名，所以这里可以只改 Prefab。只有当代码里有 `getChildByName("旧名")` 时才要同步改。

改动全部视觉等价——45 个节点的世界坐标、世界尺寸、`active` 逐一对过，零差异：`bg` 从 `(0,0)` 提升为纯背景，子控件挂到新建的空分组下，本地坐标不动；4 个按钮/输入框底图原来是 `scale 0.5` 拼尺寸，改成尺寸减半、`scale 1`，同时 `SLICED` 改 `SIMPLE`（这几张图带外发光，不能九宫格，见第五节）；进度条 `bg`/`content` 补上 border；`lbStatus`、`lbLinks` 改 `SHRINK`。

这次也验证了一件事：**先补空分组再挪节点，是既有 Prefab 做层级整理的低风险做法**。分组节点的本地变换是单位变换，子节点的世界坐标完全不变，可用脚本量化比对（见第十四节）。

## 五、Sprite：三种图三种配法

132 个 `cc.Sprite`，`sizeMode` 分布：`TRIMMED` 97、`CUSTOM` 35；`type` 分布：`SIMPLE` 128、`SLICED` 4。

| 图的类型 | `type` | `sizeMode` | 说明 |
|---|---|---|---|
| 整图（图标、角色、立绘） | `SIMPLE` | `TRIMMED` | 尺寸自动跟图走，最省事，也是主流 |
| 要改尺寸的整图 | `SIMPLE` | `CUSTOM` | 手动设 `UITransform` 尺寸，图会被拉伸 |
| 可拉伸的框（按钮底、面板、分割线） | `SLICED` | `CUSTOM` + 设 border | 九宫格，四角不拉伸 |

**九宫格必须 `CUSTOM`。** 现状 4/4 都是 `CUSTOM`，这条守住了。`TRIMMED` 下九宫格等于没做——引擎会按图片原始尺寸重设节点尺寸，边框照样按整图缩放。

**但 `SLICED` 只有 2 个真的设了 border。** 判断标准是这张图要不要**非等比拉伸**：要，就必须设 border，否则四角会被拉扁；只在等比缩小时用，`SLICED` 和 `SIMPLE` 渲染结果一样，属于语义错误而非视觉错误。

| 处 | 用途 | border |
|---|---|---|
| `PanelStart.bg` | 进度条底，86×22 抻到 1000×65 | 6 |
| `PanelStart.content` | 进度条填充，119×18 按进度变宽 | 4 |
| `PanelArena.editBox` | 输入框底 | **无**（存量，见第十七节） |
| `WidgetCreateRoom.bar` | 进度条填充 | **无**（存量，见第十七节） |

相反，**`CUSTOM` 的 `SIMPLE` 图就是硬拉伸**。35 个 `CUSTOM` 里 4 个是九宫格，剩下 31 个是 `SIMPLE`——合理的用法是"图本身比目标尺寸大、等比缩到目标尺寸"，但**一旦两个方向缩放比例不同，图就变形**，只有九宫格能救。

`PanelStart` 的 4 个按钮/输入框底图是反面例子：图 864×224 显示 432×112，靠 `scale 0.5` 实现，`type` 却标着 `SLICED` 且没有 border。图带外发光，做成九宫格会把高光拉成条，所以正确做法是 `SIMPLE` + 尺寸减半 + `scale 1`——渲染完全一致，但"我要等比缩放"这个意图在数据里写清楚了。

### 不要用缩放代替尺寸

20 个 Sprite 节点的 `scale ≠ 1`，分两类：

| 方向 | 数量 | 判断 | 例子 |
|---|---|---|---|
| 放大（> 1） | 10 | **禁止**，必然发虚 | `WidgetPractice.imgStar1~5` 放大 2×、`PanelPracticeGame.bg` 1.4×、`imgBg` 1.5×、`PanelLobby.imgSky` 1.3×、`PanelStartFight.role` 2× |
| 缩小（< 1） | 10 | 图是 2x 交付，可接受 | `btnClose` 0.3×（3 个界面复用同一张图）、`roleImg` 0.25×、`avatar` 0.4× |

放大的这 10 处是真实的清晰度损失，改法有两种：重新切一张目标尺寸的图，或者把这图做成九宫格用 `CUSTOM` 拉伸。`imgStar1~5` 五颗星都是 2×，说明源头是"一张小图复用五次"，切一张 2 倍尺寸的星就解决了。

缩小的 10 处不用急着改，但要注意**同一个界面里别 1x 图和 2x 图混着用**——改图的时候得记两套比例，容易改错。`btnClose` 在 3 个界面都是 0.3×，说明美术给的是一张大图，程序在每个界面各缩一次——正确做法是切一张目标尺寸的按钮图，让界面里不再需要缩放。

**缩放的替代写法是"改尺寸"**：`PanelStart` 原先 4 个按钮/输入框底图用 `scale 0.5` 把 840×188 显示成 420×94，2026-12-03 改成 `contentSize 420×94` + `scale 1`。渲染结果一模一样，但 `UITransform` 里的数字从此就是它在屏幕上的实际大小，别人改尺寸时不会算错一倍。

## 六、Label：66 个文本，没有一个是 SHRINK

| `overflow` | 含义 | 数量 |
|---|---|---|
| `NONE` | 不处理，超出部分照样画 | 49 |
| `CLAMP` | 超出部分裁掉 | 17 |
| `SHRINK` | 自动缩小字号塞进框 | 0 |
| `RESIZE_HEIGHT` | 文字多则加高 | 0 |

`NONE` 占 3/4，意味着**大部分文本超长时会溢出节点边界继续画**。在固定文案（标题、按钮字）上没问题，但**任何由配表或玩家数据填的文本都不能用 `NONE`**：

```text
❌ lbItemDesc    overflow=NONE    物品描述，配表里改长一句就溢出去压住下面的按钮
✅ lbItemDesc    overflow=CLAMP   超出部分省略号，至少不会压别人
✅ lbItemDesc    overflow=SHRINK  字号自动缩小，短文案视觉更稳定
```

规则：**固定文案可以用 `NONE`，数据文案必须 `CLAMP` 或 `SHRINK`。** 判定标准是"这段文字会不会被配表或玩家数据改"——`lbTitle`（"背包"）不会，`lbItemName`、`lbDesc`、`lbNum` 会。

空字符串的 Label 只有 3 个，全是 `EditBox` 的 `TEXT_LABEL`（引擎占位），不是问题。

## 七、交互节点：工程里没有 `cc.Button`

23 个 Prefab、289 个节点，**`cc.Button` 数量为 0**。所有点击都是代码在节点上监听：

```ts
this.btnReturn.on(Node.EventType.TOUCH_END, this.onReturn, this);
```

这不影响规范，但解释了两件事：

1. **按钮的视觉状态（按下变暗、禁用置灰）全靠代码**，不是 Button 组件的 transition。加这种效果时不要去找 `cc.Button` 的配置面板。
2. **点击区域 = 节点的 `UITransform` 尺寸**，跟图多大无关。图比节点小，周围空白也能点；图比节点大，超出部分点不到。

### 按钮两种写法，选容器式

| 写法 | 结构 | 现状 |
|---|---|---|
| 自带图 | `btnClose` = `UITransform` + `Sprite` | 22 个 |
| 容器 + 子件 | `btnLogin` = `UITransform`，下面挂 `bg`(Sprite) + `lb`(Label) | 3 个 |

**新按钮用容器式。** 理由：文字要在图上居中，容器式可以用 Layout 或 Widget 把 `lb` 对齐到 `bg`，改文案不用重新摆位置；自带图那种写法，文字是同级子节点的手工坐标，改个字号就得手动对一次。

```text
✅ btnConfirm          UITransform(200×64)          ← 点击判定在容器上
   ├── bg             Sprite, 九宫格 CUSTOM
   └── lb             Label, Widget 居中
```

容器尺寸**要不小于视觉尺寸**，通常比 `bg` 大 8~16px，手指才好点。

这条在现状里有反例。关闭按钮存在两套尺寸：`WidgetPopup`、`WidgetNewPlayer` 是 `56×54`、缩放 `1`（视觉和点击区域一致），而 `WidgetGamePos`、`WidgetPractice` 是 `99×105` 的节点配 `0.3` 缩放——**视觉只有约 30×31，点击区域却接近视觉的 3 倍**。后者点偏一点点也会关掉界面，旁边若是付费按钮就是误操作。

### 非按钮的点击节点

`imgSearch`、`lstFunc` 这类"整块区域可点"的节点，挂 `BlockInputEvents` 防止冒泡，并在代码里绑 `TOUCH_END`。它们的节点名不强制 `btn` 前缀，用功能名即可（`imgSearch` 比 `btnSearch` 更准确——它是搜索框，不是按钮）。

## 八、Widget 适配：只给全屏背景和四角用

13 个 `cc.Widget`，其中 2 个是 `EditBox` 内部的（`PLACEHOLDER_LABEL`、`TEXT_LABEL`），**手挂的只有 11 个**，集中在 `PanelStart` 一个界面（4 个）。

| 节点 | `alignFlags` | 含义 |
|---|---|---|
| `PanelStart.bg` | 45 | 四边全拉伸（铺满） |
| `PanelStart.topRight` | 33 | 右上角吸附 |
| `PanelStart.cadpa` | 36 | 右下角吸附 |
| `PanelStart.lbVersion` | 12 | 左下角吸附 |
| `WidgetRoomItem.lbRoomId` / `lbDesc` | 8 | 左边吸附 |
| `PanelBag.lbItemName` | 8 | 左边吸附 |

`alignFlags` 是按位或出来的：`1` 上、`2` 垂直居中、`4` 下、`8` 左、`16` 水平居中、`32` 右。常用组合就四个：`45` 全拉伸、`33` 右上、`36` 右下、`12` 左下。

两条规则：

1. **只在这两种场景挂 Widget**：铺满整屏的背景、必须贴屏幕四角的元素（版本号、合规标识、设置入口）。中间的内容区一律用固定坐标——Widget 会在父节点尺寸变化时重算位置，内容区跟着动反而会让版面漂移。
2. **`alignMode` 用 `ALWAYS`（值为 2）**。现状 12/13 是 `ALWAYS`，唯一例外是 `PanelBag.lbItemName` 用了 `ON_WINDOW_RESIZE`（1）——它在 Layout 容器里，父节点尺寸由 Layout 动态改，`ON_WINDOW_RESIZE` 不监听这种情况，所以这个 Widget 实际只在窗口缩放时生效一次。**在 Layout 里的节点不要用 Widget**，两者都在改尺寸，会打架。

## 九、Layout：只管"代码往里塞东西"的容器

12 个 `cc.Layout`，分布在 9 个 Prefab，全部用在列表/资源条/页签这类**内容数量不固定**的容器上：`PanelBag.items`、`PanelBag.status`、`PanelBag.tab`、`PanelBag.propertyList`、`WidgetPractice.starList`、`WidgetFunctions.lstFunc`、`PanelArena.roomInfoList` 等。

三个参数决定行为：

| 参数 | 取值 | 用途 |
|---|---|---|
| `type` | 1 横向 / 2 纵向 / 3 网格 | 列表方向 |
| `resizeMode` | 1 `CONTAINER`：容器跟着内容长大；2 `CHILDREN`：子节点被压成容器大小 | 列表用 `CONTAINER`，固定格数用 `CHILDREN` |
| `spacing` | 间距 | 注意单位是像素，不是格数 |

两条坑：

1. **挂了 Layout 的容器，不要再手设子节点坐标**。Layout 每次刷新会覆盖。想调整相对位置，改 `spacing` 或加一个内层容器。
2. **Layout 和 Widget 不要挂同一个节点**。两者都在算尺寸和位置，谁后执行谁生效，表现为"有时候对有时候不对"。

`WidgetFunctions.lstFunc` 曾有一个占位值 `spacingX = 1200`（功能列表只有草稿元素时拖出来的），2026-12-03 改为 24。这类数字看不出对错，只有加第二个元素才会暴露——**Layout 的间距要在加元素之前就设成真实值**。

## 十、三个效果组件

`module/effect/` 下三个动画组件，都是"挂上去就生效"，但挂错位置会静默失效。

| 组件 | 挂在哪 | 参数 | 坑 |
|---|---|---|---|
| `WidgetPopupScale` | 弹层根节点 | `startScale` 0.6、`targetScale` 1.0、`playOnStart` true | 动画结束是**绝对缩放到 `targetScale`**，会覆盖 Prefab 里设的最终缩放 |
| `WidgetPopupScaleClose` | 弹层根节点 | `closeScale` 0.0、`duration` 0.2 | 只缩不放，关闭后节点停在 `closeScale`，再打开不会自动还原 |
| `WidgetHoverScale` | 可 hover 的图标 | `scaleFactor` 1.1、`duration` 0.15 | 监听 `MOUSE_ENTER`/`MOUSE_LEAVE`，**只在鼠标端生效**，触摸端没有 hover |

### 必须挂在根节点，且一个就够

代码是这样取的：

```ts
// WidgetPractice.close()、PanelBag.close()… 共 9 处，写法一致
this.node.getComponent(WidgetPopupScaleClose)?.close(() => { ... });
```

`this.node` 是界面根节点，`?.` 意味着**取不到就跳过动画、直接执行回调**——不报错、不提示。所以组件挂到子节点上，表现是"关闭动画莫名其妙不播了"，查起来要翻一层 Prefab。

现状：`WidgetPopupScale` 5 个、`WidgetPopupScaleClose` 7 个，全部在根节点，一对一，对。这条不是理论：原先 `WidgetCreateRoom` 根节点挂了**两个** `WidgetPopupScaleClose`，两个 tween 抢同一个 `node.scale`，后启动的覆盖前一个，`onComplete` 也可能只触发一次。2026-12-02 删掉了重复的那个，是自检脚本在存量工程里抓到的第一个硬错误。

### 缩放参数不要和 Prefab 里的缩放混用

`WidgetPopupScale.play()` 第一句是 `setScale(startScale, startScale, z)`，最后 tween 到 `targetScale`。也就是说**这个节点的最终缩放由组件的 `targetScale` 决定，Prefab 里设的 `scale` 会被覆盖**。如果美术把根节点缩放调成 0.8 当作"界面略小一点"，动画一播完就弹回 1.0。

要改界面整体大小，改 `UITransform` 尺寸，不要改根节点 `scale`。

### `WidgetHoverScale` 不是点击反馈

它只监听鼠标事件。放在 `WidgetFunc`（大厅功能图标）、`WidgetLobbyEntrance`（地图入口）上是合理的——这两个是 PC 端鼠标操作的主入口。但**不要把它当成"按下的反馈"**，触摸端完全没有效果，需要按下反馈就老实用 `TOUCH_START`/`TOUCH_END` 加 `tween`。

## 十一、引擎组件怎么配

Prefab 里除了 Sprite / Label / Widget / Layout，还有五类引擎组件。它们的共同点是**配错了不报错**，只是"点了没反应""滑不动""内容跑到框外"。

### Mask：裁剪容器

4 处，`type` 全部 `GRAPHICS_RECT`、`inverted = false`、同节点都有 `Graphics`（矩形区域由 `Graphics` 画出来，不需要额外贴图）。

但挂载位置有三种（两处列表裁剪已统一）：

| Prefab | 节点 | 节点上还有什么 |
|---|---|---|
| `PanelLobby` | `view`（ScrollView 的子节点） | `UITransform` |
| `WidgetNewPlayer` | `view`（新建；原来的 Mask 挂在 `roleListView` 上，已挪到这一层） | `UITransform` |
| `WidgetBagItem` | `count` | `UITransform` |
| `PanelArena` | `PanelArena`（根节点） | `UITransform` + `BlockInputEvents` + 业务组件 |

前两处是"列表裁剪"，挂法已经统一：

- **要裁剪滚动的列表** → ScrollView 的 `view` 子节点（`PanelLobby` 那种），不要和 `ScrollView` 挂同一节点
- **要裁剪单个元素**（`count` 那种数字溢出裁掉）→ 挂在元素节点上，合理
- **根节点挂全屏 Mask**（`PanelArena`）→ 用途不明（作者已不记得当初为什么加）。全屏裁剪会连带影响 Widget 依赖父级 `UITransform` 的判定，**新界面不要照抄**；要动这个界面时先确认它在挡什么，别在它上面再加东西

`type` 不要用 `SPRITE_STENCIL`：那要给 `Mask` 再配一张 `Sprite` 当模板，项目里没有这种用法，引入就是两套并存。

### ScrollView：三段式，少一层就不裁剪

2 处：`PanelLobby.lobbyMap`（横向，content `imgMap` 2180×599 / view 1344×750）、`WidgetNewPlayer.roleListView`（纵向，content `roleList` 930×600 / view 950×500）。

标准结构是三层：

```
ScrollView（挂 cc.ScrollView）
└── view（挂 cc.Mask，负责裁剪）
    └── content（挂 UITransform + Layout，所有内容放这里）
```

参数：

| 参数 | 规定 |
|---|---|
| `horizontal` / `vertical` | 只开一个方向，另一个设 false |
| `inertia` | true（惯性滑动） |
| `cancelInnerEvents` | **必须 true**，否则拖动列表时会触发子按钮的点击 |

**`content` 在序列化 JSON 里叫 `_content`，值是 `{"__id__": N}`。** 2026-12-03 更正过一处错误：之前本文写"两处 `content` 都是空的、靠引擎按名字兜底"，实际是查成了 `content` 而漏了下划线——两处一直都有绑定，滚动一直是 `ScrollView` 正常驱动，不存在兜底。查 Prefab 字段时先确认序列化名。

现状：

| Prefab | 三段式 | 问题 |
|---|---|---|
| `PanelLobby` | 完整 | 无 |
| `WidgetNewPlayer` | **原缺 view 层** | `roleList` 直接挂在 ScrollView 节点下，没有 Mask，溢出内容会画到界面外。2026-12-03 补了 `view`（950×500，Mask + Graphics），`roleList` 移入，世界坐标零变化 |

两处都没显式写 `_horizontal` / `_vertical`，走引擎默认（都为 true）。因为没有反方向的溢出内容，实际只沿一个方向动；新加滚动列表建议显式关掉不需要的方向，免得内容一超长就开始双向乱动。

规则：新增 ScrollView 一律三段式，`_content` 用编辑器把节点拖上去；`Mask` 挂 `view`，不要和 `ScrollView` 同节点。

### BlockInputEvents：模态遮罩

10 个 Prefab 都有，属于"每个弹窗的遮罩层标配"。

它的唯一作用是**吞掉点击**，防止点到弹窗后面的界面。挂在全屏半透明遮罩节点上；挂在弹窗根节点会让弹窗里的按钮也点不动。

漏挂的表现很具体：**弹窗打开后，后面的界面还能点**。

### EditBox：三个必设项

3 处：`PanelStart` 的账号/密码（`maxLength` 16）、`PanelArena` 的房间号（`maxLength` 20）。

- **`maxLength` 必须设**。不设的话用户能粘贴任意长度，服务端再拒绝就是一次白跑的请求
- `inputMode` 按用途选：纯数字用 `NUMERIC`，其余 `ANY`。**格式校验不要靠它**，`NUMERIC` 只改键盘，粘贴照样能进非数字
- **不要给 EditBox 加 `Mask`**，它自己会裁剪输入区

### ProgressBar：两种进度条别混

引擎 `cc.ProgressBar` 4 处，`mode` 全部 `HORIZONTAL`、`barSprite` 都绑了（`WidgetCreateRoom`、`WidgetExpLine`、`WidgetPlayerInfo`、`PanelStart`）。

`PanelStart` 这条是典型的"小图抻大图"：底图 86×22 抻到 1000×65，填充图 119×18 按进度在 0~980 之间变化，横向分别放大 11.6 倍和 8.2 倍。纯色圆角条这样拉，圆角会被拉成方角，**只有九宫格能保住四角**。2026-12-03 补了 border（6 / 4）。`WidgetCreateRoom.bar`（114×25 的图，按进度在更窄宽度内变）同样补了 border 6。

项目里还有自定义的 `WidgetProgressBar`（`module/component/`），带 tween 平滑动画。分工：

| 场景 | 用哪个 |
|---|---|
| 静态展示（经验条、关卡进度） | `cc.ProgressBar` |
| 数值变化要平滑过渡 | `WidgetProgressBar`（带 tween） |

两者都挂上去就是两个东西抢同一个 `barSprite`，表现是进度条跳到一半又跳回去。

### 一张对照表

| 组件 | 处数 | 一条硬规定 |
|---|---|---|
| `BlockInputEvents` | 10 | Modal 遮罩必挂 |
| `Mask` | 4 | `GRAPHICS_RECT` + 同节点 `Graphics` |
| `ProgressBar` | 4 | `HORIZONTAL`，不叠加 `WidgetProgressBar` |
| `EditBox` | 3 | 必设 `maxLength` |
| `ScrollView` | 2 | 三段式，`cancelInnerEvents = true` |
| `cc.Button` | 0 | 用 `TOUCH_END` + 代码，见第七节 |

## 十二、嵌套预制体：3 个父级，8 个实例

| 父 Prefab | 嵌套的 | 实例数 | 属性覆盖 |
|---|---|---|---|
| `PanelRoom` | `WidgetGamePos` | 4 | 7~8 项/个 |
| `PanelBag` | `WidgetBagItem` | 1 | 8 项 |
| `PanelLobby` | `WidgetFunctions`、`WidgetPlayerInfo`、`WidgetExpLine` | 3 | 4~5 项/个 |

规则：

1. **只嵌 `Widget`，不嵌 `Panel`**。Panel 由 `UIManager` 独立创建、独立销毁，嵌进别的 Prefab 就没法用 `closePanel` 管了。
2. **父级尽量减少属性覆盖**。覆盖项 = 父级对子预制体的"私人改动"，子预制体一改，这些覆盖还在，很容易和新的默认值打架。现状 4~8 项属于正常范围（改坐标、改尺寸、换个图），**超过 10 项**说明这个"复用"其实不合适，该复制一份单独的 Prefab。
3. **不要手改嵌套实例的 JSON**。嵌套预制体在文件里的形态是一个**没有 `_name`、没有 `_components` 的 `cc.Node`** 加一个 `cc.PrefabInstance`：

```json
{ "__type__": "cc.Node", "_parent": {...}, "_prefab": {...} }   ← 没有 _name，不是数据损坏
```

这就是 `PanelLobby` 下那 3 个"无名节点"的真相，也是自检脚本统计到的 8 个"无 `_name` 节点"。用编辑器打开是正常的，别手工去补 `_name`。

4. **子预制体的根节点必须有 `UITransform`**。`WidgetPlayerInfo` 的根节点没有，它内部 `expinfo` 下的 `lbName` 挂了 Widget（左边吸附）——这个 Widget 的父节点是 `expinfo`，有 `UITransform`，所以现在没算错。但只要有人在 `WidgetPlayerInfo` 根节点下直接加 Widget，就会踩到第三节那个坑。

## 十三、和代码的绑定

Prefab 里组件的字段是**以字段名为 key** 存的：

```json
{ "__type__": "bedf55bCZ5Gr469YF99J4kf",     // PanelBag.ts 的 uuid 压缩形式
  "detailColor": { "__id__": 270 } }          // 指向第 270 个对象（Sprite 组件）
```

所以：

- **加了 `@property` 字段，必须回 Prefab 把节点拖到槽上**。漏一个，那个槽就是 `null`，不报错，访问时才崩。
- **改了字段名，必须同步改 Prefab 的 key**，否则旧 key 的数据读不到。
- **改了声明类型（`Node` → `Sprite`），Prefab 里指向的对象类型也要换**。三种处理方式见 `code-spec.md` 第四节——能脚本定位就改 `__id__`，嵌套预制体只能编辑器重拖。

这一环有专门的检查：`scripts/check-prefab-binding.py`，配合本文的 `check-prefab.py`，一个查绑定、一个查结构。

## 十四、提交与协作

Prefab 是 JSON 数组，但里面全是 `{"__id__": 数字}` 这种**数组下标引用**。任何一次保存都会重排下标，两个人同时改一个 Prefab，git 冲突基本无法手工合并。

- **一次只改一个界面**，一个提交不要带多个无关 Prefab
- **`.prefab` 和 `.meta` 必须一起提交**。`.meta` 里的 uuid 是所有引用（含 `resourcesMap`、其他 Prefab 的嵌套实例、代码里的 `@property` 绑定）的锚，丢了 uuid，引用全断，图全白
- **编辑器开着的时候不要让脚本改 Prefab**。编辑器内存里的是旧数据，保存时会覆盖你的改动
- **不手改 Prefab JSON**，除非是批量脚本化改造（比如统一改 `sizeMode`、补分组壳）——那种情况也要先备份、改完用编辑器打开逐个确认，再提交
- **脚本改完要能自证"没动视觉"**：对每个节点沿父链累加 `_lpos` 和 `_lscale`，算出世界坐标和世界尺寸，和改之前逐个比对。`PanelStart` 重构时 45 个节点跑出零差异，才敢往下走（见第四节）
- 改完 Prefab，跑一次 `check-prefab.py` 和 `check-prefab-binding.py`，零硬错误再提交

## 十五、新增一个界面的动作清单（Prefab 侧）

1. 在 `assets/resources/prefabs/<模块>/` 新建 Prefab，**文件名 = 类名**：`PanelFoo` / `WidgetFoo`
2. 根节点改名成同名，加 `UITransform`，Panel 设 `1344×750`、锚点居中、坐标 `(0,0)`、缩放 `1`
3. 按骨架摆层级：`bg` 第一个，然后 `top` / 内容区 / `detail`，深度不超过 5 层
4. 节点按 `lb` / `img` / `btn` / 功能名 命名，同级不重名
5. 可拉伸的框设 `SLICED` + `CUSTOM` + border；图标保持 `TRIMMED`；数据文案的 Label 设 `CLAMP`
6. 点击节点用容器式：容器 `UITransform` + 子 `bg`/`lb`，容器尺寸略大于视觉
7. 全屏 Panel 根节点挂 `BlockInputEvents`；需要关闭动画的挂 `WidgetPopupScaleClose`（只挂一个）
8. 用到的引擎组件按第十一节配：滚动列表走三段式、输入框设 `maxLength`、进度条二选一、列表裁剪的 `Mask` 挂 `view` 子节点
9. 回代码写 `.ts`，`@property` 全部拖槽，然后在客户端仓库跑 `python3 tools/genImagePathMap.py`、在本仓库跑下面两个自检

## 十六、自检

```bash
# <workflow> 指本仓库根目录
python3 <workflow>/scripts/check-prefab.py              # 结构
python3 <workflow>/scripts/check-prefab-binding.py      # 绑定
```

脚本不写死工程路径，按「命令行参数 > `WORKFLOW_CLIENT_ROOT` > `local.json`」的顺序找，规则见 `README.md`。

`check-prefab.py` 把检查项分成三档：

| 档 | 判据 | 当前 |
|---|---|---|
| 硬错误（退出码 1） | 根节点名不一致、根节点坐标/缩放非默认、同级重名、重复挂组件、Prefab 里有 Canvas/Camera、九宫格非 `CUSTOM`、Widget 父节点无 `UITransform` | **0 条** |
| 告警 | 根节点缺 `UITransform`、Panel 尺寸不是设计分辨率、Panel 缺 `BlockInputEvents`、引擎默认节点名、Sprite 没图、放大拼尺寸、层级深度超 5 层、未登记 map、代码零引用 | **11 条**（全部是放大拼尺寸 + 1 处动态赋图） |
| 提示 | 缩小拼尺寸（2x 图）、嵌套预制体覆盖项 > 10 | **10 条** |

**新提交的 Prefab 应该零硬错误。** 告警里"根节点缺 `UITransform`""未登记 map"两类也要清零——前者是隐患，后者是直接 throw。

这条命令要成为习惯，原因很简单：Prefab 的问题**全部是静默的**。九宫格没改 `CUSTOM`、按钮尺寸小了一像素、Widget 父节点缺组件——运行时一个警告都没有，只有"看着不对"。人眼在编辑器里看不出这些，脚本能。

## 十七、存量问题登记

**这一节是基线的存量快照，不是规范要求。** 新项目的基线里应该全是空的。

按处理方式分三类。**判据：会不会在运行时出错。**

### 已处理（2026-12-02 / 12-03）

| 项 | 处理 |
|---|---|
| `WidgetWaiting.imgLoading` 未绑定 | 已补 key。之前声明的字段在 Prefab 里不存在，`startRotate()` 第一句就 `return`，等待圈从来没转过 |
| `PanelStart.progressBar` / `loginBox` 字段改名 | Prefab 的 key 已同步 |
| `WidgetCreateRoom` 重复挂 `WidgetPopupScaleClose` | 已删掉重复的那个（连对象带 `CompPrefabInfo` 一起删，下标重排后 141 → 139 个对象）。两个 tween 抢 `node.scale` 的隐患消除 |
| `fouce` / `fouces` 拼错 | 7 个节点名、2 个字段、1 个覆盖路径、7 处 `getChildByName`、8 处方法调用全部改为 `focus`，见第四节 |
| `WidgetPracticeSettle` 半成品孤岛 | 已删除。这个 Prefab 根节点没有组件、没有脚本、代码和场景零引用，6 个节点里只有 4 张切图。`.prefab` 和 `.meta` 一起删；上一轮临时补的那行 map 登记也撤回，条目数回到 160 |
| `PanelStart` 重构（12-03） | 补根节点 `BlockInputEvents`；`WidgetLoginBox`/`WidgetProgressBar` 改 `loginBox`/`progressBar`；登录框 12 个平铺控件按 `decor`/`form`/`actions` 分组、`bg` 降为纯背景；4 处 `scale 0.5` 改实际尺寸；进度条补 border；2 个 Label 改 `SHRINK`。45 个节点的世界坐标/尺寸/显隐零差异，见第四节 |
| 6 个根节点缺 `UITransform`（12-03） | 全部补齐。Panel 三个设 `1344×750`；`WidgetPlayerInfo` 按包围盒 389×167；`WidgetWaiting`、`WidgetNetworkError` 铺满全屏，设 `1344×750` |
| 3 个 Panel 缺 `BlockInputEvents`（12-03） | `PanelRoom`、`PanelStartFight`、`PanelLobby` 已补，7 个 Panel 现在全挂 |
| `SLICED` 缺 border（12-03） | `PanelArena.editBox` 补 `16/16/17/17`（胶囊图，左右需覆盖半圆）、`WidgetCreateRoom.bar` 补 `6`。两处都是会横向拉伸的场景 |
| `WidgetNewPlayer` 缺 `view` 层（12-03） | 补 `view`（950×500，Mask + Graphics），`roleList` 移入，世界坐标零差异。原先没有裁剪，溢出内容会画到界面外 |
| `WidgetFunctions.lstFunc` 占位间距（12-03） | `spacingX` 从 1200 改为 24。原来加第二个图标会直接排到屏幕外 |

### 建议尽快处理

无。Prefab 侧硬错误和已知结构缺陷已清零，剩余告警只有下面两类需要美术资源。

### 保留：不影响运行

| 问题 | 规模 | 为什么不动 |
|---|---|---|
| 放大拼尺寸 | 10 处（`imgStar1~5`、`bg`、`imgBg`、`imgSky`、`role`×2） | 清晰度损失，不是错。**只能等美术切目标尺寸的图**，脚本改不了——把节点改小视觉就变了 |
| 缩小拼尺寸 | 10 处 | 2x 图的标准用法，可接受。只需注意同界面别混用 |
| 节点坐标带小数 | 23 个节点 | 编辑器拖拽噪声（`0.3333`、`-1.2317`）。等比缩放下看不出差别 |
| `PanelArena` 根节点全屏 `Mask` | 1 处 | 用途不明（作者已不记得）。全屏裁剪会连带影响 Widget 依赖父级 `UITransform` 的判定，**新界面不要照抄**；动这个界面时先确认它在挡什么 |
| `WidgetFunc.imgIcon` 没有图 | 1 处 | 不是缺陷：`WidgetFunc.setIcon()` 在运行时赋 `spriteFrame`，Prefab 里留空是设计。`check-prefab` 的"Sprite 没图"告警对这一处属于预期 |

### 不打算做的

- **不引入 Prefab 模板/生成器**：界面结构差异太大，模板化收益低，维护成本高
- **不为统一而改存量层级**：`PanelBag` 46 个节点已经是整理过的状态，纯粹为了"和别人一样"去拆它，风险大于收益。但改动某个界面时可以顺手按第四节补分组——`PanelStart` 就是这么做的，前提是先证明世界坐标零变化
- **不给每个节点写脚本注释**：节点名 + 分组壳已经够表达结构

## 十八、常见现象 → 原因

| 现象 | 原因 | 怎么防 |
|---|---|---|
| `create()` 返回 `undefined`，无报错 | 名字前缀不是 `Panel`/`Widget`/`Toast`，分发不到 | 文件名、根节点名、类名、map key 四者一致 |
| `Resource key not found` | Prefab 没登记 `resourcesMap` | 跑 `check-prefab.py` 的"未登记"那条 |
| 列表拖不动 | ScrollView 的 `_content` 没绑（序列化名是 `_content`，不是 `content`），或 `horizontal`/`vertical` 都为 false | 三段式结构 + `_content` 拖引用 + 开一个方向 |
| 拖列表时误触里面的按钮 | `cancelInnerEvents` 关掉了 | 设 true |
| 弹窗打开后还能点后面的界面 | 遮罩层漏挂 `BlockInputEvents` | 每个 Modal 遮罩必挂 |
| 输入框能粘贴超长文本 | `maxLength` 没设 | 按字段含义设一个上限 |
| 进度条跳一半又弹回去 | `cc.ProgressBar` 和 `WidgetProgressBar` 同时作用于同一个 `barSprite` | 二选一 |
| 运行时界面整体偏移（Prefab 里看是居中的） | 根节点坐标不是 `(0,0)`，`addChild` 不会重置 | 根节点坐标归零 |
| 界面比设计稿大一圈/小一圈 | 根节点缩放不是 `1`，或 `WidgetPopupScale.targetScale` 被改过 | 根节点缩放 `1`；改大小动 `UITransform` |
| 按钮/面板边框拉伸变形 | 九宫格用了 `TRIMMED`，或 `SIMPLE` 图被 `CUSTOM` 硬拉 | 拉伸类一律 `SLICED` + `CUSTOM` + border |
| 图标发虚 | 图被放大（`scale > 1`） | 切对应尺寸的图，别放大 |
| 点上面板却触发下面板 | 上层 Panel 根节点缺 `BlockInputEvents` | 全屏 Panel 一律挂 |
| 点按钮没反应，点旁边倒反应了 | 点击判定在节点 `UITransform` 上，图比节点大或小 | 点击容器尺寸覆盖视觉区域 |
| 关闭动画不播，直接消失 | `WidgetPopupScaleClose` 没挂在根节点，`getComponent` 取不到（`?.` 静默跳过） | 效果组件只挂根节点 |
| 弹窗关闭后缩成 0，再打开是小的 | `closeScale` 默认 0、`WidgetPopupScale` 又被删了 | 两个动画组件成对挂，或手动重置 `scale` |
| 列表项位置乱跳 | 容器同时挂了 `Layout` 和子节点手设坐标 | Layout 容器不手改子节点坐标 |
| 某个元素在宽屏上跑了位置 | Widget 的 `alignMode` 是 `ON_WINDOW_RESIZE`，父节点尺寸变化不触发 | 用 `ALWAYS` |
| 文字溢出压住下面的按钮 | Label `overflow = NONE` | 数据文案改 `CLAMP` |
| 改完字段名功能失效，不报错 | Prefab 里还是旧 key | 跑 `check-prefab-binding.py` |
