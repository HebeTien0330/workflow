# 资源规范

> 适用范围：`assets/resources/` 下的所有图片、预制体、配置表。
> 目标：新增资源有据可依，改名知道会断什么。
> 本文是**规范**而非流程——不需要触发，随时查。

现状基于 2026-12-01 的 `assets/resources`：435 个文件，169 张图，24 个预制体，11 个图片模块目录，`resourcesMap.json` 160 条。

## 一、目录结构

```
assets/resources/
├── images/          按玩法模块分，目录名 = <大写字母>-<模块名>
├── prefabs/         按玩法模块分，目录名 = <小写模块名>
├── scene/           场景
├── json/            资源映射表
└── tables/          配置表
```

图片目录用 `A-arena` 形式，预制体目录用 `arena` 形式。两者按同一套模块划分，但大小写不同——这是现状，新增时跟住，不要自创第三种写法。

图片模块目录名一律**大写字母开头**。当前 `p-practice` 目录是小写，但里面的文件是 `P-` 开头，属于历史遗留，新增不要模仿。

### 目录边界就是将来的分包边界

后续要分包，`images/` 下每个模块目录将来大概率对应一个 bundle。这意味着：

- **不要建「临时」「杂项」「test」这类目录**。它们将来会变成一个谁也不敢删的包。
- 新增模块目录时想清楚它归哪个分包，想不清就先放进最接近的现有模块。
- 目录一旦被用作加载单元，再拆分就要改路径，而改路径会断 map。

## 二、图片命名

### 格式

```
<前缀>-<名称>[-<变体>].png
```

三段，全用连字符连接，全小写扩展名。

```
C-btnGreen.png              前缀 C + 名称 btnGreen
C-btnGreen-Press.png        加状态后缀
R-Architect-icon.png        加用途后缀
```

### 前缀

**前缀决定文件归哪个模块，必须与目录一一对应。**

| 前缀 | 目录 | 文件数 | 备注 |
|---|---|---|---|
| `A` | `A-arena` | 22 | |
| `B` | `B-background` | 8 | **待改 `D`** |
| `B` | `B-bag` | 18 | 保留 |
| `C` | `C-common` | 28 | |
| `F` | `F-font` | 2 | |
| `G` | `G-grid` | 7 | |
| `I` | `I-icon` | 2 | |
| `L` | `L-lobby` | 17 | |
| `P` | `p-practice` | 8 | 目录待改大写 |
| `R` | `R-role` | 31 | |
| `S` | `S-start` | 25 | |

**已占用字母**：`A B C D F G I L P R S`
**空闲字母**：`E H J K M N O Q T U V W X Y Z`

新增模块**必须从空闲字母里取**，取完登记回这张表。

### B 前缀的整改

`B` 被 `B-background` 和 `B-bag` 共用，是当前唯一的硬冲突。查 `B-bag` 时会同时带出背景图，分包和合图都没法按前缀分组。

**改 `B-background` → `D-background`，不改 `B-bag`**：

- 改动量小，8 个文件 vs 18 个
- 背景图天然独立，`D` 不与任何模块重叠
- 前缀唯一之后，合图和分包可以放心按前缀分组

执行步骤：

```bash
cd assets/resources/images

# 1. 文件和它的 meta 一起改名（meta 必须同名）
for f in B-background/B-*; do
  base=$(basename "$f")
  mv "$f" "B-background/D-${base#B-}"
done

# 2. 目录本身改名
mv B-background D-background

# 3. 改 json/resourcesMap.json 里 8 条 value
#    images/B-background/xxx -> images/D-background/xxx

# 4. 跑自检
```

**关键：meta 文件名跟着改，但 meta 内容一个字都不能动。** uuid 写在里面，改了预制体引用就全断。改名安全的前提正是 uuid 不变。

### 名称

**PascalCase**，从第二个词起首字母大写：

```
✅ btnGreen   centerBg   expBarBg   gradeBlue
❌ btn_green  btn-green  Btngreen   btn_green_big
```

控制在 2–4 段。超过 4 段说明这个元素该拆，或者该用预制体而不是单图。

### 状态与变体后缀

状态用**语义词**，不用数字：

| 后缀 | 含义 |
|---|---|
| 无 | 默认态 |
| `-Press` | 按下 |
| `-Focus` | 选中/焦点 |
| `-Gray` | 置灰不可用 |
| `-Hover` | 悬停 |

```
✅ S-btnLogin.png  S-btnLoginPress.png  S-btnLoginGray.png
❌ C-btnGreen-2.png
```

