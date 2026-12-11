# GeoGebra + TikZ 数学几何绘图系统（最小可运行闭环 v1.0）

## 1. 上游开源项目调研结论

| 项目 | 许可证 | 技术栈 | 已复用/借鉴能力 | 技术限制 |
| :--- | :--- | :--- | :--- | :--- |
| [AnimaGeo](https://github.com/ivaleo/animageo) (`v1.35.0`) | Apache-2.0 | Python 3.11+ | 直接复用 `animageo.parsers.ggb_parser` 对生成的 `.ggb` 进行真实重载与依赖图校验；参考其声明式样式层与 TikZ 导出分层设计 | 完整渲染链重度依赖 `manim` 与 `pycairo`；不支持从零生成 `.ggb` 及中文 K-12 多步教学双编码 |
| [codex-geogebra-geometry](https://github.com/Mars723/codex-geogebra-geometry) | MIT | Node.js ESM | 借鉴其 `construction.json` 结构化构造规范（严格隔离 `given/construction` 与 `conclusion`）及数学关系/误导关系双审计架构 | `build_geogebra.mjs` 强依赖在线 GeoGebra Web3D CDN 与无头浏览器；`emit_tikz.mjs` 缺少集中样式包、9 层渲染与黑白打印双编码 |

## 2. 目录结构

```text
mathgeo_system/
├── engine/mathgeo_pipeline.py   # 几何求解 → 动态GGB导出 → AnimaGeo重载校验 → 统一TikZ生成 → LuaLaTeX编译 → 五维审计
├── input/                       # 基准测试题（第26讲 例3-1）构造、语义与五步配置
├── styles/
│   ├── palette.json             # 集中色板、填充、线型、标记与 9 层定义
│   └── mathgeometry.sty         # 独立 TikZ 样式宏包（Color/Print/Minimal/Focus 四模式 + 固定 4.5pt 直角等标记）
└── output/                      # 严格符合第十二章统一输出规范的真实运行产物
    ├── geometry.ggb             # 可编辑动态 GeoGebra 文件（含 33 条动态命令，已通过 AnimaGeo 重载验证）
    ├── construction.json / semantics.json / steps.json
    ├── styles/ (palette.json, mathgeometry.sty)
    ├── tikz/ (geometry.raw.tex, geometry.color.tex, geometry.print.tex, steps_overview.tex)
    ├── steps/ (step-01.tex ~ step-05.tex)
    ├── render/ (geometry.color.pdf, geometry.print.pdf, geometry.svg, geometry.png, steps_overview.pdf/png)
    └── audit/ (geometry.json, layout.json, compile.log)
```

## 3. 快速运行

```bash
python3 engine/mathgeo_pipeline.py --input-dir input --styles-dir styles --out-dir output
```
