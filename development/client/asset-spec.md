# 资源规范

> 适用范围：`assets/resources/` 下的所有图片、预制体、配置表。
> 目标：新增资源有据可依，改名知道会断什么。
> 本文是**规范**而非流程——不需要触发，随时查。

现状基于 2026-12-01 的 `assets/resources`：435 个文件，168 张图，24 个预制体，11 个图片模块目录。

## 一、目录结构

```
assets/resources/
├── images/          按玩法模块分，目录名 = <大写字母>-<模块名>
├── prefabs/         按玩法模块分，目录名 = <小写模块名>
├── scene/           场景
├── json/            资源映射表
└── tables/          配置表
```

**图片目录用 `A-arena` 形式，预制体目录用 `arena` 形式**。两者按同一套模块划分，但大小写不同——这是现状，新增时跟住，不要自创第三种写法。

图片模块目录名一律**大写字母开头**。当前 `p-practice` 目录是小写，但里面的文件是 `P-` 开头，属于历史遗留，新增不要模仿。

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

| 前缀 | 目录 | 文件数 |
|---|---|---|
| `A` | `A-arena` | 22 |
| `B` | `B-background` | 8 |
| `B` | `B-bag` | 18 |
| `C` | `C-common` | 28 |
| `F` | `F-font` | 2 |
| `G` | `G-grid` | 7 |
| `I` | `I-icon` | 2 |
| `L` | `L-lobby` | 17 |
| `P` | `p-practice` | 8 |
| `R` | `R-role` | 31 |
| `S` | `S-start` | 25 |

**已占用字母**：`A B C F G I L P R S`
**空闲字母**：`D E H J K M N O Q T U V W X Y Z`

新增模块**必须从空闲字母里取**，取完登记回这张表。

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

## 四、改名会断什么

这是最容易踩的地方，分两种情况：

### 静态引用——改名安全

预制体里直接拖上去的贴图，存的是 **uuid**，不是路径。在 Cocos 编辑器里改名，meta 的 uuid 不变，预制体引用自动跟上。

不需要改任何东西。

### 动态加载——改名必断

代码里通过 `json/resourcesMap.json` 按 key 取路径加载的，存的是**路径**。

```json
"B-bagBg": "images/B-background/B-bagBg"
```

改名或移目录，**必须同步改这张表的 value**，否则运行时才报错，而且报错信息只说找不到资源，不说哪条 map 错了。

**规则：动完文件，立刻改 map，再跑一次。** 不要留到"等会儿一起改"。

现状里已经有 2 条断的，是历史遗留：

```
B-backgroundImage-1 -> images/B-background/B-backgroundImage-1
C-ageLimit          -> images/C-common/C-ageLimit
```

这两个 key 指向的文件已不存在。不改不会立刻出事，但只要有人用到这两个 key，就是运行时崩溃。

## 五、格式与尺寸

- **只收 PNG**。当前 `B-glass.jpg` 是唯一例外，不要再增加。JPG 的块状压缩痕在 UI 平铺、半透明叠加时会很明显。
- **不强行对齐 2 的幂**。现在尺寸是 231×78、272×324 这类，符合 UI 实际需要，没必要凑成 256。
- **单边不超过 2048**。超过的降采样或分段。现有最大的是 `B-lobbyBg` 2180×613，已经超了，属于背景图，压测时注意内存。
- **同功能的图密度一致**。一个按钮 231×78，同类按钮不要出现 300×100，九宫格拉伸后视觉会不一致。

## 六、新增一张图的完整动作

1. 图片放进对应模块目录，起名 `<前缀>-<名称>.png`
2. 在 `json/resourcesMap.json` 加一行 `"<名称>": "images/<目录>/<名称>"`
3. 需要代码动态加载的才加 map；只在预制体里拖的，**不加**
4. 打开 Cocos 编辑器，确认 import 无报错
5. 跑一次检查（见下）

第 3 步容易搞反：map 加多了不会出错，但会让映射表膨胀，半年后没人敢删。**只给动态加载的加。**

## 七、自检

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

## 八、存量与新增分开处理

**新增从严，存量登记。** 上面列的历史问题不要求立刻整改，清单如下：

| 问题 | 涉及 | 数量 |
|---|---|---|
| `B` 前缀被两个目录共用 | `B-background` / `B-bag` | 26 个文件 |
| 目录名小写，文件前缀大写 | `p-practice` | 8 个文件 |
| 完全无前缀 | `add`(A-arena) / `iconAttack`(B-bag) / `iconDefend`(B-bag) | 3 个文件 |
| 前缀小写 | `c-search`(C-common) | 1 个文件 |
| 混入 JPG | `B-glass` | 1 个文件 |
| 映射表悬空 | `B-backgroundImage-1` / `C-ageLimit` | 2 条 |

理由：168 张图批量改名，收益是整齐，成本是每次改名都要同步 map 和重新 import，中途出错就是线上白屏。不划算。

真要清，单独排一次专项，按模块一批一批来，每批改完跑一次自检。**不要混在功能需求里顺手改。**

## 九、常见错误

| 现象 | 原因 | 怎么防 |
|---|---|---|
| 运行时找不到资源 | 改了文件名没改 map | 改完立刻改 map |
| 图糊了 | 导出尺寸小于实际显示尺寸 | 按设计稿 1:1 导出，不缩 |
| 按钮拉伸变形 | 九宫格边距没设 | 在 spriteFrame 上设 border |
| 打包后图丢失 | 文件放在 resources 外 | 只放 resources 下 |
| 内存飙高 | 一张图 2048 以上 | 超了降采样或分块 |
| 编辑器报 import 失败 | 文件名有空格或中文 | 全 ASCII，无空格 |
