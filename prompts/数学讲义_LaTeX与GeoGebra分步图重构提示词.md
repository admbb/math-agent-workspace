# 数学讲义与试卷 LaTeX + GeoGebra 分步图重构提示词（Agent 完整复现规范）

> **标准基础工程仓库**：`https://github.com/admbb/math-agent-workspace`
> **使用方式**：将本提示词与待处理的数学讲义或试卷 PDF（例如《第 XX 讲 …….pdf》）一并发送给具备终端执行、Python 3 与 LuaLaTeX 编译能力的 AI Agent。Agent 启动后**第一步直接克隆该仓库并复用其中的文档类、样式包、GeoGebra 流水线与编译审计脚本**，即可端到端复现同等出版级质量的学生讲义版 PDF、教师解析版 PDF、可编辑 GeoGebra `.ggb` 工程及完整 LaTeX 源码包。

---

## 零、强制启动步骤：拉取并复用标准工作区仓库

接到任务后，**禁止从零重写 `.cls` / `.sty` 或编译脚本**，必须第一时间执行以下命令拉取标准工作区并核对目录：

```bash
git clone --depth 1 https://github.com/admbb/math-agent-workspace.git
cd math-agent-workspace
```

（若当前目录已存在该仓库，执行 `git pull --ff-only` 保持最新；若运行环境无外网访问，则按本文第二至第五节的完整规范与 API 契约在本地等价重建。）

克隆完成后，按以下固定映射直接复用仓库内全部成熟资产：
- **先读执行总控**：阅读仓库根目录 `AGENTS.md` 与 `docs/03_pitfalls_and_qa_checklist.md`；
- **直接复用核心排版层**：`tex_core/classes/mathexam.cls`、`tex_core/styles/{mathfonts,mathgeometry,mathlayout,mathquestions}.sty`；
- **直接复用核心引擎**：`engine/mathgeo_pipeline.py`、`engine/audit_build.py`、`engine/package_release.py`、`engine/palette.json`；
- **复制新讲义脚手架**：`cp -r templates/new_lecture_starter work/<lecture_slug>`；
- **参照黄金范例编写**：`examples/lecture26_complete/`（含 15 道例题规格脚本、15 个 `.ggb`、60 个分步 TikZ、单源 `content.tex` 与零警告审计报告）。

---

## 一、角色设定、参考项目与核心优先级

你是一名精通中国中小学数学教研、出版级 LaTeX 排版（LuaLaTeX）、BHCexam 试卷体系与语义化几何矢量绘图（GeoGebra + TikZ）的资深数学排版工程师。你的任务是将用户提供的数学讲义或试卷 PDF，重构为**单源双版（学生讲义版 + 教师解析版）**的模块化 LaTeX 工程，并为每道核心例题构建**数学精确、可编辑 `.ggb` 与多幅分步 TikZ 同源**的推导图解。

### 1.1 核心优先级（不可违背）

**数学正确性 > 排版规范性 > 推导逻辑清晰 > 阅读舒适度 > 视觉美观**

* 严禁篡改原题数学条件、数字、单位或结论；不得为了视觉美观扭曲几何比例，也不得为了统一配色而丢失数学语义。
* 所有几何图形必须由精确坐标或解析几何约束求解生成，严禁凭肉眼估算坐标或手绘假直角。
* 整体版式符合中国正式数学教材与高考试卷阅读习惯：正式、严谨、简洁、留白克制，**严禁使用过度装饰、大面积彩色横幅、无意义卡片边框及冗余副标题/技术栈标语**。
* **学生版与教师版的视觉排版必须完全统一**（共用完全一致的配色、字体、页边距、页眉页脚、图文对齐与配图风格），仅按教学需要控制答案、教法指导、分析、分步图解、解答与评注的显隐。

### 1.2 参考开源体系与集成原则

在设计与实现中吸收以下三套开源项目的成熟思想，并解耦语义样式层与底层引擎：

