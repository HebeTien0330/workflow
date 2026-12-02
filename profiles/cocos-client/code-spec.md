# 客户端代码规范

> 适用范围：Cocos Creator 3.x 项目的 `assets/script/` 下所有 TypeScript。**规则跨项目通用。**
> 定位：**规范**，不是教程。系统怎么用看同目录的 `README.md`，这里只讲「代码怎么写」。
> 数字来源：`baseline.md`（2026-12-02 实测）。

**怎么读这篇**：内容分两类，别混着看。

- **规则** —— 能搬到任何 Cocos 项目。判断依据是引擎行为或代码结构，不是「别人都这么写」。
- **基线** —— 某个项目测出来的数（54 个 `.ts`、30 个组件类、多少处违规）。文中「现状」「现在」一律指这份快照，它只用来证明规则不是空谈、并给出整改优先级，**不是标准值**。

换项目只换基线，规则不动。写进这里的每一条，要么来自实测统计，要么来自一个已经踩过的坑；不写「通用最佳实践」——那种句子没法判断对错。

**贯彻方式跟规范本身要分开。** 规范是「什么算对」，工具是「怎么让人做到」。

基线项目选了轻量路线：单人 + AI 协作，不上 ESLint，靠三件事落地——写代码时对照、提交前跑第十七节的自检、改动老文件时顺手改。这是取舍，不是标准。你的项目要接 ESLint / prettier / 提交钩子，规则一条都不用改，只是执行从"自觉"变成"拦住"。

无论走哪条路，有一条不变：**不要为了"统一"去制造纯格式化的巨型 diff。** 改格式就单独一个提交，别混在功能里。

## 一、与 README 的分工

| 文档 | 回答什么 |
|---|---|
| `README.md` | Box 有哪些服务、`requestAsync` 怎么调、加界面做几步 |
| 本文 | 类怎么命名、异步怎么收尾、日志怎么打、什么不该写 |
| `prefab-spec.md` | 节点怎么摆、层级怎么分、九宫格/Widget/Layout 怎么配 |

两者有一条冲突时，以**代码的实际行为**为准，然后回来改文档。文档写错比没写更糟，因为它会被照着执行。

## 二、分层与归属

```
assets/script/
├── core/       基础设施：网络、UI、事件、定时器、资源、配表、日志
├── module/     业务界面：每个 Panel/Widget 一个组件
├── config/     运行时配置（只有一个 config.ts）
└── @type/      类型补丁（Component 事件方法）
```

这是基线项目的分层。**规则只有一句：基础设施和业务分开放，基础设施不许反向依赖业务。** 目录叫什么名字随项目，`core` / `infra` / `common` 都行，但那条依赖方向不能反。

**判断一段代码放 `core` 还是 `module`**：它认不认识具体的玩法名词。

- 出现 `Bag`、`Room`、`Practice` 这类业务词汇 → `module`
- 只处理通用机制（连接、缓存、加载、计时） → `core`
- `core` 里**不许 import `module` 的东西**。现有做法是注入：`GameInit` 把等待圈、断线界面传给网络层，网络层只认接口。这条别打破，破了之后 core 就没法单独复用。

上面那条只看词汇，会误判一类东西：**纯算法服务**。`MapGenerator` 满口玩法词汇（`Cell`、`MapType`），却在 `core/`，因为它不碰节点、不碰网络、需要全局唯一。这种情况的判断顺序在第十四节，加算法前先看一眼。

**新增全局服务必须三步**：写类 → 在 `GameInit.init()` 里 `Box.add` → 业务侧 `Box.get`。

```ts
// GameInit.init() 中的既有写法，跟住这个形式
if (!Box.get(MyService)) {
    Box.add(new MyService());
}
```

顺序有讲究：`ResourceManager` 要在任何界面加载前、`ProtocolHandler.connect()` 要在 UI 注入后。加新服务时想清楚它依赖谁，插在对应位置，不要一律加在末尾。

### `module/` 内部的三层结构（强制）

每个业务模块内部固定三种角色，按文件名前缀区分：

```
module/bag/
├── PanelBag.ts          Panel*   全屏面板，一个模块一个，是入口
└── WidgetBagItem.ts     Widget*  局部组件，列表项、可复用块
```

| 前缀 | 是什么 | 有没有 Prefab | 谁创建 | 现状 |
|---|---|---|---|---|
| `Panel` | 全屏界面，走 `PanelLayer` | 有 | `createPanel(name)` | 每个模块 1 个 |
| `Widget` | 局部块，挂在某个 parent 下 | 有 | `createWidget(name, parent)` 或 `instantiate(prefab)` | 每个模块 N 个 |

**`Item*` 这层目前不存在，别为了凑结构硬造。** 数据包装现在直接用 PB 生成的类型（`Item`、`RoomInfo`）加一个 `Record<string, Node>`，没有独立的类。真要写"不挂节点、纯逻辑"的类时再用 `XxxItem` 命名，但不要新建空壳。

**新模块必须建目录**，不要把所有 Panel 平铺在 `module/` 根下。现在 `arena`、`bag`、`lobby`、`start`、`practice` 都是这个结构，`common/`、`component/`、`effect/` 是跨模块公共件，属于例外。

判断放哪：**只被一个模块用 → 放那个模块目录**；**被两个以上模块用 → 放 `module/component/`**。现在 `WidgetProgressBar` 放在 `component/` 是对的，它被 `start` 和后续模块共用。

### 分包：先按目录守边界

后续要分包，但具体方案未定。这一条现在只要求一件事：**资源目录边界 = 未来分包边界**（详见 `asset-spec.md`），代码侧不要出现跨模块的相对路径依赖——统一走 `@game/module/xxx/yyy` 别名，别写 `../../other/yyy`。这样将来真要按 bundle 切时，改的是加载入口，不是满工程的 import。

## 三、命名

### 文件与类同名

