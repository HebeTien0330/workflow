# 基线 · {{项目名}}

> 采集日期：{{YYYY-MM-DD}}　采集方式：{{跑脚本 / 人工核对}}
> 这份文件只放**事实**。规则在 `development/client/*.md`，两者不混写。

## 一、工程身份

| 项 | 值 | 从哪看 |
|---|---|---|
| 引擎 | Cocos Creator {{x.y.z}} | `package.json` → `creator.version` |
| 类型 | {{2D UI / 2D 横版 / 3D}} | — |
| 设计分辨率 | {{宽}} × {{高}} | `settings/v2/packages/project.json` → `general.designResolution` |
| 适配方式 | {{等比缩放 / fit width / fit height}} | 场景 `Canvas` 节点 |
| 工程根 | `{{路径}}` | `baseline/local.json` |
| 脚本语言 | {{TypeScript}} | — |

## 二、目录约定

```
assets/
├── script/
│   ├── {{基础设施目录}}/      {{放什么}}
│   └── {{业务目录}}/          {{放什么}}
└── resources/
    ├── prefabs/{{子目录}}/
    ├── images/{{前缀目录}}/
    ├── json/                 {{映射表}}
    ├── tables/               {{配置表}}
    └── scene/                {{场景}}
```

## 三、三条核心机制

规则不是凭空定的，都是从下面三条链推出来的。新项目先读自己的代码确认这三条，再定规则。

### 3.1 资源加载

```
{{配置字段 / 代码调用}} → {{加载入口}} → {{映射表查路径}} → {{失败时行为：throw / 返回 null / 空图}}
```

关键点：{{失败是否静默}}。这决定了「改名会不会断图」「漏登记能不能发现」。

### 3.2 界面创建

```
{{创建入口}}(name) → {{前缀分派规则}} → instantiate → addChild → active=true
```

关键点：{{创建入口有没有设置位置 / 尺寸 / 缩放}}。没有的话，几何只能在 Prefab 里定死。

### 3.3 依赖获取

```
{{服务容器}}.get({{XxxManager}}) → {{单例 / 每次新建}}
```

## 四、命名约定

| 对象 | 规则 | 例子 |
|---|---|---|
| 场景文件 | {{}} | {{}} |
| 预制体 | {{}} | {{}} |
| 图片 | {{}} | {{}} |
| 类 / 文件 | {{}} | {{}} |
| 节点 | {{}} | {{}} |

## 五、实测规模

| 项 | 数量 | 命令 |
|---|---|---|
| 脚本文件 | {{}} | `find assets/script -name "*.ts" \| wc -l` |
| 脚本行数 | {{}} | `find assets/script -name "*.ts" \| xargs cat \| wc -l` |
| 组件类 | {{}} | `grep -rl "@ccclass" assets/script \| wc -l` |
| `@property` 声明 | {{}} | `grep -rc "@property" assets/script \| ...` |
| 预制体 | {{}} | `find assets/resources/prefabs -name "*.prefab" \| wc -l` |
| 预制体节点 | {{}} | {{脚本输出}} |
| 图片 | {{}} | `find assets/resources/images -name "*.png" \| wc -l` |
| 映射表条目 | {{}} | {{}} |

## 六、存量问题索引

不在这里复述，只指位置。每一项都要写清「已修 / 待修 / 不打算修」。

| 类别 | 位置 | 数量 |
|---|---|---|
| 代码 | `development/client/code-spec.md` 第十五节 | {{}} |
| 资源 | `development/client/asset-spec.md` 第十三节 | {{}} |
| 预制体 | `development/client/prefab-spec.md` 第十六节 | {{}} |

## 七、采集命令

```bash
# 全部自检（需先配好 baseline/local.json）
python3 scripts/check-assets.py
python3 scripts/check-prefab.py
python3 scripts/check-prefab-binding.py

# 索引自身的一致性
python3 scripts/check-index.py
```