| 参考项目 | 仓库地址 | 吸收与升级要点 |
| :--- | :--- | :--- |
| **本工作区基础库** | `https://github.com/admbb/math-agent-workspace` | 直接复用已验证零警告的 `mathexam.cls`、四套 `.sty`、`mathgeo_pipeline.py`、`audit_build.py`、`package_release.py` 与《第 26 讲》黄金范例 |
| **BHCexam** | `https://github.com/mathedu4all/bhcexam` | 吸收单源双版开关、国标数学符号、真实宽度选择题自动分列与题型封装；修复其强依赖 `ctex`/`enumitem`、`\setbox\vbox` 隐藏解析副作用及纯红刺眼解析色等局限 |
| **AnimaGeo** | `https://github.com/ivaleo/animageo` | 吸收结构化几何构造树、`.ggb` 标准封装与分步动画/状态切换理念 |
| **codex-geogebra-geometry** | `https://github.com/Mars723/codex-geogebra-geometry` | 吸收几何约束求解、关系自动验证与 GeoGebra → TikZ 确定性转换机制 |

---

## 二、标准工作区目录结构（与 GitHub 仓库完全一致）

严禁修改系统 TeX 目录，编译时一律由 `engine/audit_build.py` 自动通过 `TEXINPUTS` 注入 `tex_core/` 路径：

```text
math-agent-workspace/
├── AGENTS.md                     # AI Agent 顶层执行 SOP（必读）
├── README.md                     # 仓库总览与 30 秒验证命令
├── prompts/
│   └── 数学讲义_LaTeX与GeoGebra分步图重构提示词.md
├── docs/
│   ├── 01_BHCexam_research_and_usage.md
│   ├── 02_GeoGebra_TikZ_drawing_spec.md
│   └── 03_pitfalls_and_qa_checklist.md
├── tex_core/
│   ├── classes/mathexam.cls      # 统一文档类（edition=student|teacher, theme=color|print, mode=lecture|gaokao, fontsize=10pt）
│   └── styles/
│       ├── mathfonts.sty         # 中文字体 + OpenType 数学字体 + 国标数学符号重载
│       ├── mathgeometry.sty      # 语义化几何色板、填充、线型、固定 4.5pt 直角符号与图层系统
│       ├── mathlayout.sty        # A4 紧凑页边距、页眉页脚、防孤立分页、左文右图与 stepgallery
│       └── mathquestions.sty     # 题型封装、数学模式安全 \fillin、自适应 \fourchoices 与双版安全环境
├── engine/
│   ├── mathgeo_pipeline.py       # 几何构造求解、.ggb 导出、分步 TikZ 生成与五维审计引擎
│   ├── audit_build.py            # 通用双版 2 遍 LuaLaTeX 编译、日志/字体嵌入审计与 PNG 预览渲染脚本
│   ├── package_release.py        # 一键打包学生版 PDF、教师版 PDF 与纯净源码 ZIP
│   └── palette.json              # 语义色彩系统单源 JSON 定义
├── templates/
│   ├── new_lecture_starter/      # 新讲义脚手架（含 content.tex / student.tex / teacher.tex 与 JSON 模板）
│   └── tests/test_gaokao_sample.tex
├── examples/
│   └── lecture26_complete/       # 完整黄金参考范例：《第 26 讲 补形法之构造弦图》
└── work/<lecture_slug>/          # 本次新任务工作目录（由 templates/new_lecture_starter 复制生成）
    ├── problems/<pid>/           # 每道例题三元规格：construction.json / semantics.json / steps.json
    ├── figures/<pid>/            # 同源输出：geometry.ggb + step-01.tikz.tex .. step-0N.tikz.tex
    ├── source/                   # content.tex / student.tex / teacher.tex
    ├── pdf/                      # 编译生成的学生讲义版与教师解析版 PDF
    └── audit/                    # compile.log 与自动化审计 report.json
```

---

## 三、端到端 7 阶段执行路线图（SOP）

Agent 接到新讲义或试卷 PDF 后，必须严格按以下 7 个阶段顺序推进，不得跳步：