30 个组件类，29 个与文件名完全一致，唯一例外是 `core/timer/Task.ts` 里写的 `@ccclass('task')`。

**规则：文件名 = 类名 = Prefab 名 = `resourcesMap` 的 key。** 这不是审美问题，`UIManager` 靠名称前缀分发：

```ts
// UIManager.create() 的真实逻辑
if (name.startsWith('Panel'))  → PanelLayer
if (name.startsWith('Toast'))  → ToastLayer
if (name.startsWith('Widget')) → 调用方传入的 parent
```

所以 `PanelFoo.ts` ↔ `PanelFoo.prefab` ↔ `PanelFoo` 这个 key，四处必须一致。改名时四者同改，否则 `create("PanelFoo")` 会静默返回 `undefined`（它 `return;` 了，不报错）。

### 前缀决定层级

| 前缀 | 挂载层 | 用途 |
|---|---|---|
| `Panel` | `PanelLayer` | 全屏面板 |
| `Widget` | 调用方 parent | 局部组件 |
| `Toast` | `ToastLayer` | 提示（目前 0 个，属于预留） |

`Toast` 前缀现在没有任何 Prefab，别新建——要么补齐这条链路，要么删掉 `UIType.TOAST` 分支。

### 字段与方法

```ts
✅ private bagItems: Item[];
✅ private curSelectedItem: Item;
✅ private _startEvtId: number = 0;      // core 层的写法
✅ private startEvtId: number = 0;       // module 层的写法
❌ private WidgetProgressBar: WidgetProgressBar;   // 字段名不该大写、不该与类名同名
❌ private lbEnergy2: Label;
```

- 字段与方法一律 `camelCase`
- 布尔用 `is` / `has` 开头：`isDragging`、`watching`
- 私有字段的 `_` 前缀：**按目录归属，各保持现状**——`core/` 下用 `_`（11 处），`module/` 下不用（201 处 vs 24 处）
- **同一个文件里不能混用两套。** 改老文件时跟住它现有的写法，别在这个文件里新增另一种风格
- `@property` 字段名要能读出用途：`lbItemName`、`btnReturn`、`tabRole`，不要 `label1`、`node2`
- **`@property` 字段名就是 Prefab 里的序列化 key，改一个字段名要同步改 Prefab**，否则那个槽静默变空（详见第四节）


### 常量

```ts
✅ const GOLD_ID = "1";                       // 文件内常量
✅ export const EVENT_START_GAME = "...";     // 跨文件事件名
❌ const goldId = "1";                        // 看起来像变量
```

全大写下划线，放在文件顶部或就近。**只有跨文件复用的才 export**，本地常量不要污染导出面。

### 事件名

集中在 `core/event/defines.ts`，全大写。现状是混合的：

```ts
EVENT_START_GAME          // ✅ 常量
this.onEvent("onCreateRoom", {})   // ❌ PanelArena 里的裸字符串
```

`WidgetLobbyEntrance` 的 `config.event` 来自配表，属于数据驱动，可以例外。**新增事件必须进 `defines.ts`**，裸字符串搜不到、拼错了也不报错。

## 四、组件写法

### 模板

新建面板或组件，从这个骨架起：

```ts
import { _decorator, Component, Label, Node } from 'cc';
import { Box } from '@game/core/box/Box';
import { LOG, Logger } from '@game/core/logger/logger';
import { TableManager } from '@game/core/common/TableManager';
const { ccclass, property } = _decorator;

@ccclass('PanelFoo')
export class PanelFoo extends Component {

    @property(Node)
    private btnReturn: Node;

    @property(Label)
    private lbTitle: Label;

    private items: string[] = [];

    async start() {
        await this.init();
    }

    protected onDestroy(): void {
        // 取消订阅、移除 hook、注销 notify，全放这里
    }

    private async init() {
        this.btnReturn.on(Node.EventType.TOUCH_END, this.onReturn, this);
        const { err, res } = await Box.get(TableManager).fetchTable('foo');
        if (!this.isValid) {
            return;
        }
        if (err || !res) {
            Logger.logfile(LOG.ERROR, 'PanelFoo: fetch foo failed');
            return;
        }
        this.lbTitle.string = res.title;
    }

    private onReturn() {
        Box.get(UIManager).closePanel(this.node);
    }
}
```

### 生命周期怎么选

| 场景 | 用哪个 | 现状 |
|---|---|---|
| 组件自己启动 | `async start() { await this.init(); }` | `PanelBag`、`PanelLobby` 都是这个形式 |
| 由父级传入参数再初始化 | 公开 `init(...)`，父级 `getComponent(X)?.init(data)` | `WidgetBagItem.init(item)` |
| 引导类组件（GameInit） | `onLoad` | 唯一一处 |

**不要留空的 `update()` 和空的 `start()`。** 基线 module 下有 24 个空 `update()`、8 个空 `start()`，全是模板生成的噪声，删除即可——引擎不需要占位方法，留着只会让人以为里面有逻辑。

**`start` 里不要做重活。** `start` 是同步返回的，`async start` 只是吞掉了 Promise，界面会先显示再填数据。要显示加载态就显式 `createPanel` 前挂等待圈，别指望 `await` 能挡住渲染。

### `@property` 声明

按顺序问三个问题：

1. **要不要拿它做节点操作**（`.on()` 注册点击、`active` 开关、`addChild`、`setPosition`）？
   要 → 声明 `Node`
2. **是不是每处用法都在 `getComponent` 拿同一个组件**？
   是 → 直接声明那个组件类型
3. **两者都要**？→ 声明组件类型，节点操作改用 `.node`

```ts
✅ @property(Label)  private lbTitle: Label;          // 只赋值给 .string
✅ @property(Sprite) private avatar: Sprite;          // 只赋值给 .spriteFrame
✅ @property(Node)   private btnReturn: Node;         // 要 .on(TOUCH_END)
✅ @property(Sprite) private color: Sprite;           // 组件类型 + this.color.node.active
❌ @property(Node)   private lbTitle: Node;           // 然后每处 getComponent(Label)
```