**数字只允许表示「并列序列」，不允许表示「另一个版本」**：

```
✅ A-mode1.png / A-mode2.png        两种模式，地位平等
✅ L-expLine1.png / L-expLine2.png  两条装饰线
❌ C-btnGreen-2.png                 第二个绿色按钮——叫什么？
```

判断方法：数字换成字母后语义是否还成立。`mode1` 换成 `modeA` 成立，说明是序列；`btnGreen-2` 换成 `btnGreen-B` 说不通，说明是模糊变体，应该给它一个真名。

## 三、预制体命名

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

这套命名项目里已经执行得很好，保持即可。

## 四、哪些资源要进 map

`json/resourcesMap.json` 是**动态加载**的路径表，不是资源清单。判断标准只有一条：**代码会不会按名字找它**。

| 用法 | 进 map |
|---|---|
| 预制体里直接拖上去的贴图 | 不进 |
| 代码 `loadRes` 按 key 取的图 | 进 |
| 代码按名字拼后缀切换的状态图 | **进** |
| 只在场景里摆一次的装饰图 | 不进 |

现状：169 张图里 135 张在 map，26 张仅被预制体静态引用（正确），8 张两边都没查到引用。

那 8 张需要人工确认，不能默认废弃：

```
C-clock  C-timeLine  C-timeLineBg  F-OrangeNumber
S-ageLimit  S-btnGuestPress  S-btnLoginGray  S-btnLoginPress
```

其中 `S-btnLoginPress` / `S-btnLoginGray` 是典型的状态图，`F-OrangeNumber` 是位图字体贴图——它们通常是代码按名字拼接加载，或者由 `.fnt` 间接引用，所以静态扫描不到。

**如果确认是代码拼路径加载的，就补进 map。** 否则它们既不在 map 也不在预制体里，等于「代码靠字符串猜路径」，改名时没有任何东西提醒你。

## 五、改名会断什么

分三种情况，风险从低到高：

### 静态引用——改名安全

预制体里直接拖上去的贴图，存的是 **uuid**。在 Cocos 编辑器里改名，meta 的 uuid 不变，引用自动跟上。

手工改也行，前提是 `.png` 和 `.png.meta` 一起重命名，meta 内容不动。

### 走 map 的动态加载——改名必断

```json
"B-bagBg": "images/B-background/B-bagBg"
```

存的是**路径**。改名或移目录必须同步改 map 的 value，否则运行时才报错，而且报错只说找不到资源，不说哪条 map 错了。

**规则：动完文件，立刻改 map，再跑一次。** 不要留到「等会儿一起改」。

### 代码里拼路径——改名最危险

```js
loadRes(`images/S-start/${name}Press`)
```

这种写法不经过 map，静态扫描也查不到。改名前必须全局搜字符串，否则线上白屏都找不到原因。

**新增代码不要用这种写法**，一律走 map。存量代码遇到时，顺手记一笔。

### 现存 2 条悬空

```
B-backgroundImage-1 -> images/B-background/B-backgroundImage-1
C-ageLimit          -> images/C-common/C-ageLimit
```

指向的文件已不存在。不改不会立刻出事，但只要有人用到这两个 key 就是运行时崩溃。建议随 `B-background` 整改一起清掉。

## 六、格式、尺寸与适配

### 格式

**只收 PNG**。当前 `B-glass.jpg` 是唯一例外，不要再增加。JPG 的块状压缩痕在 UI 平铺、半透明叠加时很明显。

### 适配方式：等比缩放

项目按 1344×750 设计，一套图等比缩放适配所有屏幕。这对资源有硬性要求：

- **全屏背景必须出血**。宽度要比设计稿宽，否则宽屏两侧露出黑边。现有 `B-lobbyBg` 2180×613 就是出血处理的思路，是对的。
- **需要拉伸的元素做九宫格**。按钮、面板底板、分割线，不改九宫格边距就会在缩放后变形。
- **不要做像素精确对齐的装饰**。等比缩放下 1px 的描边会变成 1.3px 或 0.8px，追求像素对齐必然失效。
- **文字用位图字体或引擎文本**，不要把整段文字烤进图里，缩放后会糊。

### 尺寸

- **不强行对齐 2 的幂**。231×78、272×324 这类符合 UI 实际需要，没必要凑成 256。
- **单边不超过 2048**。超过要降采样或分段，这是移动端纹理的常见上限。
- **同功能密度一致**。一个按钮 231×78，同类按钮不要出现 300×100。

## 七、合图与分包

两个都还没做，但决定了目录和前缀的写法，所以先约定好。