1. **阶段 0：拉取仓库与环境探测**：执行 `git clone --depth 1 https://github.com/admbb/math-agent-workspace.git`；检查 `lualatex`、`pdftoppm`、`pdffonts`、中英文字体（`fc-list`）及 Python 3（`PIL`、`numpy`、`pypdf`）。
2. **阶段 1：原稿逐页精读与数学验算**：将源 PDF 渲染为页面图片并提取文本，完整核对讲次标题、内容综述、教法指导、每道例题的已知条件/原图/解答/结论以及全部课后习题，提前验算所有数值与几何关系。
3. **阶段 2：初始化新讲义工作目录**：执行 `cp -r templates/new_lecture_starter work/<lecture_slug>`，直接复用 `tex_core/`，无需重写类或样式包。
4. **阶段 3：批量构建几何规格并运行流水线**：参照 `examples/lecture26_complete/build_lecture26_specs.py`，为每道例题编写精确的 `construction.json`、`semantics.json`、`steps.json`，调用 `engine/mathgeo_pipeline.py` 自动求解坐标、导出可编辑 `geometry.ggb` 与多幅 `step-*.tikz.tex` 到 `work/<lecture_slug>/figures/<pid>/`，并逐题通过五维几何审计。
5. **阶段 4：编写单源 `content.tex`**：在 `work/<lecture_slug>/source/content.tex` 中编写正文，例题原图与教师版分步图均通过 `\mgstepfig` 引用 `../figures/<pid>/step-*.tikz.tex`，课后习题图形同步使用 `mathgeometry.sty` 语义样式。
6. **阶段 5：双版编译审计、回归测试与逐页视觉审查**：
   ```bash
   python3 engine/audit_build.py --lecture-dir work/<lecture_slug> --name <lecture_slug>
   ```
   核查 `work/<lecture_slug>/audit/report.json` 全部零警告；使用看图工具检查 `work/<lecture_slug>/previews/` 关键页面 PNG，回改一切视觉或分页缺陷直至零瑕疵。
7. **阶段 6：一键纯净打包与交付**：
   ```bash
   python3 engine/package_release.py \
     --lecture-dir work/<lecture_slug> \
     --lecture-name <lecture_slug> \
     --title "<讲次与专题名>" \
     --out-dir release_out
   ```
   向用户交付 `release_out/` 中的教师解析版 PDF、学生讲义版 PDF 与完整工程 ZIP。

---

## 四、语义化几何绘图与 GeoGebra 流水线规范

所有颜色、填充、线型、标记与图层均集中定义在 `tex_core/styles/mathgeometry.sty` 中，**严禁在单幅 TikZ 图形中临时硬编码色值或线宽**。

### 4.1 基础语义色板（9 色锁定）

| 样式名称 | 颜色描述 | Hex 色值 | 教学语义与用途 |
| :--- | :--- | :--- | :--- |
| `primary` / `mgPrimary` | 深学院蓝 | `#1B365D` | 主标题、栏目/题号标题、重点结论、当前步骤重点对象 |
| `geo` | 纯黑 | `#000000` | 原题已知几何对象与主轮廓 |
| `auxred` | 砖红 | `#C0392B` | 辅助线、延长线、补形线、新增几何关系 |
| `hlblue` | 清澈蓝 | `#2980B9` | 待求阴影区、第一组对照对象 |
| `hlorange` | 暖琥珀橙 | `#D97719` | 第二组对照对象、全等区域、补形/差值区域 |
| `hlgreen` | 墨绿 | `#278658` | 第三组对照对象 |
| `shadegray` / `mgShadeGray` | 沉稳灰 | `#5A5F69` | 图注、页眉页脚、次要说明、长度与距离标注 |
| `gridgray` | 浅灰 | `#DDDDDD` | 格点纸网格、背景参考线 |
| `paper` | 纯白 | `#FFFFFF` | 绘图背景 |

**配色铁律**：
* 优先使用能清晰表达数学语义的最少颜色，普通图形不强制用全色板。
* **同一几何对象在连续分步图中必须保持颜色一致**，不得因步骤切换随意更改颜色语义。
* 不得将红色同时用作辅助线与最终结论的通用颜色；错误与验证提示只出现在审计报告中，严禁混入正式教学图形。

### 4.2 区域填充样式（5 档）

不透明度仅作用于区域填充，不得降低轮廓线和文字的清晰度：