现状：`@property(Node)` 62 处、具体组件类型 55 处，`module` 下 `getComponent()` 37 次。**保留 Node 的 62 处里，20 处用于 `.on()` 注册点击、13 处用于 `.active` 开关、5 处 `getChildByName`、4 处 `addChild`——这些都是节点操作，声明成组件反而是错的。**

#### 改 `@property` 类型会动 Prefab，这是唯一需要开编辑器的改动

Prefab 里字段存的是数组下标：

```json
{ "__type__": "bedf55bCZ5Gr469YF99J4kf",   // 脚本 uuid 的压缩形式
  "detailColor": { "__id__": 259 } }        // 259 指向的对象
```

声明是 `Node` 时，`259` 指向**节点**；声明成 `Sprite` 后，这个位置必须是 **Sprite 组件**。类型不符时槽会变空，`this.detailColor` 就是 `null`，**不报错，直到你访问它的属性才崩**。

三种处理方式，按可靠性排序：

| 做法 | 做法 | 适用 |
|---|---|---|
| 改 Prefab 数据 | 把 `{__id__: 节点}` 改成 `{__id__: 该节点上的组件}` | 能用脚本定位时，最省事 |
| 编辑器重拖 | 打开 Prefab，把节点拖到槽上，编辑器自动取组件 | 嵌套预制体等脚本处理不了的情况 |
| 不改类型 | 保持 `Node` + `onLoad` 里缓存一次 `getComponent` | 字段同时要做节点操作时 |

**字段改名同理**——名字就是 key，改名后旧 key 的数据不会被读取。改名必须同步改 Prefab 的 key。

#### 本次已完成的改造（2026-12-02）

| 文件 | 字段 | 改动 | Prefab 同步方式 |
|---|---|---|---|
| `arena/WidgetRoomItem.ts` | `roleImg` | `Node` → `Sprite` | 节点 25 → 组件 28 |
| `bag/PanelBag.ts` | `detailImage` | `Node` → `Sprite` | 节点 253 → 组件 256 |
| `bag/PanelBag.ts` | `detailColor` | `Node` → `Sprite` | 节点 259 → 组件 270 |
| `bag/WidgetBagItem.ts` | `color` | `Node` → `Sprite` | 节点 9 → 组件 12 |
| `bag/WidgetBagItem.ts` | `imgItem` | `Node` → `Sprite` | 节点 16 → 组件 19 |
| `bag/WidgetBagItem.ts` | `lbCount` | `Node` → `Label` | 节点 41 → 组件 44 |
| `lobby/WidgetInitRoleItem.ts` | `role` | `Node` → `Sprite` | 节点 3 → 组件 6 |
| `lobby/WidgetPlayerInfo.ts` | `avatar` | `Node` → `Sprite` | 节点 10 → 组件 13 |
| `start/PanelStart.ts` | `WidgetProgressBar` → `progressBar` | 字段改名 | 键名同步 |
| `start/PanelStart.ts` | `WidgetLoginBox` → `loginBox` | 字段改名 | 键名同步 |

有一处**故意没改**：`lobby/PanelLobby.ts` 的 `playerInfo`。它指向的是嵌套预制体实例（`WidgetPlayerInfo.prefab` 整个挂进来），组件不在当前 Prefab 文件里，`mountedComponents` 为空，脚本无法定位，只能手工重拖。留 `Node` + `getComponent` 是更稳的选择。


### 字段初始化

```ts
✅ private items: Item[] = [];
✅ private tween: Tween<Node> | null = null;
✅ @property(Label) private lbTitle: Label;      // @property 不写初始值
```

`@property` 字段不赋初值（编辑器会填），普通字段必须初始化或声明为可选——`strictNullChecks` 是关的，不初始化就是 `undefined`，读的时候不会报错，用到才炸。

## 五、异步规范

这一节是当前最大的问题区：`module` 下 37 个 `async` 方法，只有 `WidgetPlayerInfo`、`WidgetBagItem` 两个组件做了组件有效性检查。

**适用边界：只约束新增代码。** 存量 15 个文件不要求补——这是单人工程，一次性翻 15 个文件的异步链路，引入 bug 的概率大于修掉的概率。判断标准很简单：**新写的 `async` 方法，五个规则全适用；改到老方法时，顺手补上你正在改的那一段。**


### 规则一：`await` 回来后必须查 `this.isValid`

组件可能在等待期间被销毁（关闭面板、切场景）。`await` 之后访问 `this.node`，轻则白改一次数据，重则抛错。

```ts
// WidgetBagItem 的正确写法，照抄这个形式
const ret = await Box.get(TableManager).fetchTable('const', 'ITEM_QUALITY');
if (!this.isValid || ret.err || !ret.res) {
    return;
}
```

**每一个 `await` 之后、每一次 `this.xxx` 之前，都要有这一句。** 一个方法里有两个 `await` 就写两次。

### 规则二：过期结果要丢掉

异步回来时，用户可能已经切到别的对象了。判断依据是「我要的结果还是当前想要的吗」：

```ts
// WidgetPlayerInfo 的正确写法
const spriteFrame = await Box.get(ResourceManager).loadSprite(roleInfo.image);
if (!this.isValid || getPlayer().data.roleId !== roleId) {
    return;            // 加载期间换了角色，这次结果作废
}
this.avatar.spriteFrame = spriteFrame;
```

典型场景：列表项快速点击、角色切换、房间刷新。只查 `isValid` 不够——组件还活着，但数据已经过时了。

### 规则三：不要在循环里 `await`

```ts
// ❌ PanelBag.init() 现有写法：N 个物品串行加载，第 10 个要等前 9 个
for (const item of items) {
    await this.initBagItem(item);
}

// ✅ 并发加载，再按顺序组装
const results = await Promise.all(items.map((item) => this.loadItemData(item)));
if (!this.isValid) {
    return;
}
```

