# 客户端代码规范

> 适用范围：`assets/script/` 下的所有 TypeScript。
> 定位：**规范**，不是教程。系统怎么用看 `client/README.md`，这里只讲「代码怎么写」。
> 数据基线：2026-12-01 实测，55 个 `.ts`、5546 行、31 个组件类。

这份规范不是通用最佳实践，每一条要么来自工程现状的统计，要么来自一个已经存在的坑。凡是与现状冲突的地方，都注明了现状数据和整改建议——不要求立刻改，但新增代码不许再犯。

## 一、与 README 的分工

| 文档 | 回答什么 |
|---|---|
| `client/README.md` | Box 有哪些服务、`requestAsync` 怎么调、加界面做几步 |
| 本文 | 类怎么命名、异步怎么收尾、日志怎么打、什么不该写 |

两者有一条冲突时，以**代码的实际行为**为准，然后回来改文档。文档写错比没写更糟，因为它会被照着执行。

## 二、分层与归属

```
assets/script/
├── core/       基础设施：网络、UI、事件、定时器、资源、配表、日志
├── module/     业务界面：每个 Panel/Widget 一个组件
├── config/     运行时配置（只有一个 config.ts）
└── @type/      类型补丁（Component 事件方法）
```

**判断一段代码放 `core` 还是 `module`**：它认不认识具体的玩法名词。

- 出现 `Bag`、`Room`、`Practice` 这类业务词汇 → `module`
- 只处理通用机制（连接、缓存、加载、计时） → `core`
- `core` 里**不许 import `module` 的东西**。现有做法是注入：`GameInit` 把等待圈、断线界面传给网络层，网络层只认接口。这条别打破，破了之后 core 就没法单独复用。

**新增全局服务必须三步**：写类 → 在 `GameInit.init()` 里 `Box.add` → 业务侧 `Box.get`。

```ts
// GameInit.init() 中的既有写法，跟住这个形式
if (!Box.get(MyService)) {
    Box.add(new MyService());
}
```

顺序有讲究：`ResourceManager` 要在任何界面加载前、`ProtocolHandler.connect()` 要在 UI 注入后。加新服务时想清楚它依赖谁，插在对应位置，不要一律加在末尾。

## 三、命名

### 文件与类同名

31 个组件类，30 个与文件名完全一致，唯一例外是 `core/timer/Task.ts` 里写的 `@ccclass('task')`。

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
✅ private _startEvtId: number = 0;
❌ private WidgetProgressBar: WidgetProgressBar;   // PanelStart 现有写法，字段名不该大写
❌ private lbEnergy2: Label;
```

- 字段与方法一律 `camelCase`
- 布尔用 `is` / `has` 开头：`isDragging`、`watching`
- 私有字段的 `_` 前缀：core 层常用（11 处），module 层多数不用（201 处 vs 24 处）。**新建文件跟 module 主流，不加下划线**；改动已有文件时跟住文件内的写法，别一半一半
- `@property` 字段名要能读出用途：`lbItemName`、`btnReturn`、`tabRole`，不要 `label1`、`node2`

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

**不要留空的 `update()` 和空的 `start()`。** 现在 module 下 24 个空 `update()`、9 个空 `start()`，都是模板生成的噪声，删除即可——Cocos 不需要占位方法，留着只会让人以为里面有逻辑。

**`start` 里不要做重活。** `start` 是同步返回的，`async start` 只是吞掉了 Promise，界面会先显示再填数据。要显示加载态就显式 `createPanel` 前挂等待圈，别指望 `await` 能挡住渲染。

### `@property` 声明

```ts
✅ @property(Label)  private lbTitle: Label;
✅ @property(WidgetGamePos) private gamePos1: WidgetGamePos;
❌ @property(Node)   private lbTitle: Node;   // 然后每处都 getComponent(Label)
```

现状是 `@property(Node)` 71 处、具体组件类型 40 处，`module` 下 `getComponent()` 被调用 45 次。

**新代码按实际类型声明。** 声明 `Node` 再每次 `getComponent`，等于把类型检查推到了运行时，而且 `getComponent` 不是零成本。若确实要用节点本身（改 active、加子节点），再声明 `Node`——**一个字段只声明一次，不要既声明 Node 又反复 getComponent 取同一个组件**。

`PanelBag` 里 `this.detailColor.getComponent(Sprite)`、`this.detailImage.getComponent(Sprite)` 这类写法，一个字段配一个组件引用缓存在 `onLoad` 里更合适。

### 字段初始化

```ts
✅ private items: Item[] = [];
✅ private tween: Tween<Node> | null = null;
✅ @property(Label) private lbTitle: Label;      // @property 不写初始值
```

`@property` 字段不赋初值（编辑器会填），普通字段必须初始化或声明为可选——`strictNullChecks` 是关的，不初始化就是 `undefined`，读的时候不会报错，用到才炸。

## 五、异步规范

这一节是当前最大的问题区：`module` 下 37 个 `async` 方法，只有 `WidgetPlayerInfo`、`WidgetBagItem` 两个组件做了组件有效性检查。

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
this.avatar.getComponent(Sprite).spriteFrame = spriteFrame;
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

**规则：业务代码只用 `Logger`，`console` 只允许出现在 `Logger` 内部实现里。**

```ts
✅ Logger.logfile(LOG.ERROR, `create room failed: ${response.code}`);
✅ Logger.logfile(LOG.INFO, `Player login: ${this.data.account}`);
❌ console.log("onNotifyRoomInfo", notify);
```

理由是 `Logger` 带时间戳、等级过滤和远端上报的接口（`sendToRemoteLogServer` 目前是 TODO，但接上就不用再改调用点），`console` 上线后要把整个工程搜一遍。

等级怎么选：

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
| 缩进 | 4 空格 | 51 个文件纯空格，2 个纯 Tab（`Heartbeat.ts`、`ResourceManager.ts`），1 个混合（`utils.ts`） |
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

工程目前没有 ESLint / Prettier 配置，`.vscode` 里只有调试配置。想上格式工具是好事，但建议先跑一次全量格式化再开启，否则每次提交都混着格式变更。

## 十一、注释

- **解释为什么，不解释是什么。** `// 等待当前输入事件循环完成后再切换场景，避免 camera 失效导致 engine 抛错`（`PanelStart` 里这句就是好注释）比 `// 加载场景` 有用得多
- 有副作用、有顺序要求、有历史包袱的地方必须写
- `TODO` 要带上下文：`// TODO(名字): 切到远端日志后删除` ，不要只写 `// TODO`
- 用中文。现有代码里中文注释和中文日志是主流，保持一致
- 过期注释比没有注释更糟——改了逻辑顺手删掉旧注释