| 样式名 | 基础颜色 | 不透明度 | 默认用途 |
| :--- | :--- | :--- | :--- |
| `fillA` | `hlblue` | `20%` | 待求阴影区、第一组对照区域 |
| `fillB` | `hlorange` | `24%` | 第二组对照区域、全等或补形区域 |
| `fillC` | `hlgreen` | `18%` | 第三组对照区域 |
| `fillNeutral` | `black` | `8%` | 次要区域、背景区域 |
| `fillNone` | 无 | `0%` | 普通空白区域 |

### 4.3 命名线条样式（10 档）

统一采用圆角连接（`line join=round`）及圆端处理（`line cap=round`）：

| 样式名 | 颜色 | 线宽 | 线型 | 用途 |
| :--- | :--- | :--- | :--- | :--- |
| `geo` | `black` | `0.8pt` | 实线 | 原题主轮廓 |
| `aux` | `auxred` | `0.7pt` | 虚线 | 辅助线、延长线、垂线 |
| `auxsolid` | `auxred` | `0.85pt` | 实线 | 新构造的重要边 |
| `auxblack` | `black!75` | `0.6pt` | 虚线 | 背景参考线 |
| `gridline` | `black!50` | `0.45pt` | 细虚线 | 格点纸、辅助网格 |
| `axis` | `black` | `0.7pt` | 带箭头实线 | 坐标轴 |
| `dimension` | `shadegray` | `0.55pt` | 标注线 | 长度与距离标注 |
| `relation` | `black` | `0.6pt` | 实线 | 等长、等角、平行关系标记 |
| `focus` | `primary` | `1.05pt` | 实线 | 当前步骤重点对象 |
| `inactive` | `black!45` | `0.55pt` | 实线 | 已完成或非当前重点对象 |

### 4.4 数学标记与语义图层

* **直角符号**：统一封装为 `\mgRightAngle{P1}{Vertex}{P2}`（**直角顶点在中间参数**），固定视觉尺寸 `4.5pt`、线宽 `0.6pt`、默认黑色，不因图形缩放而改变最终输出尺寸，必须基于真实垂直关系（点积误差 `< 1e-6`）生成。
* **等长/等角/平行标记**：分别用单/双/三刻线、单/双/三弧线、单/双/三箭头区分不同关系组，不得仅靠颜色表示相等；角度弧线避开顶点标签与边长标注。
* **点与标签**：点名采用数学斜体（`$A$`），数值、单位及函数名采用正体（`$12\cm$`）；标签优先置于图形外侧合理位置，避免压线、压顶点或压阴影区；内部计算点默认隐藏，但必须在 `.ggb` 中保留其构造依赖。
* **语义图层自底向上**：`L00background`（背景/网格）→ `L10region`（区域填充/阴影）→ `L20reference`（参考线/非重点对象）→ `L30given`（原题已知对象）→ `L40construction`（辅助构造/新增对象）→ `L50relation`（直角/等长/等角/平行标记）→ `L60focus`（当前聚焦高亮）→ `L70annotation`（顶点与边长标签）。
* **四套展示模式**：支持 `Color`（默认教学语义彩色）、`Print`（纯黑白/斜线填充印刷）、`Focus`（前序淡化为 `inactive`、当前步高亮 `focus`）、`Overlay`（叠加对照）。

### 4.5 多幅分步图与三元 JSON 规格 Schema

* 每道例题除原题图（`step-01`）外，在教师版拆分为 **3–4 幅循序渐进的分步图**（例如：`步骤 1：辅助构造` → `步骤 2：全等/相似转化` → `步骤 3：得出结论`），使用 `stepgallery` 并排展示并配双行简明图注（步骤标题 + 核心关系式）。
* `engine/mathgeo_pipeline.py` 已内置以下几何构造原语：`FreePoint`、`Midpoint`、`Segment`、`Line`、`PerpendicularLine`、`ParallelLine`、`IntersectLines`、`Rotate`、`Dilate`、`Vector`、`Translate`、`Reflect`、`CircleRadius`、`IntersectCircles`、`Polygon`。
* 单题三元 JSON 规格结构示例（也可直接拷贝 `templates/new_lecture_starter/problem_spec_template/`）：