`Promise.all` 有一个失败就整体 reject，需要容错就 `Promise.allSettled`。并发数量大时（比如 60 个格子）要分批，避免同时打满资源和网络。

### 规则四：`fetchTable` 的错误必须判

返回结构是 `{ err, res }`，不会 `throw`：

```ts
✅ const { err, res } = await Box.get(TableManager).fetchTable('item', id);
   if (err || !res) { Logger.logfile(LOG.ERROR, '...'); return; }

❌ const ret = await Box.get(TableManager).fetchTable('item', id);
   const displayItem = intersectMerge(ret.res, item);   // PanelBag 现有写法，err 时 res 是 null
```

### 规则五：协议回包必判 `Code.OK`

```ts
const response = await Box.get(ProtocolHandler).requestAsync(C2SJoinRoom, S2CJoinRoom, {...});
if (response.code !== Code.OK) {
    Logger.logfile(LOG.ERROR, `join room failed: ${response.code}`);
    return;
}
```

现有 6 处调用全部这样写，保持一致。**注意 `requestAsync` 也会 reject**（超时 15s），需要兜底时包 `try/catch`，但不要在 catch 里静默吞掉。

## 六、日志

两套写法并存：`Logger` 77 处、`console` 38 处（其中 `ProtocolHandler` 26 处）。

**两者都可以用，不分对错，按用途选：**

| 场景 | 用哪个 | 理由 |
|---|---|---|
| 需要留痕、要按等级过滤、以后接远端上报 | `Logger.logfile` | 带时间戳和等级，`sendToRemoteLogServer` 接上后调用点不用改 |
| 临时排查、看对象内容、启动早期 | `console` | 直接展开对象，`Logger` 只吃字符串 |

```ts
✅ Logger.logfile(LOG.ERROR, `create room failed: ${response.code}`);   // 要留痕
✅ console.log("preloadScene", completedCount, totalCount);            // 排查期看进度
❌ Logger.logfile(LOG.INFO, JSON.stringify(obj, null, 2));              // 该用 console 的场景硬塞给 Logger
```

**唯一的要求是同一个文件里别两边混着打同一件事。** 一个流程要么走 `Logger`，要么走 `console`，否则排查时得搜两遍。

`Logger` 的等级怎么选：


| 等级 | 用途 |
|---|---|
| `ERROR` | 请求失败、数据缺失、逻辑不满足前提，**需要人去看** |
| `WARN` | 降级、重试、可恢复的异常 |
| `INFO` | 关键流程节点：登录、重连、切场景 |
| `DEBUG` | 开发期细节，默认不进产物 |

日志文案带上下文，方便搜：

```ts
✅ `C2SQueryRoomList failed, result ${response.code}`
❌ `失败了`
```

## 七、事件与监听

`GameInit` 把 `listen` / `cancel` / `onEvent` 装到了 `Component.prototype` 上（类型补丁在 `@type/ComponentEventMethods.d.ts`），所以组件里直接 `this.listen(...)`。

### listen 与 cancel 必须配对，且 `once` 参数要一致

```ts
// PanelStart 的正确写法
start() {
    this._startEvtId = this.listen(EVENT_START_GAME, this.onStartGame.bind(this));
}

protected onDestroy(): void {
    this.cancel(EVENT_START_GAME, this._startEvtId, false);   // 第三参数与 listen 一致
}
```

`cancel(eventName, evtId, once)` 的第三个参数决定去哪个表里找：`listen` 注册的是普通表，`cancel` 传 `true` 就找 once 表，找不到就静默失败。**参数不一致 = 没取消掉，而且没有任何提示。**

### 不要省略 evtId

```ts
❌ this.cancel("SOME_EVENT");        // 会把这个事件名下的所有监听清掉，包括别人的
✅ this.cancel("SOME_EVENT", id);    // 只摘自己那条
```

### 推送订阅同理

```ts
// PanelRoom 的写法
initRoomInfo(roomInfo: RoomInfo) {
    Box.get(ProtocolHandler).onNotify(NotifyRoomInfo, this.onNotifyRoomInfo, this);
}

onDestroy() {
    Box.get(ProtocolHandler).offNotify(NotifyRoomInfo);
}
```

`offNotify` 是按协议类注销的，同一协议只能有一个回调——**多个界面要同时收同一条推送时不能用 `onNotify`**，改用 `EventManager` 转发。

### Monitor hook 也要在 onDestroy 摘掉

```ts
// WidgetPlayerInfo 的既有做法
private watchPlayerData() {
    if (this.watching) { return; }          // 幂等，防重复注册
    const monitor = Box.get(MonitorFactory);
    monitor.addHook("player.roleId", this.onRoleIdChange);
    this.watching = true;
}

private unwatchPlayerData() {
    if (!this.watching) { return; }
    const monitor = Box.get(MonitorFactory);
    monitor.removeHook("player.roleId", this.onRoleIdChange);
    this.watching = false;
}
```

hook 回调是箭头函数字段（`private onRoleIdChange = (...) => {}`），这样引用稳定，`removeHook` 才匹配得上。写成普通方法再 `.bind(this)`，每次 bind 得到新函数，摘不掉。

## 八、数据流纪律

README 里那张图讲清了链路，这里只补三条「不该做」：

**一、界面不直接改 `Player` 数据。** 改动只应该来自协议回包后的 `RemoteSync`。界面自己 `player.data.gold = 999` 会让本地和服务端不一致，下次推送到就跳回去。

**二、展示刷新走 Monitor，不要互相调用。** A 界面需要知道金币变了，就 `addHook("player.gold")`，不要去 `getComponent(PanelB).refresh()`。后者会让界面之间长出一张依赖网。