## 十二、禁止事项

| 禁止 | 原因 |
|---|---|
| 手改 `assets/pb/*` | 协议生成物，下次生成会被覆盖 |
| 手改 `assets/resources/tables/*.json` | 导表产出，应改 Excel |
| 在 `core` 里 import `module` | 破坏分层，core 不再可复用 |
| 用具体 Prefab 脚本做网络层回调 | 用 `registerWaitingUI` / `registerNetworkErrorUI` 注入 |
| `resources.load("images/xxx")` 写死路径 | 走 `ResourceManager` + key |
| 在 `start` 里 `new` 全局服务 | 走 `Box.add` |
| 空的 `update()` / `start()` | 噪声，让人误以为有逻辑 |
| `console.log` 当业务日志 | 上线要全工程搜，用 `Logger` |

## 十三、新增一个界面的动作清单

1. Prefab 命名 `PanelFoo` / `WidgetFoo`，放 `assets/resources/prefabs/<模块>/`
2. 脚本同名放 `assets/script/module/<模块>/Foo.ts`，`@ccclass('PanelFoo')`
3. 按第四节模板写，`@property` 用具体组件类型
4. 跑 `python tools/genImagePathMap.py` 生成映射
5. `Box.get(UIManager).createPanel('PanelFoo')` 或 `createWidget('WidgetFoo', parent)`
6. 需要数据：`fetchTable` + `isValid` 检查；需要刷新：`addHook` + `onDestroy` 摘掉
7. 自查：无空 `update`、无 `console`、`onDestroy` 里把订阅都注销了

## 十四、自检

工程没有 lint，靠人肉守不住。下面四条可以直接跑，**新提交的代码应该零命中**：

```bash
cd assets/script

# 1. 空 update（当前 24 处，都是模板噪声）
grep -rn -A2 "update(deltaTime: number)" --include=*.ts module/ | grep -c "^\S*-\s*}$"

# 2. module 下的 console（当前 6 处）
grep -rn "console\.\(log\|error\|warn\)" --include=*.ts module/ | wc -l

# 3. 有异步但没有 isValid 检查的组件（当前 15 个文件）
for f in $(grep -rl "async " --include=*.ts module/); do
  echo "$(grep -c 'async ' $f) $(grep -c 'isValid' $f) $f"
done | awk '$1>0 && $2==0 {print "  缺 isValid 检查:", $3}'

# 4. 裸字符串事件名（当前 1 处）
grep -rn "onEvent(\"" --include=*.ts module/ | wc -l
```

跑完对着看：

- 第 3 条会列出**所有有异步但没做有效性检查的组件**，这是当前最该补的一类，也是唯一一类会真的在运行时崩的
- 第 2 条当前 6 处：`PanelStart` 3、`NetworkUI` 2、`PanelRoom` 1。新增请保持 0
- 第 1 条是纯噪声，不影响运行，但会让人以为 `update` 里有逻辑
- 第 4 条剩下的是 `PanelArena` 里的 `onEvent("onCreateRoom", {})`

## 十五、存量问题

不改不影响运行，但它们会持续误导后来人：

| 问题 | 位置 | 规模 | 建议 |
|---|---|---|---|
| 完全未被引用的死代码 | `core/timer/Task.ts` | 327 行 | 删除。与 `Timer.ts` 46% 相似，是旧实现，从未注册进 Box |
| 同上 | `core/storage/StorageManager.ts` | 47 行 | 删除，或注册进 Box 后启用（`Cache` 的手写版） |
| 同上 | `ProtocolHandler.request()` 回调版 | 28 行 | 删除，全工程 0 调用，统一用 `requestAsync` |
| 同上 | `TableManager.getTable()` | 17 行 | 删除，统一用 `fetchTable` |
| 同上 | `utils.mergedObj`、`utils.randomNum`、`EventMethodsHost` | — | 删除 |
| 同上 | `WidgetProgressBar2.ts` | 22 行 | 确认 Prefab 是否还挂着，没有就删 |
| 异步无有效性检查 | 见自检第 3 条 | 37 个 async 方法中多数 | 改动到时顺手补 |
| 空生命周期方法 | 24 个 `update`、9 个 `start` | — | 删除 |
| `console` 当日志 | `ProtocolHandler` 26 处 | — | 改 `Logger` |
| Tab 缩进 | `Heartbeat.ts`、`ResourceManager.ts`、`utils.ts` | 3 个文件 | 下次改动时顺手转空格 |

死代码合计约 400 行，占全工程 7%。**建议单独提一版清理，不要混在功能需求里**——万一某个死代码其实被 Prefab 引用（`WidgetProgressBar2` 就可能），混着改很难归因。

## 十六、常见错误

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