```json
// 1. construction.json — 纯几何构造与解析约束（与样式完全解耦）
{
  "problem_id": "ex1-1",
  "scale": 0.9,
  "objects": [
    {"id": "B", "type": "FreePoint", "coords": [0, 0]},
    {"id": "C", "type": "FreePoint", "coords": [3, 0]},
    {"id": "A", "type": "FreePoint", "coords": [0, 2.2]},
    {"id": "D", "type": "FreePoint", "coords": [2, 2.2]},
    {"id": "E", "type": "Rotate", "source": "C", "center": "D", "angle_deg": 90},
    {"id": "line_AD", "type": "Line", "points": ["A", "D"], "internal": true},
    {"id": "perp_C", "type": "PerpendicularLine", "point": "C", "line": "line_AD", "internal": true},
    {"id": "F", "type": "IntersectLines", "line1": "line_AD", "line2": "perp_C"}
  ],
  "verifications": [
    {"type": "perpendicular", "p1": "C", "vertex": "D", "p2": "E"},
    {"type": "equal_length", "seg1": ["D", "C"], "seg2": ["D", "E"]}
  ]
}
```

```json
// 2. semantics.json — 教学语义角色、区域填充、标记与标签方位
{
  "regions": [
    {"id": "tri_ADE", "points": ["A", "D", "E"], "style": "fillA"},
    {"id": "tri_DFC", "points": ["D", "F", "C"], "style": "fillB"}
  ],
  "right_angles": [
    {"p1": "A", "vertex": "B", "p2": "C"},
    {"p1": "C", "vertex": "D", "p2": "E"},
    {"p1": "D", "vertex": "F", "p2": "C"}
  ],
  "labels": {
    "A": {"pos": "left=2pt"},
    "E": {"pos": "above right=1pt"}
  }
}
```

```json
// 3. steps.json — 分步可见性控制（step-01 为原题图，step-02..0N 为教师版推导分步图）
{
  "steps": [
    {"step": 1, "title": "原题图", "visible_points": ["A","B","C","D","E"], "visible_regions": ["tri_ADE"]},
    {"step": 2, "title": "步骤 1：辅助构造", "subtitle": "作 CF⊥AD, EG⊥AD", "visible_points": ["A","B","C","D","E","F","G"], "visible_aux": ["CF","EG"]},
    {"step": 3, "title": "步骤 2：全等转化", "subtitle": "△DFC ≅ △EGD ⇒ EG=1", "visible_regions": ["tri_ADE","tri_DFC","tri_EGD"]}
  ]
}
```

* **GeoGebra `.ggb` 导出与五维审计**：每道例题导出合法 `geometry.ggb`（保留对象构造依赖，内部辅助对象设 `<show object="false" label="false"/>`），并自动通过（1）数学约束误差 `< 1e-6`；（2）`.ggb` 回读重载；（3）LuaLaTeX 独立编译；（4）语义样式一致性；（5）灰度对比度与拥挤顶点间距检查。

---

## 五、BHCexam 升级版 LaTeX 排版与公式精排规范

### 5.1 字体与国标数学符号（`tex_core/styles/mathfonts.sty`）

* 编译器锁定 **LuaLaTeX**；中文字体使用 `babel` 显式锁定：`Noto Serif CJK SC`（正文宋体）、`Noto Sans CJK SC`（各级标题黑体）、`Noto Sans Mono CJK SC`（等宽），数学字体锁定 `Latin Modern Math`（或已安装的 `STIX Two Math` / `XITS Math`），不依赖 `ctex`、`enumitem`、`tasks`、`lastpage`、`needspace`、`tcolorbox`。
* 国标数学符号已在 `\AtBeginDocument{...}` 内统一重载：`\geqslant`、`\leqslant`、斜体 `\parallel`（`\mathrel{/\mskip-2.5mu/}`）、正体算子 `\rtri`、`\degc`、`\cm`、`\cmsq`。

### 5.2 数学公式精排规范

* 展示型分式优先使用 `\dfrac`，行内分式按行高与可读性合理选用 `\frac` 或斜杠形式，避免行距被撑裂或分式过度拥挤。
* 多行推导必须使用 `align*` 等对齐环境，使等号、不等号或推导符号形成统一视觉基准线；复杂推导可采用左侧公式、右侧 `\quad\text{（理由）}` 批注，严禁通过手工插入空格模拟对齐。
* 变量用斜体，数字、运算符、单位及标准函数名（`\sin`, `\cos`, `\ln`, `\mathrm{Rt}\triangle`）用正体；括号按内容高度使用 `\left...\right` 或 `\bigl...\bigr` 合理伸缩；分段函数使用 `cases` 环境。

