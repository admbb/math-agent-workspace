# AGENTS.md — 数学讲义与试卷 LaTeX + GeoGebra 分步图重构 Agent 执行指南

> **GitHub 标准仓库**：`https://github.com/admbb/math-agent-workspace`

> 本文件面向所有具备终端、Python 3 与 LuaLaTeX 能力的 AI Agent（Gemini / Claude Code / Codex / Cursor 等）。当用户提供一个数学讲义或试卷 PDF 并要求按本工作区规范重构时，请**严格按以下 6 步 SOP 执行**，不得跳步，未通过第 5 步视觉与日志审计不得交付。

---

## 一、核心优先级与不可违背底线

**数学正确性 > 排版规范性 > 推导逻辑清晰 > 阅读舒适度 > 视觉美观**

1. **零几何编造**：所有例题图形必须由解析坐标或几何约束求解生成（复用 `engine/mathgeo_pipeline.py`），同步导出可编辑 `.ggb` 与分步 `.tikz.tex`；直角符号必须调用 `\mgRightAngle{P1}{Vertex}{P2}`（**顶点居中**），禁止凭肉眼手绘假直角。
2. **单源双版，视觉完全统一**：一份 `content.tex` 同时驱动 `student.tex` 与 `teacher.tex`。两版共用完全一致的 `tex_core/classes/mathexam.cls`（默认 `theme=color`）、配色、字号、页边距、页眉页脚与配图风格，**仅切换解析、分步图解、教法指导与填空答案的显隐**。
3. **简洁正式，严禁过度装饰**：首页抬头仅保留主标题与双线分隔，禁止添加冗余副标题、技术栈标语、花哨彩色横幅或卡片边框。
4. **零页首多余空白**：学生版 `solution` 留白已锁定为不带星号的 `\vspace{#1}`（换页自动截断），页边距锁定为 `top=18mm, bottom=18mm, headsep=5mm`；严禁改回 `\vspace*` 或在 `stepgallery` 中使用 `center` 环境。
5. **不污染系统环境**：所有自定义 `.cls` 与 `.sty` 均位于 `tex_core/`，编译时一律通过环境变量 `TEXINPUTS="<abs>/tex_core/classes:<abs>/tex_core/styles:"` 注入。

---

## 二、标准 6 步执行 SOP

### 第 1 步：环境自检与原稿解析
1. 确认终端可用工具：`lualatex`、`pdftoppm`、`pdffonts`、`python3`（含 `PIL`、`numpy`、`pypdf`）。
2. 逐页读取用户提供的源 PDF（文字 + 渲染页面图片），完整提取：
   - 讲次与主标题（如 `第 XX 讲\quad 专题名称`）；
   - 内容综述、教法指导（若原稿有）；
   - 全部例题（题干、已知数据、原题图、分析、解答、评注）；
   - 全部课后习题（含填空位置与配图）。
3. 核对每道例题的数学计算与几何关系，确保零笔误。

### 第 2 步：初始化新讲义目录
复制 `templates/new_lecture_starter/` 为 `work/<lecture_slug>/`（如 `work/lecture27/`）：
```bash
cp -r templates/new_lecture_starter work/lecture27
```

### 第 3 步：批量生成可编辑 `.ggb` 与分步 TikZ 图
1. 参照 `examples/lecture26_complete/build_lecture26_specs.py` 与 `templates/new_lecture_starter/problem_spec_template/`，为每道例题编写精确的 `construction.json`、`semantics.json`、`steps.json`：
   - `step-01`：原题图（与原题条件 100% 一致）；
   - `step-02` ~ `step-0N`（建议共 3–4 步）：循序渐进展示「辅助构造 → 全等/相似/割补转化 → 得出结论」；
   - 同一对象跨步骤保持颜色与语义一致（`geo` 黑、`auxred` 砖红辅助线、`hlblue`/`hlorange`/`hlgreen` 对照区域）。
2. 调用 `engine/mathgeo_pipeline.py` 批量执行，将生成的 `geometry.ggb` 与 `step-*.tikz.tex` 输出至 `work/<lecture_slug>/figures/<problem_id>/`，并确认五维审计全部通过。

### 第 4 步：编写单源 `content.tex`
在 `work/<lecture_slug>/source/content.tex` 中编写正文（可直接对照 `examples/lecture26_complete/source/content.tex`）：
- 抬头仅写 `\course{...}`、`\title{...}`、`\makemathtitle`（不写 `\subtitle` 与 `\notice`）；
- 一级栏目使用 `\lecturesection{...}`（不要用 `\mathsection`）；试卷大题使用 `\questiongroup{...}{...}`（不要用 `\mathgroup`）；
- 左文右图使用 `\textwithfig[0.64]{题干}{\mgstepfig[0.95\linewidth]{Color}{../figures/<pid>/step-01.tikz.tex}}{例 X-X 原题图}`；
- 教师版专属内容分别放入 `teacherguide`、`analysis`、`teachersteps`（内含 `stepgallery` 多图并排）、`solution[3.2cm]`、`remark`；
- 填空统一使用 `\fillin[1.7cm]{答案}`（支持文本与数学模式；原稿无答案的习题填 `\fillin[1.7cm]{}`）；
- 选择题统一使用 `\fourchoices{A}{B}{C}{D}`（按真实渲染宽度自动 4 列 / 2×2 / 1 列，带悬挂缩进）。

### 第 5 步：自动化双版编译、日志审计与视觉复核
运行统一编译审计脚本：
```bash
python3 engine/audit_build.py --lecture-dir work/lecture27 --name lecture27
```
检查 `work/lecture27/audit/report.json`，**必须同时满足全部硬指标**：
- `student.ok == true` 且 `teacher.ok == true`
- `overfull_hbox_count == 0`、`overfull_vbox_count == 0`
- `undefined_refs == 0`、`missing_chars == 0`、`unused_options == 0`
- `all_fonts_embedded == true`

随后使用看图工具检查 `work/lecture27/previews/` 下的关键页面 PNG（首页、第 2 页起排页、分步图页、跨页顶部、习题页），对照 `docs/03_pitfalls_and_qa_checklist.md` 逐项排查：
- 无标签压线、无文字截断、无换页顶部多余空白；
- 学生版与教师版视觉风格、配色、页眉页脚完全一致；
- 如发现任何瑕疵，回改源码后重新执行 `audit_build.py` 并复核。

### 第 6 步：一键打包交付
运行发布脚本生成最终三件套：
```bash
python3 engine/package_release.py \
  --lecture-dir work/lecture27 \
  --lecture-name lecture27 \
  --title "第27讲_专题名称" \
  --out-dir release_out
```
向用户交付 `release_out/` 下的：
1. `<标题>_教师解析版.pdf`
2. `<标题>_学生讲义版.pdf`
3. `<标题>_完整工程.zip`（含 `tex_core/`、`figures/` 全部 `.ggb` 与 TikZ、`source/`、`pdf/`、`audit/`、`tests/` 与 `audit_build.py`）