### 合图

计划按模块合图。为了将来能顺利合，现在要保证：

- 同一模块的图放在同一个目录，**不要跨目录引用**
- 前缀与目录严格一一对应（见 B 前缀整改）
- 状态图放在一起并保持后缀一致，合图后靠区域划分，命名乱就很难定位

合图后 map 的 value 会从 `images/xxx` 变成图集内的区域名，**那时 map 会全量重写一次**。所以现在不必为了将来合图去改 map 结构，只要保证文件名可预测。

### 分包

计划后续分包。分包之后：

- 每个模块目录 = 一个 bundle = 一个加载单元
- 跨 bundle 引用会拖慢首次加载，尽量让资源引用留在同一模块内
- 公共资源（`C-common`）会变成几乎所有包都依赖的包，要控制它的大小

## 八、新增一张图的完整动作

1. 图片放进对应模块目录，起名 `<前缀>-<名称>.png`
2. 判断是否走动态加载（见第四节）
3. 走动态加载的，在 `json/resourcesMap.json` 加一行 `"<名称>": "images/<目录>/<名称>"`
4. 打开 Cocos 编辑器，确认 import 无报错
5. 跑自检

第 2–3 步容易搞反：map 加多了不会出错，但会让映射表膨胀，半年后没人敢删；加少了则改名时没人提醒。**按「代码会不会按名字找它」来判断，不要按「重不重要」判断。**

## 九、自检

```bash
cd assets/resources

# 无前缀文件
find images -name '*.png' | xargs -n1 basename | grep -v -- '-'

# 非 png 图片
find images \( -name '*.jpg' -o -name '*.jpeg' \)

# 前缀与目录不符
for d in images/*/; do
  p=$(basename "$d" | cut -c1)
  ls "$d"*.png 2>/dev/null | xargs -n1 basename | grep -v "^$p-" && echo "  ↑ 在 $d"
done

# 映射表悬空条目
python3 -c "
import json,os
d=json.load(open('json/resourcesMap.json'))
for k,v in d.items():
    if not any(os.path.exists(v+e) for e in ('.png','.jpg','.prefab','.scene','.json')):
        print(f'  {k} -> {v}')"
```

四条都无输出，说明合规。

**谁跑**：程序员（包括让 AI 改资源的场景）在提交前跑；美术交付的图由接收方跑一次再入库。规范靠自觉守不住，尤其是多人协作和 AI 代改的情况下——AI 不会主动知道你有一份规范，除非它被写进流程或索引。

## 十、存量问题与整改

| 问题 | 涉及 | 数量 | 处理 |
|---|---|---|---|
| `B` 前缀被两个目录共用 | `B-background` / `B-bag` | 26 | 改 `B-background` → `D-background` |
| 目录名小写，文件前缀大写 | `p-practice` | 8 | 目录改 `P-practice` |
| 完全无前缀 | `add`(A-arena) / `iconAttack` / `iconDefend`(B-bag) | 3 | 补前缀 |
| 前缀小写 | `c-search`(C-common) | 1 | 改 `C-search` |
| 混入 JPG | `B-glass` | 1 | 转 PNG |
| 映射表悬空 | `B-backgroundImage-1` / `C-ageLimit` | 2 | 删掉或补文件 |
| 引用情况不明 | 见第四节 8 张 | 8 | 人工确认后补 map 或删除 |

**原则：新增从严，存量分批。** 排一次专项，按模块一批一批改，每批改完跑自检。**不要混在功能需求里顺手改**——中途出错就是线上白屏，而且很难归因。

优先级：`B` 前缀冲突 > 悬空 map > 无前缀/小写前缀 > JPG > 目录大小写。

## 十一、常见错误

| 现象 | 原因 | 怎么防 |
|---|---|---|
| 运行时找不到资源 | 改了文件名没改 map | 改完立刻改 map |
| 改了名预制体全丢图 | 只改 png 没改 meta，或改了 meta 内容 | png 和 meta 同名改，内容不动 |
| 图糊了 | 导出尺寸小于实际显示尺寸 | 按设计稿 1:1 导出，不缩 |
| 按钮拉伸变形 | 九宫格边距没设 | 在 spriteFrame 上设 border |
| 宽屏两侧黑边 | 背景图没做出血 | 宽度超过设计稿基准 |
| 打包后图丢失 | 文件放在 resources 外 | 只放 resources 下 |
| 内存飙高 | 一张图超过 2048 | 降采样或分块 |
| 编辑器报 import 失败 | 文件名有空格或中文 | 全 ASCII，无空格 |