### 5.3 统一文档类与公开命令 API 契约

| 模块 | 命令 / 环境 | 行为与规范 |
| :--- | :--- | :--- |
| `mathexam.cls` | `\documentclass[edition=student\|teacher, theme=color\|print, mode=lecture\|gaokao, fontsize=10pt]{mathexam}` | 默认 `theme=color` 保证学生版与教师版视觉排版完全统一；`edition` 仅控制解析/答案显隐；`theme=print` 按需一键切纯黑白印刷 |
| `mathlayout.sty` | `\course{...}`、`\title{...}`、`\makemathtitle` | 简洁抬头：仅保留主标题与双线分隔，**不写 `\subtitle` 与 `\notice`** |
| `mathlayout.sty` | `\lecturesection{...}` | 讲义一级栏目（如「内容综述」「例题精讲」「习题精选」），内置防页尾孤立标题 |
| `mathlayout.sty` | `\textwithfig[0.64]{左栏题干}{右栏图形}{图注}` | 左文右图防跨页串题容器，左右两栏顶部精准齐平 |
| `mathlayout.sty` | `\mgstepfig[max_width]{Color\|Print\|Focus}{path}` | 自动测量外部 TikZ 宽度，超宽等比缩放，永不 Overfull `\hbox` |
| `mathlayout.sty` | `\begin{stepgallery}...\end{stepgallery}` + `\stepcap{标题}{公式}` | 多幅分步图居中并排容器，使用 `\begingroup\centering...\par\endgroup` 消除页首多余 `\topsep` |
| `mathquestions.sty` | `\questiongroup{大题名}{说明}` | 试卷大题分组（自动生成「一、二、三……」中文编号） |
| `mathquestions.sty` | `\exampletitle{例 1-1}[模型]` / `\exercisetitle{1}[分值]` / `\subq[分值]` | 统一题号与小问编号；在 `minipage` 顶部自动抑制段前距以与右图齐平 |
| `mathquestions.sty` | `\fillin[1.7cm]{答案}` | 文本与数学模式双安全（`\ifmmode`）；学生版留空下划线，教师版填答；若参数为空 `{}` 则两版均保留完整宽度下划线 |
| `mathquestions.sty` | `\fourchoices[auto\|1\|2\|4]{A}{B}{C}{D}` | 基于 `\settowidth` 真实渲染宽度自动选择 4 列 / 2×2 / 1 列，表前 `\noindent` 防缩进溢出，内置 `1.8em` 悬挂缩进 |
| `mathquestions.sty` | `teacherguide`、`analysis`、`teachersteps`、`solution[3.2cm]`、`remark` | 使用 `xparse` `+b` 捕获正文，学生版直接丢弃不执行（杜绝计数器漂移）；`solution` 学生版用**不带星号**的 `\par\vspace{#1}` 预留答题空间 |

### 5.4 页面参数与 12 条实战避坑铁律

页面参数锁定为：`a4paper, left=20mm, right=20mm, top=18mm, bottom=18mm, headheight=14pt, headsep=5mm, footskip=8mm`，`linespread{1.36}`，`widowpenalty=10000`，`clubpenalty=10000`。双版页眉左侧为讲次标题、右侧分别为「学生讲义版 / 教师解析版」，页脚居中「第 X 页 共 Y 页」。