**三、单例不要自己 `new`。** 现有反例：`Player` 构造函数里 `this.cache = new Cache()`，绕过了 Box，其他地方想拿这个 Cache 拿不到。新服务走 `Box.add` + `Box.get`。

另外 `Box.get()` 找不到时返回 `null`，不报错：

```ts
❌ Box.get(MyService).doSomething();     // MyService 没注册 → TypeError: Cannot read property
✅ const svc = Box.get(MyService);
   if (!svc) { Logger.logfile(LOG.ERROR, 'MyService not registered'); return; }
```

调试期想快速定位，用 `Box.getByClass()`——它会打日志说明是「没注册」还是「注册了但为空」。

## 九、类型

`tsconfig.json` 里 `strict: false`、`strictNullChecks: false`。这是既有事实，不要求改（改了整个工程会报上千个错），但要靠纪律补偿：

- **函数入参和返回值写全类型**，尤其是对外公开的方法
- **`any` 不要用在跨模块边界上**。现状 107 处，集中在 `Monitor.ts`(22)、`ProtocolHandler.ts`(14)、`Websock.ts`(10) ——这些是通用层，用 `any` 合理；业务层别学
- 从 `@pb/*` 拿到的都是生成的强类型（`Item`、`BagType`、`RoomInfo`），**能用就用**，不要 `as any` 抹掉
- 可选字段访问用 `?.`，`PanelBag` 里 `node.getComponent(WidgetBagItem)?.init(...)` 是对的

## 十、格式

| 项 | 规范 | 现状 |
|---|---|---|
| 缩进 | 4 空格 | 50 个文件纯空格，2 个纯 Tab（`Heartbeat.ts`、`ResourceManager.ts`），1 个混合（`utils.ts`） |
| 引号 | 单引号 | 单 258 处 / 双 298 处，两套并存 |
| 分号 | 语句末尾加分号 | 基本一致 |
| 相等 | `===` / `!==` | 39 处松散相等 |
| 行宽 | 120 字符内 | — |

**缩进和引号不强制整改存量**（改一遍会产生一个纯格式化的巨型 diff，回顾不到任何逻辑），但**新增文件按上表写**，`Heartbeat.ts`、`ResourceManager.ts`、`utils.ts` 三个 Tab 文件下次改动时顺手转成空格。

`===` 要区分对待：

```ts
✅ if (response.code !== Code.OK)                 // 数字比数字
✅ if (String(item.id) === itemId)                 // 显式转换后严格比较
❌ if (String(item.id) == itemId)                  // Player 现有写法，靠隐式转换
```

松散相等真正的风险不是 `code != Code.OK` 这种同类型比较，而是**依赖隐式转换的比较**：`1 == "1"` 为真、`null == undefined` 为真。凡是靠转换凑合的，先显式转再严格比。

工程没有 ESLint / Prettier，`.vscode` 里只有调试配置。**决定不引入**：单人开发，配工具链的收益抵不上维护成本，而且全量格式化会让 `git blame` 那一层历史失效。格式靠自觉，配合第十七节的自检命令兜底。


## 十一、注释

- **解释为什么，不解释是什么。** `// 等待当前输入事件循环完成后再切换场景，避免 camera 失效导致 engine 抛错`（`PanelStart` 里这句就是好注释）比 `// 加载场景` 有用得多
- 有副作用、有顺序要求、有历史包袱的地方必须写
- `TODO` 要带上下文：`// TODO(名字): 切到远端日志后删除` ，不要只写 `// TODO`
- 用中文。现有代码里中文注释和中文日志是主流，保持一致
- 过期注释比没有注释更糟——改了逻辑顺手删掉旧注释

## 十二、动画与定时器

项目里 8 处 `tween`、12 处 `schedule`、13 处 `setTimeout`，全部留有引用可停；**业务层没有一处 `schedule` / `setTimeout`**——这不是巧合，是两条规则被无意中遵守了。这一节把它们写明确。

### tween 必须能停

两种写法并存，差别不在风格，在于能不能停下来：

| 写法 | 文件 | 后果 |
|---|---|---|
| 存 `this._tween`，重播前 `stop()` | `WidgetWaiting`、`WidgetProgressBar`、`WidgetNetworkError` | 可重入、可清理 |
| 直接 `.start()`，不留引用 | `WidgetPopupScale`、`WidgetPopupScaleClose`、`WidgetHoverScale` | 重播即叠加 |

**规则：同一个节点、同一个属性上，第二次启动 tween 前必须停掉第一个。**

Cocos 的 tween 不会自动覆盖同类动画。两个 tween 同时改 `node.scale`，每帧各自写一次，结果是抖动、最终值取决于谁后结束。`WidgetHoverScale` 的注释写着「停止之前的动画并开始新的放大动画」，但代码里没有 `stop`——快速移入移出两次，缩放会叠到 1.21 再回弹。注释和代码不一致时，以代码为准。

照抄 `WidgetWaiting` 的形式：

```ts
private _tween: Tween<Node> | null = null;

private play() {
    this._tween?.stop();                       // 重播前先停
    this._tween = tween(this.node)
        .to(0.2, { scale: v3(1, 1, 1) })
        .call(() => { this._tween = null; })   // 播完释放引用
        .start();
}

protected onDestroy(): void {
    this._tween?.stop();                       // 节点销毁前停
    this._tween = null;
}
```

`onDestroy` 里必须停：tween 的 target 被销毁后仍会推进，引擎会告警 `target is destroyed`，`call` 回调还可能访问已释放的节点。

一次性的、不会被连续触发的动画（`PanelArena` 刷新按钮转一圈）可以不留引用，前提是入口有防重入——那里靠按钮点击，天然不会同时触发两次。

### 定时器只用 `Timer`

`schedule` 12 处**全部在 `core/timer/Task.ts` 内部**，`setTimeout` 分布在 `Heartbeat`、`ProtocolHandler`、`Timer`、`Task`——**都在 `core/`**。业务层用的是 `Timer`。

