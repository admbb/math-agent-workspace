# 数学讲义与试卷 LaTeX + GeoGebra 分步图重构工作区（Agent Turnkey Kit）

> **GitHub 标准仓库**：`https://github.com/admbb/math-agent-workspace`

本工作区是一套**开箱即用、可完全复现**的数学教研排版与语义绘图工程套件，融合了 **BHCexam 试卷/讲义单源双版思想** 与 **GeoGebra + TikZ 语义化分步图解流水线**。将其完整提供给任何支持终端与 LuaLaTeX 的 AI Agent，即可把任意中国中小学数学讲义/试卷 PDF 转化为出版级「学生讲义版 PDF + 教师解析版 PDF + 可编辑 `.ggb` 工程 + 模块化 LaTeX 源码」。

---

## 目录索引

| 路径 | 职责说明 |
| :--- | :--- |
| `AGENTS.md` | **AI Agent 必读总入口**：6 步端到端执行 SOP、命令行调用与硬性验收指标 |
| `prompts/数学讲义_LaTeX与GeoGebra分步图重构提示词.md` | 完整任务提示词（可直接粘贴发送给其他 Agent） |
| `tex_core/classes/mathexam.cls` | 统一文档类（v1.1，支持 `edition=student\|teacher`、`theme=color\|print`、`mode=lecture\|gaokao`） |
| `tex_core/styles/` | 四大核心样式包：`mathfonts.sty`、`mathgeometry.sty`、`mathlayout.sty`、`mathquestions.sty` |
| `engine/mathgeo_pipeline.py` | GeoGebra `.ggb` + TikZ 语义分步图核心求解与五维审计引擎 |
| `engine/audit_build.py` | 通用双版 LuaLaTeX 编译、Overfull/字体嵌入审计与 PNG 预览渲染脚本 |
| `engine/package_release.py` | 一键打包学生版 PDF、教师版 PDF 与纯净源码 ZIP 的发布脚本 |
| `engine/palette.json` | 语义色彩系统单源 JSON 定义 |
| `docs/` | BHCexam 源码调研报告、几何绘图完整规范、实战避坑与终审 Checklist |
| `templates/new_lecture_starter/` | 新讲义零起步脚手架（`content.tex` / `student.tex` / `teacher.tex` + 单题 JSON 模板） |
| `templates/tests/test_gaokao_sample.tex` | 高考试卷题型与选择题真实宽度自动分列回归测试样卷 |
| `examples/lecture26_complete/` | **黄金参考范例**：《第 26 讲 补形法之构造弦图》完整工程（含 15 个 `.ggb`、60 个分步 TikZ、双版 PDF 与零警告审计报告） |

---

## 快速验证（30 秒复现黄金范例）

在工作区根目录执行以下命令，即可直接复现并审计《第 26 讲》双版 PDF：

```bash
python3 engine/audit_build.py \
  --lecture-dir examples/lecture26_complete \
  --name lecture26
```

编译高考试卷题型回归测试样卷：

```bash
cd templates/tests
TEXINPUTS="../../tex_core/classes:../../tex_core/styles:" lualatex -interaction=nonstopmode test_gaokao_sample.tex
TEXINPUTS="../../tex_core/classes:../../tex_core/styles:" lualatex -interaction=nonstopmode test_gaokao_sample.tex
```

---

## 环境依赖

- **TeX 发行版**：TeX Live（需含 `lualatex`、`unicode-math`、`babel`、`tikz`、`geometry`、`fancyhdr`、`tabularx`、`xparse`、`kvoptions`；**无需** `ctex`、`enumitem`、`lastpage`、`needspace`）
- **字体**：`Noto Serif CJK SC`、`Noto Sans CJK SC`、`Noto Sans Mono CJK SC`、`Latin Modern Math`
- **Python 3.10+**：`Pillow`、`numpy`、`pypdf`（可选）
- **PDF 工具**：`poppler-utils`（`pdftoppm`、`pdffonts`）