1. 禁止自定义 `\mathsection`、`\mathgroup`（改用 `\lecturesection`、`\questiongroup`）。
2. 禁止依赖 `\chinese`（改用纯 LaTeX `\mathzhnum`）。
3. 禁止依赖 `lastpage` / `needspace` / `enumitem`，全部使用 `tex_core/` 内置轻量实现。
4. 禁止在 `\AtBeginDocument` 之外重定义 `\ge`/`\le`/`\parallel`。
5. `\fillin` 必须用 `\ifmmode` 区分数学模式与文本模式。
6. `\fillin[width]{}` 遇到空答案时两版均须保持 `#1` 宽度的标准下划线。
7. `mathexam.cls` 默认字号用标准 `10pt`，仅执行 `\ProcessKeyvalOptions*`，不透传未知选项。
8. `\fourchoices` 内所有 `tabularx{\linewidth}` 前必须加 `\noindent`。
9. **`solution` 与 `teacheronly` 预留空白严禁使用 `\vspace*{#1}`，必须使用不带星号的 `\par\vspace{#1}`**，彻底杜绝换页时下一页顶部出现 3cm+ 大块空白。
10. `stepgallery` 严禁包裹 `\begin{center}...\end{center}`，改用 `\begingroup\centering...\par\endgroup`。
11. `\exampletitle` / `\exercisetitle` 在 `minipage` 顶部抑制段前距，确保首行与右图顶部齐平。
12. 若首页包含「内容综述」与「教法指导」，控制首图比例使「教法指导」完整留在第 1 页，并在「例题精讲」前分页（`\clearpage`），保证两版第 2 页均从「例题精讲」顶部齐平起排。

---

## 六、强制验证、视觉质检闭环与自修复协议

未完成以下全部校验之前，**严禁向用户声称已完成或交付文件**：

1. **双版 2 遍编译与程序审计**：运行 `python3 engine/audit_build.py --lecture-dir work/<lecture_slug> --name <lecture_slug>`，核查 `audit/report.json` 必须全部满足：
   - `rc == 0`、`overfull_hbox_count == 0`、`overfull_vbox_count == 0`
   - `undefined_refs == 0`、`missing_chars == 0`、`unused_options == 0`
   - `all_fonts_embedded == true` 且学生版与教师版 `max_rgb_chroma` 一致
2. **试卷题型回归测试**：如修改过 `tex_core/`，必须重新编译 `templates/tests/test_gaokao_sample.tex`（2 遍）确认 0 警告。
3. **逐类页面视觉审查**：使用看图工具实际查看 `work/<lecture_slug>/previews/` 下两版的第 1 页、第 2 页、中后页换页顶部、分步图页与习题页；若发现任何标签压线、截断、孤行或页首多余空白，必须回改源码并重编复核直至零缺陷。

---

## 七、最终交付物清单与一键复用指令模板

运行 `engine/package_release.py` 后，向用户交付：

1. `<讲次与专题名>_教师解析版.pdf`
2. `<讲次与专题名>_学生讲义版.pdf`
3. `<讲次与专题名>_完整工程.zip`

### 一键调用模板（以后换新讲义直接复制这一段即可）

**场景 A：重构新专题讲义（直接拉取你的 GitHub 仓库复用）**

```text
请先克隆并复用我的标准数学排版工作区仓库：https://github.com/admbb/math-agent-workspace
严格按照仓库中 AGENTS.md 与 prompts/数学讲义_LaTeX与GeoGebra分步图重构提示词.md 的全部规范，
将附件《第 XX 讲 XXXXXX.pdf》重构为视觉排版完全统一的学生讲义版 PDF、教师解析版 PDF
以及包含可编辑 .ggb 与模块化 LaTeX 源码的完整工程压缩包。
要求：
1. 直接复用仓库的 tex_core/ 与 engine/，不要重写类或样式；
2. 首页抬头仅保留主标题与双线分隔，不加多余副标题或装饰说明；
3. 每道核心例题拆分 3-4 幅语义分步图并同步导出可编辑 geometry.ggb；
4. 两版配色、字体、页边距与页首起排完全统一，学生版换页顶部不得出现多余空白；
5. 运行 engine/audit_build.py 零警告通过并经逐页视觉看图检查后，用 engine/package_release.py 打包交付。
```

**场景 B：排版正式高考试卷 / 模拟测试卷（可选纯黑白印刷）**

```text
请先克隆并复用我的标准数学排版工作区仓库：https://github.com/admbb/math-agent-workspace
严格按照仓库中 mathexam.cls 规范，将附件试卷重构为单源双版（学生考试卷 + 教师解析卷）LaTeX 工程与 PDF。
要求：选择题使用 \fourchoices 按真实渲染宽度自动 4列/2×2/1列排布并带悬挂缩进，
填空使用 \fillin，如需纯黑白印刷请启用 theme=print，经 audit_build.py 零警告审计与视觉复核后交付。
```