```ts
// PanelPracticeGame 的写法，业务侧唯一一处定时器
const timer = Timer.getTimer();
timer.startTick(this.timerName, 0, (timeStr: string) => {
    if (!this.hasStarted || this.isOver) { return; }
    this.lbTime.string = timeStr;
}, TIMER_FREQUENCY.S);
this.timerStarted = true;

// 停的时候用同一个名字
private stopTimer() {
    if (!this.timerStarted) { return; }        // 幂等，防重复停
    Timer.getTimer()?.stopTick(this.timerName);
    this.timerStarted = false;
}
```

三条规则：

- **业务层的定时/延时一律走 `Timer`**，具名。具名才能在 `onDestroy` 里按名字停。
- **不用 `this.schedule`**：它绑在组件上，要停得自己留 callback 引用，而 `Timer` 只需要一个字符串名字。
- **不用 `setTimeout`**：拿不到剩余时间，也没法在切场景时统一清掉。

「只延迟一次」用 `Timer` 的单次接口，不要 `tween().delay().call()` 或 `setTimeout` 凑。

### 组件动画的挂载要求

`WidgetPopupScale` 等三个组件必须挂在界面根节点、且一个节点只挂一个——`code-spec` 管不到这一层，见 `prefab-spec.md` 第十节。代码侧只需要保证取组件的写法是 `this.node.getComponent(WidgetPopupScaleClose)?.close(...)`：取不到就跳过动画直接执行回调，不报错。现有 9 处都是这个写法，别改成断言。

## 十三、节点创建与销毁

`instantiate` 7 处、`addChild` 8 处、`destroy` 6 处。框架和业务的职责在这里必须分清，混淆的代价是关不掉的界面和清不掉的订阅。

### Panel / Toast 只能由 `UIManager` 创建

`UIManager` 内部完成 `instantiate → addChild → destroy` 全流程（`createPanel`、`createToast`、`close`）。业务侧写 `instantiate(panelPrefab)` 会绕过 `PanelLayer` 挂载、`UIManager` 的登记和 `close` 的统一清理，面板就再也关不掉了。

业务只有两个入口：`createPanel(name)`、`createWidget(name, parent)`。

### Widget 列表项由业务自己建

动态列表（背包格、房间项、地图格、功能图标）是业务的职责，4 处写法一致：

```ts
// PanelBag / PanelArena / WidgetFunctions / PanelPracticeGame
const node = instantiate(prefab);
this.items.addChild(node);
node.getComponent(WidgetBagItem)?.init(item);
```

`getComponent` 后面用 `?.`：Prefab 挂错脚本时不会崩，但那一项不会初始化——配合 `check-prefab.py` 能查出来。

### 清空列表用 `destroyAllChildren`

```ts
// ❌ 现状：PanelArena:77、PanelPracticeGame:103
this.gamezone.removeAllChildren();

// ✅ 改成
this.gamezone.destroyAllChildren();
```

`removeAllChildren` 只断开父子关系，**不调用子节点的 `onDestroy`**。被移除的 Widget 里的 `listen`、`onNotify`、`Monitor.addHook` 全部不会注销，回调仍指向已经不显示的界面。节点本身也要等 GC 才回收。

这两个文件目前靠「移除后立刻重新创建」掩盖了问题，但旧节点上的 hook 已经在 `MonitorFactory` 里挂着了——切几次难度，玩家数据的 hook 就会多出几份。

### 自己创建的节点自己负责

- 动态创建且**不放进列表**的节点（弹窗、临时提示），关闭时 `destroy()`，不要只 `active = false`——后者会把订阅一起留着
- 组建的节点在父界面 `onDestroy` 里统一清（`destroyAllChildren` 或逐个 `destroy`）
- 不要对共享的 Prefab 资源调 `destroy`，只销毁 `instantiate` 出来的实例

## 十四、错误处理与分层边界

### 只在会抛错的边界 `try/catch`

15 处 `try/catch`，分布很集中：

| 位置 | 处数 | 为什么在那 |
|---|---|---|
| `core/network/ProtocolHandler.ts` | 8 | protobuf 编解码、WebSocket 收发 |
| `core/network/Heartbeat.ts`、`RemoteSync.ts` | 2 | 同上 + 增量写入 |
| `module/player/Cache.ts` | 3 | `localStorage`（可能被禁用、可能超配额） |
| `core/monitor/Monitor.ts` | 1 | hook 回调里，防止一个界面抛错打断其他界面 |
| `module/component/NetworkUI.ts` | 1 | 业务侧唯一一处，包的是网络重连调用 |

**规则：只在「会 throw 的边界」捕获**——`JSON.parse`、`localStorage`、protobuf 编解码、WebSocket 构造。业务逻辑本身不 `try/catch`，用返回值判断：`{ err, res }`、`Code.OK`、`this.isValid`。

理由不是"少写 try 更干净"，而是：**业务层包了 try，就把本该暴露的 bug 变成了静默失败**。一张配表字段写错，`catch` 里打一行日志，界面就空着——没人知道为什么空。

`catch` 里必须做两件事之一：

```ts
try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : null;
} catch (e) {
    Logger.logfile(LOG.WARN, `Cache: parse ${key} failed, drop it`);  // 留痕
    return null;                                                      // 明确降级
}
```

- **不许空 catch**
- **不许只 `console.log(e)` 然后继续往下走**——那等于假装没发生
- 降级要写清楚降到什么（返回 null、用默认值、还是重试）

### 分层判断的一个例外：纯算法服务

第二节说「出现 `Bag`、`Room` 这类业务词汇 → `module`」，这条有个例外，项目里已经存在：

`core/common/MapGenerator.ts` 是扫雷地图生成器，`import` 了 `@pb/game` 的 `Cell` / `MapType`，**满口玩法词汇**，但它在 `core/`，还在 `GameInit` 里注册进了 `Box`。

