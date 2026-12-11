# BHCexam 源码研究与统一 LaTeX 数学排版体系说明

## 一、BHCexam 项目源码深度调研结论

基于对开源项目 `mathedu4all/bhcexam`（`BHCexam.cls` v1.9，2025/05/29，LPPL 1.3+）源码及官方示例（`example_student_paper.tex` / `example_teacher_paper.tex`）的逐行审计与环境验证，总结如下：

### 1.1 值得保留与发扬的核心设计
- **单源双版机制**：通过类选项（`answers` / `edition=student|teacher`）在同一份 `.tex` 源码下切换学生版与教师解析版，避免两套文件手工同步出错。
- **国标数学符号习惯**：统一采用 `\geqslant`、`\leqslant` 与斜体平行符号 `/\mskip-2.5mu/`，符合中国中小学教材与高考试卷视觉规范。
- **选择题真实宽度测量**：使用 `\settowidth` 测量选项真实渲染宽度，而非按字符个数粗暴估算，从而自动决定四列单行、两列两行或单列四行布局。
- **填空与分值题型封装**：提供 `\key`（本体系升级为 `\fillin`）、大题分组、小题与解析环境，使教师专注于数学内容本身。

### 1.2 源码审计发现的不足与本体系的定向改进

| 维度 | BHCexam v1.9 实测局限 | 本体系（`mathexam.cls` + `styles/*.sty`）改进方案 |
| :--- | :--- | :--- |
| **引擎与宏包依赖** | 强依赖 `ctex`、`enumitem`、`pifont`、`bbding`、`romannum`，在精简 LuaLaTeX 容器中无法直接编译 | 基于 `babel` + `Noto Serif/Sans CJK SC` + `unicode-math` (`Latin Modern Math`) 显式锁字，零外部生僻宏包依赖 |
| **数学字体配置** | 加载了 `unicode-math` 但未显式调用 `\setmathfont` | 在 `mathfonts.sty` 显式锁定 `Latin Modern Math`，并在 `\AtBeginDocument` 后重载国标符号 |
| **隐藏解析副作用** | 使用 `\setbox\z@\vbox\bgroup...\egroup` 吞掉 `solution`，隐藏内容仍会被 TeX 执行，易导致内部计数器漂移或 TikZ 额外开销 | 使用 `xparse` 的 `+b` 环境捕获正文，学生版直接丢弃不执行，并按需预留精确的答题留白高度 |
| **印刷与配色规范** | 教师解析默认使用纯红 `\color{red}`，长文阅读刺眼且黑白印刷对比度不均 | 引入学院蓝 `#1B365D` 与沉稳灰 `#5A5F69`；默认学生版与教师版视觉排版完全统一（均使用学院蓝 `#1B365D` 与语义配色），并保留 `theme=print` 可选参数一键切换纯黑白印刷模式 |
| **选择题边界瑕疵** | 上游 `\sixchoices` 存在参数映射笔误（`D.~#5`, `E.~#2`）；长选项换行缺少悬挂缩进 | `mathquestions.sty` 中的 `\fourchoices` 内置悬挂缩进（`1.8em`）、真实宽度三档自适应及手动 `[1|2|4]` 覆盖 |
| **几何绘图集成** | 无统一几何样式层，TikZ 图形样式散落在正文 | 无缝集成 `mathgeometry.sty` 语义样式层与 `mathgeo_pipeline.py` 生成的可编辑 `.ggb` + 分步 TikZ 片段 |

---

## 二、目录结构与模块化职责

```text
math-typeset/
├── classes/
│   └── mathexam.cls          # 统一文档类（edition=student|teacher, theme=color|print, mode=lecture|gaokao）
├── styles/
│   ├── mathfonts.sty         # 显式思源宋/黑 + Latin Modern Math + 国标数学符号
│   ├── mathgeometry.sty      # 语义化几何配色、线型、固定 4.5pt 直角符号与 Print/Color 切换
│   ├── mathlayout.sty        # 正式 A4 页边距、页眉页脚、防孤立分页、图文混排与 stepgallery
│   └── mathquestions.sty     # 题型封装、数学模式安全 \fillin、自适应 \fourchoices 与安全双版环境
├── lecture26/
│   ├── figures/ex1-1..ex6-4/ # 15 道例题的可编辑 geometry.ggb 与 60 个分步 TikZ 源码
│   ├── source/               # content.tex（单源正文）、student.tex、teacher.tex
│   ├── pdf/                  # 编译输出的学生讲义版与教师解析版 PDF
│   └── audit/                # compile.log 与自动化质量审计 report.json
├── tests/
│   └── test_gaokao_sample.tex# 试卷题型与选择题自适应排布回归测试样卷
└── audit_build.py            # 一键双版编译、字体嵌入、Overfull 与黑白灰度审计脚本
```

---

## 三、命令行复现与扩展用法

在 `math-typeset/` 根目录下执行一键构建与全自动质量审计：

```bash
python3 audit_build.py
```

如需单独编译任意新讲义或试卷（支持 `TEXINPUTS` 零系统污染调用）：

```bash
cd lecture26/source
TEXINPUTS="../../classes:../../styles:" lualatex -interaction=nonstopmode teacher.tex
TEXINPUTS="../../classes:../../styles:" lualatex -interaction=nonstopmode student.tex
```
