# 实战踩坑避雷清单与视觉/编译终审 Checklist

本清单汇总了在真实 LuaLaTeX 容器环境下重构《第 26 讲》全流程中遇到并已彻底修复的所有工程陷阱，供后续 Agent 零失误复用。

---

## 一、LaTeX 与宏包避坑清单（必须遵守）

| # | 踩坑现象 | 根本原因 | 已固化的标准解决方案 |
| :--- | :--- | :--- | :--- |
| 1 | `File 'ctex.sty' / 'lastpage.sty' / 'enumitem.sty' not found` | 精简 Linux/TeX 容器通常不含中文大宏包与部分可选包 | 使用 `babel` 显式配置 Noto CJK 字体；用 `\AtEndDocument{\label{mathlayout:LastPage}}` 替代 `lastpage`；用轻量 `\mathneedspace` 替代 `needspace` |
| 2 | `Command \mathsection / \mathgroup already defined` | 两者均为 LaTeX2e / NFSS 内置核心命令 | 栏目统一用 `\lecturesection`，大题分组统一用 `\questiongroup` |
| 3 | `\chinese{...}` 报错未定义 | `\chinese` 属于 `ctex` 宏包 | 在 `mathquestions.sty` 中内置纯 LaTeX 映射 `\mathzhnum{<counter>}` |
| 4 | 国标 `\geqslant` / 斜体 `\parallel` 不生效 | `unicode-math` 会在 `\AtBeginDocument` 重新覆盖这些符号 | 在 `mathfonts.sty` 中将重定义包裹在 `\AtBeginDocument{...}` 内 |
| 5 | `Command \bfseries invalid in math mode` | `\fillin` 被用在 `$...$` 数学模式内部时调用了文本加粗 | `\fillin` 内部用 `\ifmmode` 分支，数学模式与文本模式双兼容 |
| 6 | 教师版无答案习题填空坍缩成极短 `_` | 传入空参数 `\fillin{}` 时未走固定宽度盒 | `\fillin` 先判 `\if\relax\detokenize{#2}\relax`，空参数时双版均输出标准 `\makebox[#1]{}` 下划线 |
| 7 | `Unused global option(s): [10.5pt]` 或 `[edition=...]` | `article` 仅支持 `10pt/11pt/12pt`；多余 `\DeclareOption*` 会透传未知选项 | `mathexam.cls` 默认 `fontsize=10pt`，仅调用 `\ProcessKeyvalOptions*` 不透传给 `article` |
| 8 | `\fourchoices` 出现 `Overfull \hbox (20.0pt too wide)` | `tabularx{\linewidth}` 前缺少 `\noindent`，叠加上了 `2em` 首行缩进 | 在 `\fourchoices` 三个布局分支的 `\begin{tabularx}` 前均加 `\noindent` |
| 9 | **学生版每页顶部凭空空出约 3.2 cm 空白** | `solution` 环境学生版留白使用了带星号的 `\vspace*{#1}`，换页时不会被丢弃 | 改用不带星号的 `\par\vspace{#1}`，换页处自动吞掉多余留白 |
| 10 | `stepgallery` 在页首额外下移 | `\begin{center}...\end{center}` 内部带 `\topsep` 弹性间距 | 改用 `\begingroup\centering ... \par\endgroup` |
| 11 | `textwithfig` 左栏题干比右图矮 8pt | `\exampletitle` 在 `minipage` 顶部仍输出了 `\vspace{8pt}` | 加入 `\if@minipage\else\par\vspace{8pt}...\fi`，左栏首行与右图顶部精准齐平 |
| 12 | `\mgRightAngle` 直角画歪或标错角 | 参数顺序与旧宏不一致 | 牢记 `\mgRightAngle{P1}{Vertex}{P2}` 的**直角顶点在中间参数** |

---

## 二、交付前必检终审 Checklist

### A. 编译与程序审计（`audit/report.json`）
- [ ] `student` 与 `teacher` 均经 2 遍 LuaLaTeX 编译且退出码为 `0`
- [ ] `overfull_hbox_count == 0` 且 `overfull_vbox_count == 0`
- [ ] `undefined_refs == 0`、`missing_chars == 0`、`unused_options == 0`
- [ ] `all_fonts_embedded == true`（`pdffonts` 无未嵌入字体）
- [ ] `tests/test_gaokao_sample.tex` 回归测试零警告通过

### B. 视觉抽检（`pdftoppm -png -r 140` 逐类页面看图）
- [ ] **首页（第 1 页）**：抬头仅含主标题与双线分隔，无冗余副标题/广告语；若含教法指导，完整留在第 1 页无孤行跨页
- [ ] **第 2 页起排**：学生版与教师版均从「例题精讲」顶部齐平起排，左文右图顶对齐
- [ ] **中后页页首**：学生版与教师版任意换页顶部均紧贴页眉线自然起排，无 3cm 大块空白
- [ ] **视觉统一性**：学生版与教师版颜色、字体、图注、线宽、页眉页脚完全一致
- [ ] **分步图清晰度**：每道例题 3–4 幅分步图无顶点标签压线、无重叠、同对象跨步同色
- [ ] **习题填空**：空白下划线长度整齐，数学公式与单位间距舒适