它成立的原因是三条同时满足：

1. **不碰节点**（没有 `Node` / `Component` 参数）
2. **不碰网络和配表**（输入是数字，输出是二维数组）
3. **需要全局唯一**（`Box.get(MapGenerator).generate(...)`）

所以判断顺序改成三步，别只看词汇：

| 问 | 是 → |
|---|---|
| 依赖节点、网络、配表？ | `module/`，跟着业务走 |
| 需要全局唯一实例？ | `core/` + `Box.add`（像 `MapGenerator`） |
| 只被一个模块用的无状态算法 | 放那个模块的目录，不要进 `core/` |

严格按第三条，`MapGenerator` 应该在 `module/practice/`。它现在是全局服务，属于既有选择，登记在第十八节，不要求改——但如果新增的算法只服务一个模块，别学它。

## 十五、禁止事项

| 禁止 | 原因 |
|---|---|
| 手改 `assets/pb/*` | 协议生成物，下次生成会被覆盖 |
| 手改 `assets/resources/tables/*.json` | 导表产出，应改 Excel |
| 在 `core` 里 import `module` | 破坏分层，core 不再可复用 |
| 用具体 Prefab 脚本做网络层回调 | 用 `registerWaitingUI` / `registerNetworkErrorUI` 注入 |
| `resources.load("images/xxx")` 写死路径 | 走 `ResourceManager` + key |
| 在 `start` 里 `new` 全局服务 | 走 `Box.add` |
| 空的 `update()` / `start()` | 噪声，让人误以为有逻辑 |
| 同一流程混用 `Logger` 和 `console` | 排查时得搜两遍 |
| 改 `@property` 类型或字段名后不同步 Prefab | 槽会静默变空，运行时才崩 |

## 十六、新增一个界面的动作清单

1. Prefab 命名 `PanelFoo` / `WidgetFoo`，放 `assets/resources/prefabs/<模块>/`
2. 脚本同名放 `assets/script/module/<模块>/Foo.ts`，`@ccclass('PanelFoo')`
3. 按第四节模板写，`@property` 用具体组件类型
4. 跑 `python tools/genImagePathMap.py` 生成映射
5. 在编辑器里把节点拖到每个 `@property` 槽上——**这一步漏一个，那个槽就是 null**
6. `Box.get(UIManager).createPanel('PanelFoo')` 或 `createWidget('WidgetFoo', parent)`
7. 需要数据：`fetchTable` + `isValid` 检查；需要刷新：`addHook` + `onDestroy` 摘掉
8. 有动画：`tween` 存 `_tween`，重播前 `stop()`，`onDestroy` 里停；有定时：走 `Timer` 具名，`onDestroy` 里 `stopTick`
9. 动态列表：`instantiate` + `addChild`，清空用 `destroyAllChildren`，不用 `removeAllChildren`
10. 自查：无空 `update`、`onDestroy` 里把订阅都注销了、跑一遍第十七节的七条命令

## 十七、自检

没有 lint，也没有测试，这七条命令就是全部的质量兜底。**新提交的代码应该零命中**，存量命中数记在注释里，用来判断有没有恶化：

```bash
cd assets/script

# 1. 空 update（基线 24 处，模板噪声）。grep 版会漏掉多行写法，用下面这行准
python3 -c "
import re,glob
print(sum(len(re.findall(r'update\s*\([^)]*\)\s*\{\s*\}', open(f).read()))
          for f in glob.glob('module/**/*.ts', recursive=True)))"

# 2. 有异步但没有 isValid 检查的组件（基线 15 个文件，存量不动）
for f in $(grep -rl "async " --include=*.ts module/); do
  echo "$(grep -c 'async ' $f) $(grep -c 'isValid' $f) $f"
done | awk '$1>0 && $2==0 {print "  缺 isValid 检查:", $3}'

# 3. 裸字符串事件名（基线 0，增量应为 0）
grep -rn "onEvent(\"" --include=*.ts module/ | wc -l

# 4. 业务层直接调资源 API（应为 0）
grep -rn "resources\.load(" --include=*.ts module/ | wc -l

# 5. @property 与 Prefab 的绑定是否完整（应为 0）
python3 <workflow>/scripts/check-prefab-binding.py

# 6. tween 没留引用，停不掉（基线 0，增量应为 0）
# 判据是文件里有没有 Tween< 类型的字段，不是有没有名叫 _tween 的变量
grep -rl "tween(" --include=*.ts module/ | xargs grep -L "Tween<"

# 7. removeAllChildren，子组件 onDestroy 不触发（基线 0，增量应为 0）
grep -rn "removeAllChildren()" --include=*.ts module/
```

第 4 条只查 `module/`，不是全工程。基础设施层（资源、配表）当然要直接调 `resources.load`，那是它的职责；**规则是业务代码不许碰**。之前这条写成全工程扫描，跑出来 4 处全是 `ResourceManager` 和 `TableManager` 自己的实现，属于命令写错，不是代码违规。

跑完对着看：

- 第 2 条列出**所有有异步但没做有效性检查的组件**，这是唯一一类会真的在运行时崩的问题；增量代码不许进这个列表
- 第 5 条最容易被忽略：字段改名、类型改错、Prefab 没保存，都会让槽静默变空，运行时才 `Cannot read property of null`
- 第 6 条查的是"这个文件用了 tween 但没存 `_tween`"，命中不代表一定有问题（一次性动画可以不留引用），但**被反复触发的动画必须能停**
- 第 7 条命中说明有一批子组件的 `onDestroy` 从来没跑过，订阅和 hook 还在
- 第 1、3 条是纯噪声，不影响运行，但会让人误以为那里有逻辑
- 第 4 条守住"资源只走 map"这条线


## 十八、存量问题

**这一节是基线的存量快照，不是规范要求。** 新项目的基线里，这三类应该是空的——留在这里是因为这个工程当时确实有这些东西，而且它们的处理方式有参考价值。

按处理方式分三类。**判断标准：会不会在运行时崩。** 会崩的改，不崩的登记。

### 已处理（2026-12-02 / 12-03）

| 项 | 处理 |
|---|---|
| `WidgetProgressBar2.ts`（22 行） | 已删除。实测零引用：代码里没有 import，Prefab 里也没有任何引用 |
| `@property` 类型/命名 8 处 | 已改为组件类型，Prefab 同步（见第四节） |
| `WidgetWaiting.imgLoading` 未绑定 | 已补。代码声明了但 Prefab 里没这个 key，导致 `startRotate()` 第一句就 `return`——**等待圈从来没转过**，属于静默失效 |
| `PanelStart` 字段名 `WidgetProgressBar` / `WidgetLoginBox` | 已改为 `progressBar` / `loginBox` |
| tween 不留引用（12-03） | `WidgetPopupScale`、`WidgetPopupScaleClose`、`WidgetHoverScale`、`PanelArena.btnRefresh` 全部改成 `_tween` 字段 + 重播前 `stop()` + `onDestroy` 里 `stop()`。原来连点会叠出多条 tween 抢同一个 `scale` / `eulerAngles` |
| `removeAllChildren`（12-03） | `PanelArena:77`、`PanelPracticeGame:103` 改 `destroyAllChildren`。原来节点被摘掉但没 `destroy`，组件 `onDestroy` 不触发，`Monitor` 的 hook 每刷新一次泄漏一次 |
| 裸字符串事件名（12-03） | `PanelArena` 的 `"onCreateRoom"` 移进 `defines.ts`，常量值保持原字符串不变 |

### 保留：预留接口，不要删

这些代码零引用，但**是有意留的**，以后可能启用。看到它们别当成死代码清理掉：

| 位置 | 行数 | 预留用途 |
|---|---|---|
| `core/timer/Task.ts` | 327 | 任务队列式计时，与 `Timer.ts` 是两套不同机制（相似度 46% 但用途不同） |
| `core/storage/StorageManager.ts` | 47 | 本地存储的手写实现，`Cache` 的替代方案 |
| `ProtocolHandler.request()` 回调版 | 28 | 回调式请求，与 `requestAsync` 并存 |
| `TableManager.getTable()` | 17 | 同步读表，与 `fetchTable` 并存 |
| `utils.mergedObj` / `randomNum` / `EventMethodsHost` | 约 40 | 通用工具，未接入 |

合计约 460 行，占全工程 8%。**代价要认**：新人和 AI 读工程时无法区分"预留"和"废弃"，容易照着旧写法写新代码。建议给这五处各加一行类注释（`// 预留：暂未启用，勿参照此写法新增`），成本几分钟，收益是以后不必每次重新查一遍。

### 登记：不影响运行，暂不动

| 问题 | 规模 | 为什么不动 |
|---|---|---|
| 异步缺 `isValid` 检查 | 15 个组件文件 | 只约束新增。一次性翻 15 个文件的异步链路，引入 bug 概率大于修掉的 |
| 空 `update()` | 24 处 | 纯噪声。改动那些文件时顺手删 |
| Tab 缩进 | `Heartbeat.ts`、`ResourceManager.ts`、`utils.ts` | 3 个文件，下次改动时顺手转空格 |
| `console` 与 `Logger` 混用 | `module` 下 6 处 | 两者都允许，不算问题；只在同一文件内保持统一 |
| `MapGenerator` 位置 | `core/common/MapGenerator.ts` | 已注册进 `Box` 当全局服务，移走要改 `GameInit` 和两处调用。新增算法别照抄这个位置 |

### 不打算做的

- **不引入 ESLint / Prettier**：单人开发，工具链收益抵不上维护成本，全量格式化还会让 `git blame` 失效
- **不补单元测试**：当前没有测试框架，也不打算建。质量兜底靠第十七节的自检命令
- **不做全量异步改造**：见上表


## 十九、常见错误

| 现象 | 原因 | 怎么防 |
|---|---|---|
| `create("PanelFoo")` 返回 `undefined`，无报错 | 名称前缀不对，`UIManager` 分发不到 | 前缀和类名一致 |
| 关掉界面后控制台报 `node is destroyed` | `await` 后没查 `isValid` | 每个 await 后都查 |
| 列表项显示错乱 | 异步回来时数据已过期 | 加载前后对比关键字段 |
| 界面打开很慢 | 循环里 `await` 串行加载 | `Promise.all` 并发 |
| 打开背包崩溃 | 配表 key 指向不存在的资源 | 跑资源自检 `check-assets.py` |
| 事件收不到 | `listen` 和 `cancel` 的 `once` 参数不一致 | 两处参数对齐 |
| 切场景后旧界面还在响应 | `onDestroy` 里漏了取消订阅 | 订阅时就想好在哪摘 |
| 改完数据界面不刷新 | 直接改了 `player.data` 的副本，或没走 Monitor | 改真数据 + 走 hook |
| 等待圈不转、某个元素不显示 | `@property` 字段在 Prefab 里没绑，槽是 null | 跑 `check-prefab-binding.py` |
| 改字段名后该处功能静默失效 | Prefab 里还是旧 key，读出来是 null | 改名必须同步改 Prefab |
| 缩放/位移动画越点越抖 | 上一次 tween 没停，两个 tween 同时改同一属性 | 存 `_tween`，重播前 `stop()` |
| 控制台刷 `target is destroyed` | 节点销毁了，tween 还在跑 | `onDestroy` 里 `stop()` |
| 重开界面后回调触发两次 | `removeAllChildren` 后旧组件的订阅没注销 | 用 `destroyAllChildren` |
| 计时器停不掉 / 停了还在跑 | `startTick` 和 `stopTick` 用了不同的名字 | 名字存常量字段，两处引用同一个 |
