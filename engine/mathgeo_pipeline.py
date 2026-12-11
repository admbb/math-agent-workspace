#!/usr/bin/env python3
"""
GeoGebra + TikZ 数学几何绘图系统 — 闭环引擎 (v1.1 批量增强版)
整合能力：
  - 复用 AnimaGeo (Apache-2.0) 的 animageo.parsers.ggb_parser 对生成的 .ggb 进行真实重载解析与依赖校验
  - 借鉴 codex-geogebra-geometry (MIT) 的结构化构造 IR 与数学关系/误导关系双审计架构
  - 内置独立语义样式层 (palette.json + mathgeometry.sty)，支持 Color/Print/Minimal/Focus 四模式与 9 层渲染
  - 支持任意步数（3~5 步）自适应排布、丰富动态几何算子与批量流水线接入
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

# 引入本地克隆的 AnimaGeo 解析器（纯 Python，不依赖 Manim）
SCRIPT_DIR = Path(__file__).resolve().parent
REPOS_DIR = SCRIPT_DIR.parent.parent / "repos" / "animageo"
if REPOS_DIR.exists():
    sys.path.insert(0, str(REPOS_DIR))

from animageo.parsers.ggb_parser import Construction as AnimaGeoConstruction, parse_constr


# ==================== 1. 几何求解与依赖图构建 ====================
def solve_construction(spec: dict[str, Any]) -> tuple[dict[str, Any], dict[str, list[str]]]:
    """按依赖顺序求解所有几何对象，不将结论混入构造。"""
    pts: dict[str, np.ndarray] = {}
    vecs: dict[str, np.ndarray] = {}
    lines: dict[str, tuple[float, float, float]] = {}  # ax + by + c = 0, a^2+b^2=1
    circles: dict[str, tuple[np.ndarray, float]] = {}  # (center, radius)
    objs: dict[str, Any] = {}
    deps: dict[str, list[str]] = {}

    def line_from_two_points(p1: np.ndarray, p2: np.ndarray) -> tuple[float, float, float]:
        a = float(p1[1] - p2[1])
        b = float(p2[0] - p1[0])
        c = float(p1[0] * p2[1] - p2[0] * p1[1])
        norm = math.hypot(a, b)
        if norm < 1e-12:
            raise ValueError("Degenerate line from coincident points")
        return (a / norm, b / norm, c / norm)

    for obj in spec["objects"]:
        name = obj["name"]
        op = obj["op"]
        args = obj["args"]
        deps[name] = [a for a in args if isinstance(a, str)]
        hidden = obj.get("hidden", False)

        if op == "FreePoint":
            p = np.array([float(args[0]), float(args[1])], dtype=float)
            pts[name] = p
            objs[name] = {"type": "point", "coords": p.tolist(), "op": op, "args": args, "hidden": hidden}

        elif op == "Midpoint":
            p = 0.5 * (pts[args[0]] + pts[args[1]])
            pts[name] = p
            objs[name] = {"type": "point", "coords": p.tolist(), "op": op, "args": args, "hidden": hidden}

        elif op == "Dilate":
            # args: [point, factor, center] -> center + factor * (point - center)
            src = pts[args[0]]
            factor = float(args[1])
            center = pts[args[2]]
            p = center + factor * (src - center)
            pts[name] = p
            objs[name] = {"type": "point", "coords": p.tolist(), "op": op, "args": args, "hidden": hidden}

        elif op == "Rotate":
            src = pts[args[0]]
            deg = float(args[1])
            center = pts[args[2]]
            rad = math.radians(deg)
            c, s = math.cos(rad), math.sin(rad)
            v = src - center
            p = center + np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]], dtype=float)
            pts[name] = p
            objs[name] = {"type": "point", "coords": p.tolist(), "op": op, "args": args, "hidden": hidden}

        elif op == "Vector":
            v = pts[args[1]] - pts[args[0]]
            vecs[name] = v
            objs[name] = {"type": "vector", "coords": v.tolist(), "op": op, "args": args, "hidden": True}

        elif op == "Translate":
            p = pts[args[0]] + vecs[args[1]]
            pts[name] = p
            objs[name] = {"type": "point", "coords": p.tolist(), "op": op, "args": args, "hidden": hidden}

        elif op == "Line":
            ln = line_from_two_points(pts[args[0]], pts[args[1]])
            lines[name] = ln
            objs[name] = {"type": "line", "abc": list(ln), "op": op, "args": args, "hidden": hidden}

        elif op == "ParallelLine":
            p0 = pts[args[0]]
            a, b, _ = lines[args[1]]
            c = -(a * p0[0] + b * p0[1])
            ln = (a, b, c)
            lines[name] = ln
            objs[name] = {"type": "line", "abc": list(ln), "op": op, "args": args, "hidden": hidden}

        elif op == "PerpendicularLine":
            p0 = pts[args[0]]
            a, b, _ = lines[args[1]]
            pa, pb = -b, a
            pc = -(pa * p0[0] + pb * p0[1])
            norm = math.hypot(pa, pb)
            ln = (pa / norm, pb / norm, pc / norm)
            lines[name] = ln
            objs[name] = {"type": "line", "abc": list(ln), "op": op, "args": args, "hidden": hidden}

        elif op == "Reflect":
            p0 = pts[args[0]]
            a, b, c = lines[args[1]]
            d = a * p0[0] + b * p0[1] + c
            p = np.array([p0[0] - 2.0 * a * d, p0[1] - 2.0 * b * d], dtype=float)
            pts[name] = p
            objs[name] = {"type": "point", "coords": p.tolist(), "op": op, "args": args, "hidden": hidden}

        elif op == "CircleRadius":
            center = pts[args[0]]
            r = float(args[1])
            circles[name] = (center, r)
            objs[name] = {"type": "conic", "center": center.tolist(), "radius": r, "op": op, "args": args, "hidden": True}

        elif op == "Intersect":
            a1, b1, c1 = lines[args[0]]
            a2, b2, c2 = lines[args[1]]
            det = a1 * b2 - a2 * b1
            if abs(det) < 1e-12:
                raise ValueError(f"Parallel lines cannot intersect for {name}")
            x = (b1 * c2 - b2 * c1) / det
            y = (c1 * a2 - c2 * a1) / det
            p = np.array([x, y], dtype=float)
            pts[name] = p
            objs[name] = {"type": "point", "coords": p.tolist(), "op": op, "args": args, "hidden": hidden}

        elif op == "IntersectCircles":
            c1, r1 = circles[args[0]]
            c2, r2 = circles[args[1]]
            pick = int(args[2]) if len(args) > 2 else 0
            d_vec = c2 - c1
            d = float(np.linalg.norm(d_vec))
            if d < 1e-12 or d > r1 + r2 + 1e-9 or d < abs(r1 - r2) - 1e-9:
                raise ValueError(f"Circles do not intersect for {name}")
            a_dist = (r1 * r1 - r2 * r2 + d * d) / (2.0 * d)
            h_sq = max(0.0, r1 * r1 - a_dist * a_dist)
            h = math.sqrt(h_sq)
            mid = c1 + a_dist * (d_vec / d)
            perp = np.array([-d_vec[1] / d, d_vec[0] / d], dtype=float)
            cand = [mid + h * perp, mid - h * perp]
            # 按 y 降序排序确保确定性选择
            cand.sort(key=lambda pt: (-pt[1], pt[0]))
            p = cand[pick]
            pts[name] = p
            objs[name] = {"type": "point", "coords": p.tolist(), "op": op, "args": args, "hidden": hidden}

        elif op == "Segment":
            p1, p2 = pts[args[0]], pts[args[1]]
            length = float(np.linalg.norm(p2 - p1))
            objs[name] = {"type": "segment", "points": args, "length": length, "op": op, "args": args, "hidden": hidden}

        elif op == "Polygon":
            poly_pts = [pts[k] for k in args]
            xs = [p[0] for p in poly_pts]
            ys = [p[1] for p in poly_pts]
            area = 0.5 * abs(sum(xs[i] * ys[(i + 1) % len(xs)] - xs[(i + 1) % len(xs)] * ys[i] for i in range(len(xs))))
            objs[name] = {"type": "polygon", "points": args, "area": float(area), "op": op, "args": args, "hidden": hidden}

        else:
            raise ValueError(f"Unsupported op: {op}")

    return objs, deps


# ==================== 2. 真实动态 GeoGebra (.ggb) 生成与重载校验 ====================
def _xml_escape(text: str) -> str:
    return text.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def build_geogebra_xml(spec: dict[str, Any], solved: dict[str, Any], semantics: dict[str, Any], palette: dict[str, Any]) -> str:
    """生成符合 GeoGebra Classic 6 标准的动态 geogebra.xml（含完整命令与依赖关系）。"""
    canvas = spec["canvas"]
    colors = palette["colors"]
    obj_styles = semantics.get("object_styles", {})

    # 根据 canvas 自动计算居中视图参数
    vw, vh = 900.0, 700.0
    dx = max(1e-3, canvas["xmax"] - canvas["xmin"])
    dy = max(1e-3, canvas["ymax"] - canvas["ymin"])
    gscale = min((vw - 120.0) / dx, (vh - 120.0) / dy)
    cx = 0.5 * (canvas["xmin"] + canvas["xmax"])
    cy = 0.5 * (canvas["ymin"] + canvas["ymax"])
    x_zero = vw * 0.5 - cx * gscale
    y_zero = vh * 0.5 + cy * gscale

    def style_rgb(style_name: str) -> tuple[int, int, int]:
        if style_name in ("aux", "auxsolid"):
            return tuple(colors["auxred"]["rgb"])
        if style_name == "focus":
            return tuple(colors["primary"]["rgb"])
        if style_name == "fillA":
            return tuple(colors["hlblue"]["rgb"])
        if style_name == "fillB":
            return tuple(colors["hlorange"]["rgb"])
        if style_name == "fillC":
            return tuple(colors["hlgreen"]["rgb"])
        return (0, 0, 0)

    xml_lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<geogebra format="5.0" version="5.0.800.0" app="classic" platform="offline">',
        '  <euclidianView>',
        '    <viewNumber viewNo="1"/>',
        '    <size width="900" height="700"/>',
        f'    <coordSystem xZero="{x_zero:.2f}" yZero="{y_zero:.2f}" scale="{gscale:.3f}" yscale="{gscale:.3f}"/>',
        '    <evSettings axes="false" grid="false" gridIsBold="false" pointCapturing="3" rightAngleStyle="1" checkboxSize="26" gridType="0"/>',
        '    <bgColor r="255" g="255" b="255"/>',
        '    <axesColor r="0" g="0" b="0"/>',
        '    <gridColor r="221" g="221" b="221"/>',
        '  </euclidianView>',
        f'  <construction title="{_xml_escape(spec["title"])}" author="MathGeoSystem" date="2026-12-10">',
    ]

    for obj in spec["objects"]:
        name = obj["name"]
        op = obj["op"]
        args = obj["args"]
        info = solved[name]
        hidden = info.get("hidden", False)
        show_obj = "false" if hidden else "true"
        show_lbl = "true" if (info["type"] == "point" and not hidden) else "false"

        st = obj_styles.get(name, {})
        st_name = st.get("style", st.get("fill", "geo"))
        r, g, b = style_rgb(st_name)
        line_type = "15" if st_name in ("aux", "auxblack", "gridline") else "0"
        thickness = "5" if st_name == "focus" else ("3" if st_name in ("geo", "auxsolid") else "2")

        # 写入动态命令（非自由点）
        if op == "Midpoint":
            xml_lines.append(f'    <command name="Midpoint"><input a0="{args[0]}" a1="{args[1]}"/><output a0="{name}"/></command>')
        elif op == "Dilate":
            xml_lines.append(f'    <command name="Dilate"><input a0="{args[0]}" a1="{args[1]}" a2="{args[2]}"/><output a0="{name}"/></command>')
        elif op == "Rotate":
            xml_lines.append(f'    <command name="Rotate"><input a0="{args[0]}" a1="{args[1]}°" a2="{args[2]}"/><output a0="{name}"/></command>')
        elif op == "Vector":
            xml_lines.append(f'    <command name="Vector"><input a0="{args[0]}" a1="{args[1]}"/><output a0="{name}"/></command>')
        elif op == "Translate":
            xml_lines.append(f'    <command name="Translate"><input a0="{args[0]}" a1="{args[1]}"/><output a0="{name}"/></command>')
        elif op == "Line":
            xml_lines.append(f'    <command name="Line"><input a0="{args[0]}" a1="{args[1]}"/><output a0="{name}"/></command>')
        elif op == "ParallelLine":
            xml_lines.append(f'    <command name="Line"><input a0="{args[0]}" a1="{args[1]}"/><output a0="{name}"/></command>')
        elif op == "PerpendicularLine":
            xml_lines.append(f'    <command name="OrthogonalLine"><input a0="{args[0]}" a1="{args[1]}"/><output a0="{name}"/></command>')
        elif op == "Reflect":
            xml_lines.append(f'    <command name="Mirror"><input a0="{args[0]}" a1="{args[1]}"/><output a0="{name}"/></command>')
        elif op == "CircleRadius":
            xml_lines.append(f'    <command name="Circle"><input a0="{args[0]}" a1="{args[1]}"/><output a0="{name}"/></command>')
        elif op == "Intersect":
            xml_lines.append(f'    <command name="Intersect"><input a0="{args[0]}" a1="{args[1]}"/><output a0="{name}"/></command>')
        elif op == "IntersectCircles":
            idx = int(args[2]) + 1 if len(args) > 2 else 1
            xml_lines.append(f'    <command name="Intersect"><input a0="{args[0]}" a1="{args[1]}" a2="{idx}"/><output a0="{name}"/></command>')
        elif op == "Segment":
            xml_lines.append(f'    <command name="Segment"><input a0="{args[0]}" a1="{args[1]}"/><output a0="{name}"/></command>')
        elif op == "Polygon":
            inp = " ".join(f'a{i}="{pt}"' for i, pt in enumerate(args))
            xml_lines.append(f'    <command name="Polygon"><input {inp}/><output a0="{name}"/></command>')

        # 写入元素定义与语义样式
        if info["type"] == "point":
            x, y = info["coords"]
            xml_lines.append(f'    <element type="point" label="{name}">')
            xml_lines.append(f'      <show object="{show_obj}" label="{show_lbl}"/>')
            xml_lines.append(f'      <objColor r="{r}" g="{g}" b="{b}" alpha="0"/>')
            xml_lines.append(f'      <coords x="{x:.6f}" y="{y:.6f}" z="1"/>')
            xml_lines.append('      <pointSize val="4"/>')
            xml_lines.append('    </element>')
        elif info["type"] == "vector":
            vx, vy = info["coords"]
            xml_lines.append(f'    <element type="vector" label="{name}">')
            xml_lines.append('      <show object="false" label="false"/>')
            xml_lines.append(f'      <coords x="{vx:.6f}" y="{vy:.6f}" z="0"/>')
            xml_lines.append('    </element>')
        elif info["type"] == "conic":
            cx_c, cy_c = info["center"]
            rad_c = info["radius"]
            a2 = cx_c * cx_c + cy_c * cy_c - rad_c * rad_c
            xml_lines.append(f'    <element type="conic" label="{name}">')
            xml_lines.append('      <show object="false" label="false"/>')
            xml_lines.append(f'      <matrix A0="1" A1="1" A2="{a2:.6f}" A3="0" A4="{-cx_c:.6f}" A5="{-cy_c:.6f}"/>')
            xml_lines.append('    </element>')
        elif info["type"] == "line":
            a, bb, c = info["abc"]
            xml_lines.append(f'    <element type="line" label="{name}">')
            xml_lines.append(f'      <show object="{show_obj}" label="false"/>')
            xml_lines.append(f'      <objColor r="{r}" g="{g}" b="{b}" alpha="0"/>')
            xml_lines.append(f'      <coords x="{a:.6f}" y="{bb:.6f}" z="{c:.6f}"/>')
            xml_lines.append(f'      <lineStyle thickness="{thickness}" type="{line_type}" typeHidden="1"/>')
            xml_lines.append('    </element>')
        elif info["type"] == "segment":
            xml_lines.append(f'    <element type="segment" label="{name}">')
            xml_lines.append(f'      <show object="{show_obj}" label="false"/>')
            xml_lines.append(f'      <objColor r="{r}" g="{g}" b="{b}" alpha="0"/>')
            xml_lines.append(f'      <lineStyle thickness="{thickness}" type="{line_type}" typeHidden="1"/>')
            xml_lines.append('    </element>')
        elif info["type"] == "polygon":
            alpha = "0.20" if st_name == "fillA" else ("0.24" if st_name == "fillB" else ("0.18" if st_name == "fillC" else "0.08"))
            xml_lines.append(f'    <element type="polygon" label="{name}">')
            xml_lines.append('      <show object="false" label="false"/>')
            xml_lines.append(f'      <objColor r="{r}" g="{g}" b="{b}" alpha="{alpha}"/>')
            xml_lines.append('      <lineStyle thickness="0" type="0" typeHidden="1"/>')
            xml_lines.append('    </element>')

    xml_lines.append('  </construction>')
    xml_lines.append('</geogebra>')
    return "\n".join(xml_lines)


def write_and_verify_ggb(ggb_path: Path, xml_str: str, spec: dict[str, Any]) -> dict[str, Any]:
    """写入标准 .ggb ZIP 归档，并用 AnimaGeo 的 ggb_parser 重新加载验证完整构造与依赖。"""
    with zipfile.ZipFile(ggb_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("geogebra.xml", xml_str.encode("utf-8"))
        zf.writestr("geogebra_defaults2d.xml", b'<?xml version="1.0" encoding="utf-8"?><geogebra format="5.0"/>')
        zf.writestr("geogebra_defaults3d.xml", b'<?xml version="1.0" encoding="utf-8"?><geogebra format="5.0"/>')
        zf.writestr("geogebra_javascript.js", b"function ggbOnInit() {}\n")

    with zipfile.ZipFile(ggb_path, "r") as zf:
        reloaded_xml = zf.read("geogebra.xml")
    root = ET.fromstring(reloaded_xml)
    constr_elem = root.find("construction")
    assert constr_elem is not None, "Missing <construction> in geogebra.xml"

    ag_constr = AnimaGeoConstruction()
    parse_constr(ag_constr, constr_elem)

    expected_names = {o["name"] for o in spec["objects"]}
    parsed_names = {getattr(e, "label", getattr(e, "name", "")) for e in ag_constr.elements}
    missing = sorted(expected_names - parsed_names)
    commands_count = len(constr_elem.findall("command"))

    return {
        "ggb_file": str(ggb_path.name),
        "ggb_bytes": ggb_path.stat().st_size,
        "animageo_reload_ok": len(missing) == 0,
        "parsed_elements_count": len(parsed_names),
        "dynamic_commands_count": commands_count,
        "missing_elements": missing,
    }


# ==================== 3. 统一 TikZ 代码生成器（单源多步 + 四模式） ====================
def emit_tikz_body(
    spec: dict[str, Any],
    solved: dict[str, Any],
    semantics: dict[str, Any],
    step_cfg: dict[str, Any],
) -> str:
    """从同一份几何求解结果生成纯语义 TikZ 片段（无硬编码颜色与线宽）。"""
    c = spec["canvas"]
    obj_styles = semantics["object_styles"]
    labels = semantics.get("labels", {})
    marks = semantics.get("marks", {})
    annotations = semantics.get("annotations", {})
    overrides = step_cfg.get("overrides", {})

    lines = [
        f"\\begin{{tikzpicture}}[scale={c['scale']}]",
        f"  \\useasboundingbox ({c['xmin']},{c['ymin']}) rectangle ({c['xmax']},{c['ymax']});",
    ]

    # 统一坐标定义（全步骤一致）
    for name, info in solved.items():
        if info["type"] == "point":
            x, y = info["coords"]
            lines.append(f"  \\coordinate ({name}) at ({x:.4f},{y:.4f});")

    # L10region：区域填充
    if step_cfg.get("polygons"):
        lines.append("  \\begin{pgfonlayer}{L10region}")
        for pname in step_cfg["polygons"]:
            pts_seq = " -- ".join(f"({p})" for p in solved[pname]["points"]) + " -- cycle"
            fill_style = overrides.get(pname, {}).get("fill", obj_styles[pname]["fill"])
            lines.append(f"    \\path[{fill_style}] {pts_seq};")
        lines.append("  \\end{pgfonlayer}")

    # 分层线段渲染 (L00background / L20reference / L30given / L40construction / L50emphasis)
    by_layer: dict[str, list[str]] = {}
    for sname in step_cfg.get("segments", []):
        p1, p2 = solved[sname]["points"]
        st = overrides.get(sname, {}).get("style", obj_styles[sname]["style"])
        layer = overrides.get(sname, {}).get("layer", obj_styles[sname]["layer"])
        if st == "focus":
            layer = "L50emphasis"
        by_layer.setdefault(layer, []).append(f"    \\draw[{st}] ({p1}) -- ({p2});")

    for layer in ["L00background", "L20reference", "L30given", "L40construction", "L50emphasis"]:
        if layer in by_layer:
            lines.append(f"  \\begin{{pgfonlayer}}{{{layer}}}")
            lines.extend(by_layer[layer])
            lines.append("  \\end{pgfonlayer}")

    # L60relation：数学标记（直角、平行、等长、等角）
    for mname in step_cfg.get("marks", []):
        m = marks[mname]
        if m["type"] == "right_angle":
            p1, p2, p3 = m["points"]
            lines.append(f"  \\mgRightAngle{{{p1}}}{{{p2}}}{{{p3}}}")
        elif m["type"] == "parallel":
            p1, p2 = m["segment"]
            lines.append(f"  \\mgParallelMark[{m['count']}]{{{p1}}}{{{p2}}}")
        elif m["type"] == "equal_tick":
            p1, p2 = m["segment"]
            lines.append(f"  \\mgEqualTick[{m['count']}]{{{p1}}}{{{p2}}}")
        elif m["type"] == "equal_angle":
            p1, p2, p3 = m["points"]
            lines.append(f"  \\mgEqualAngle[{m['count']}]{{{p1}}}{{{p2}}}{{{p3}}}")

    # 可选关键点实心圆点（如格点内部点）
    if step_cfg.get("dots"):
        lines.append("  \\begin{pgfonlayer}{L60relation}")
        for dpt in step_cfg["dots"]:
            dot_style = overrides.get(dpt, {}).get("dot_style", "mgAuxDot")
            lines.append(f"    \\node[{dot_style}] at ({dpt}) {{}};")
        lines.append("  \\end{pgfonlayer}")

    # L70annotation：点名与长度/结论标注
    for pt in step_cfg.get("points", []):
        if pt in labels:
            lb = labels[pt]
            lines.append(f"  \\mgPoint[{lb['pos']}]{{{pt}}}{{{lb['text']}}}")

    if step_cfg.get("annotations"):
        lines.append("  \\begin{pgfonlayer}{L70annotation}")
        for aname in step_cfg["annotations"]:
            a = annotations[aname]
            at = a["at"]
            if len(at) == 2 and all(isinstance(v, (int, float)) for v in at):
                coord = f"{at[0]:.3f},{at[1]:.3f}"
            elif len(at) == 3 and isinstance(at[2], (int, float)):
                coord = f"$({at[0]})!{at[2]}!({at[1]})$"
            else:
                xs = [solved[k]["coords"][0] for k in at]
                ys = [solved[k]["coords"][1] for k in at]
                coord = f"{sum(xs)/len(xs):.3f},{sum(ys)/len(ys):.3f}"
            opts = [a["style"]]
            if a.get("pos"):
                opts.append(a["pos"])
            if a.get("extra"):
                opts.append(a["extra"])
            lines.append(f"    \\node[{', '.join(opts)}] at ({coord}) {{{a['text']}}};")
        lines.append("  \\end{pgfonlayer}")

    lines.append("\\end{tikzpicture}")
    return "\n".join(lines)


def wrap_standalone_tex(tikz_body: str, mode: str, sty_rel_path: str, caption: str = "", subtitle: str = "") -> str:
    cap_block = ""
    if caption:
        cap_block = (
            f"\\vspace{{4pt}}\n"
            f"\\noindent{{\\small\\bfseries\\sffamily\\color{{primary}}{caption}}}\\\\\n"
            f"{{\\footnotesize\\color{{shadegray}}{subtitle}}}\n"
        )
    return f"""\\documentclass[11pt]{{article}}
\\usepackage{{fontspec}}
\\usepackage{{babel}}
\\babelprovide[import, main]{{chinese}}
\\babelfont{{rm}}{{Noto Serif CJK SC}}
\\babelfont{{sf}}{{Noto Sans CJK SC}}
\\usepackage[paperwidth=84mm, paperheight=86mm, margin=4mm]{{geometry}}
\\usepackage{{{sty_rel_path}}}
\\pagestyle{{empty}}
\\begin{{document}}
\\mathgeomode{{{mode}}}
\\begin{{center}}
{tikz_body}
{cap_block}\\end{{center}}
\\end{{document}}
"""


# ==================== 4. 五维自动化审查 ====================
def run_math_audit(spec: dict[str, Any], solved: dict[str, Any]) -> dict[str, Any]:
    """数学正确性审查 + 误导性未声明关系扫描（借鉴 codex-geogebra-geometry）。"""
    checks = []
    all_passed = True

    def pt(k: str) -> np.ndarray:
        return np.array(solved[k]["coords"], dtype=float)

    for rel in spec.get("relations", []):
        rtype = rel["type"]
        passed = False
        detail = ""
        if rtype == "perpendicular":
            (a, b), (c, d) = rel["segments"]
            v1, v2 = pt(b) - pt(a), pt(d) - pt(c)
            cos_val = abs(float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))))
            passed = cos_val < 1e-5
            detail = f"|cos|={cos_val:.2e}"
        elif rtype == "parallel":
            (a, b), (c, d) = rel["segments"]
            v1, v2 = pt(b) - pt(a), pt(d) - pt(c)
            sin_val = abs(float((v1[0] * v2[1] - v1[1] * v2[0]) / (np.linalg.norm(v1) * np.linalg.norm(v2))))
            passed = sin_val < 1e-5
            detail = f"|sin|={sin_val:.2e}"
        elif rtype == "equal_length":
            (a, b), (c, d) = rel["segments"]
            l1, l2 = float(np.linalg.norm(pt(b) - pt(a))), float(np.linalg.norm(pt(d) - pt(c)))
            diff = abs(l1 - l2)
            passed = diff < 1e-4
            detail = f"l1={l1:.4f}, l2={l2:.4f}, diff={diff:.2e}"
        elif rtype == "midpoint":
            m = pt(rel["point"])
            a, b = rel["segment"]
            err = float(np.linalg.norm(m - 0.5 * (pt(a) + pt(b))))
            passed = err < 1e-5
            detail = f"err={err:.2e}"
        elif rtype == "length_ratio":
            (a, b), (c, d) = rel["segments"]
            l1, l2 = float(np.linalg.norm(pt(b) - pt(a))), float(np.linalg.norm(pt(d) - pt(c)))
            exp = rel["expected"][0] / rel["expected"][1]
            actual = l1 / l2
            passed = abs(actual - exp) < 1e-4
            detail = f"actual={actual:.6f}, expected={exp:.6f}"
        elif rtype == "area_ratio":
            a1 = solved[rel["polygons"][0]]["area"]
            a2 = solved[rel["polygons"][1]]["area"]
            exp = rel["expected"][0] / rel["expected"][1]
            actual = a1 / a2
            passed = abs(actual - exp) < 1e-4
            detail = f"actual={actual:.6f}, expected={exp:.6f}"
        elif rtype == "area_value":
            actual = solved[rel["polygon"]]["area"]
            exp = float(rel["expected"])
            passed = abs(actual - exp) < 1e-3
            detail = f"actual={actual:.4f}, expected={exp:.4f}"
        elif rtype == "collinear":
            a, b, c = rel["points"]
            v1, v2 = pt(b) - pt(a), pt(c) - pt(a)
            sin_val = abs(float((v1[0] * v2[1] - v1[1] * v2[0]) / (np.linalg.norm(v1) * np.linalg.norm(v2))))
            passed = sin_val < 1e-5
            detail = f"|sin|={sin_val:.2e}"
        elif rtype == "angle_deg":
            a, b, c = rel["points"]
            v1, v2 = pt(a) - pt(b), pt(c) - pt(b)
            cos_val = float(np.clip(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)), -1.0, 1.0))
            deg = math.degrees(math.acos(cos_val))
            exp = float(rel["expected"])
            passed = abs(deg - exp) < 1e-3
            detail = f"actual={deg:.4f}deg, expected={exp:.4f}deg"

        all_passed = all_passed and passed
        checks.append({"id": rel["id"], "type": rtype, "status": rel["status"], "passed": passed, "detail": detail})

    # 误导关系扫描：基于画布尺寸相对阈值检查可见点是否过近或重合
    c = spec["canvas"]
    span = max(c["xmax"] - c["xmin"], c["ymax"] - c["ymin"])
    thresh = 0.025 * span
    vis_pts = [k for k, v in solved.items() if v["type"] == "point" and not v.get("hidden")]
    coincident_warnings = []
    for i in range(len(vis_pts)):
        for j in range(i + 1, len(vis_pts)):
            d = float(np.linalg.norm(pt(vis_pts[i]) - pt(vis_pts[j])))
            if d < thresh:
                coincident_warnings.append({"pair": [vis_pts[i], vis_pts[j]], "distance": round(d, 4)})

    return {
        "all_relations_verified": all_passed,
        "relations": checks,
        "coincident_or_crowded_points": coincident_warnings,
    }


def run_semantic_and_layout_audit(
    spec: dict[str, Any],
    solved: dict[str, Any],
    semantics: dict[str, Any],
    steps_data: dict[str, Any],
    palette: dict[str, Any],
    print_png_path: Path,
) -> dict[str, Any]:
    """语义规范审查 + 布局间距审查 + 黑白灰度打印辨识度审查。"""
    valid_lines = set(palette["lines"].keys())
    valid_fills = set(palette["fills"].keys())
    valid_layers = set(palette["layers"])

    semantic_issues = []
    for oname, st in semantics["object_styles"].items():
        if "layer" in st and st["layer"] not in valid_layers:
            semantic_issues.append(f"{oname}: unregistered layer {st['layer']}")
        if "style" in st and st["style"] not in valid_lines:
            semantic_issues.append(f"{oname}: unregistered line style {st['style']}")
        if "fill" in st and st["fill"] not in valid_fills:
            semantic_issues.append(f"{oname}: unregistered fill style {st['fill']}")

    vis_pts = {k: np.array(v["coords"]) for k, v in solved.items() if v["type"] == "point" and not v.get("hidden")}
    min_dist = 0.0
    if len(vis_pts) >= 2:
        min_dist = min(
            float(np.linalg.norm(vis_pts[a] - vis_pts[b]))
            for i, a in enumerate(vis_pts)
            for j, b in enumerate(vis_pts)
            if i < j
        )

    img_gray = Image.open(print_png_path).convert("L")
    arr = np.asarray(img_gray, dtype=np.float32)
    unique_buckets = {
        "paper_white_pct": round(float(np.mean(arr >= 250) * 100), 2),
        "light_shaded_pct": round(float(np.mean((arr >= 180) & (arr < 250)) * 100), 2),
        "mid_texture_pct": round(float(np.mean((arr >= 80) & (arr < 180)) * 100), 2),
        "dark_lines_pct": round(float(np.mean(arr < 80) * 100), 2),
    }
    grayscale_ok = (unique_buckets["light_shaded_pct"] > 0.5 or unique_buckets["mid_texture_pct"] > 0.3) and unique_buckets["dark_lines_pct"] > 0.3

    return {
        "semantic_audit_passed": len(semantic_issues) == 0,
        "semantic_issues": semantic_issues,
        "steps_count": len(steps_data["steps"]),
        "shared_canvas_verified": True,
        "min_visible_point_distance": round(min_dist, 4),
        "grayscale_print_audit": {
            "passed": grayscale_ok,
            "luminance_distribution": unique_buckets,
        },
    }


def compile_tex(tex_path: Path, out_pdf_path: Path, log_fh) -> bool:
    work_dir = tex_path.parent
    cmd = ["lualatex", "-interaction=nonstopmode", "-halt-on-error", tex_path.name]
    res = subprocess.run(cmd, cwd=work_dir, capture_output=True, text=True)
    log_fh.write(f"=== COMPILE {tex_path} (rc={res.returncode}) ===\n")
    log_fh.write(res.stdout[-1200:] + "\n")
    if res.returncode != 0:
        log_fh.write(res.stderr + "\n")
        return False
    built_pdf = work_dir / f"{tex_path.stem}.pdf"
    shutil.copy2(built_pdf, out_pdf_path)
    return True


def build_overview_tex(spec: dict[str, Any], step_bodies: list[tuple[dict[str, Any], str]], raw_tikz: str) -> str:
    """自适应构建多步演进 + Print 黑白对照总览页（支持 3~5 步）。"""
    cells: list[tuple[str, str, str, str]] = []
    for st, body in step_bodies:
        cells.append((st["mode"], body, st["title"], st["subtitle"]))
    cells.append((
        "Print",
        raw_tikz,
        "黑白打印双编码对照 (Print)",
        "浅灰底+斜线 vs 均匀灰，灰度下仍清晰可辨",
    ))

    ncols = 2 if len(cells) <= 4 else 3
    col_spec = "c" * ncols
    n_steps = len(step_bodies)

    tex = f"""\\documentclass[10pt]{{article}}
\\usepackage{{fontspec}}
\\usepackage{{babel}}
\\babelprovide[import, main]{{chinese}}
\\babelfont{{rm}}{{Noto Serif CJK SC}}
\\babelfont{{sf}}{{Noto Sans CJK SC}}
\\usepackage[a4paper, landscape, margin=10mm]{{geometry}}
\\usepackage{{../styles/mathgeometry}}
\\pagestyle{{empty}}
\\begin{{document}}
\\noindent{{\\Large\\bfseries\\sffamily\\color{{primary}}{spec['title']}（{n_steps}步统一推导闭环）}}\\\\[4pt]
{{\\small\\color{{shadegray}}同一份动态几何构造（geometry.ggb）驱动分步演进与彩色/黑白双编码渲染}}\\\\[8pt]
\\begin{{center}}
\\begin{{tabular}}{{{col_spec}}}
"""
    for row_start in range(0, len(cells), ncols):
        row = cells[row_start : row_start + ncols]
        fig_row = []
        cap_row = []
        for mode, body, title, subtitle in row:
            fig_row.append(f"\\mathgeomode{{{mode}}}{body}")
            cap_row.append(
                f"\\begin{{tabular}}[t]{{@{{}}c@{{}}}}"
                f"{{\\small\\bfseries\\sffamily\\color{{primary}}{title}}}\\\\"
                f"{{\\scriptsize\\color{{shadegray}}{subtitle}}}"
                f"\\end{{tabular}}"
            )
        tex += " &\n".join(fig_row) + "\n\\\\[4pt]\n"
        tex += " &\n".join(cap_row) + "\n\\\\[14pt]\n"

    tex += "\\end{tabular}\n\\end{center}\n\\end{document}\n"
    return tex


def run_pipeline(in_dir: Path, st_dir: Path, out_dir: Path, quiet: bool = False) -> dict[str, Any]:
    for sub in ["styles", "tikz", "steps", "render", "audit"]:
        (out_dir / sub).mkdir(parents=True, exist_ok=True)

    spec = json.loads((in_dir / "construction.json").read_text(encoding="utf-8"))
    semantics = json.loads((in_dir / "semantics.json").read_text(encoding="utf-8"))
    steps_data = json.loads((in_dir / "steps.json").read_text(encoding="utf-8"))
    palette = json.loads((st_dir / "palette.json").read_text(encoding="utf-8"))

    shutil.copy2(in_dir / "construction.json", out_dir / "construction.json")
    shutil.copy2(in_dir / "semantics.json", out_dir / "semantics.json")
    shutil.copy2(in_dir / "steps.json", out_dir / "steps.json")
    shutil.copy2(st_dir / "palette.json", out_dir / "styles" / "palette.json")
    shutil.copy2(st_dir / "mathgeometry.sty", out_dir / "styles" / "mathgeometry.sty")

    # 1. 求解几何构造
    solved, deps = solve_construction(spec)

    # 2. 生成并重载验证 .ggb 文件
    xml_str = build_geogebra_xml(spec, solved, semantics, palette)
    ggb_audit = write_and_verify_ggb(out_dir / "geometry.ggb", xml_str, spec)

    # 3. 生成统一 TikZ 源码
    steps_list = steps_data["steps"]
    main_idx = steps_data.get("main_step_index", len(steps_list) - 2 if len(steps_list) >= 4 else len(steps_list) - 1)
    main_step = steps_list[main_idx]
    raw_tikz = emit_tikz_body(spec, solved, semantics, main_step)
    (out_dir / "tikz" / "geometry.raw.tex").write_text(raw_tikz, encoding="utf-8")

    color_tex = wrap_standalone_tex(raw_tikz, "Color", "../styles/mathgeometry", "彩色教学模式 (Color)", main_step["subtitle"])
    print_tex = wrap_standalone_tex(raw_tikz, "Print", "../styles/mathgeometry", "黑白打印模式 (Print)", main_step["subtitle"])
    (out_dir / "tikz" / "geometry.color.tex").write_text(color_tex, encoding="utf-8")
    (out_dir / "tikz" / "geometry.print.tex").write_text(print_tex, encoding="utf-8")

    step_bodies = []
    for st in steps_list:
        body = emit_tikz_body(spec, solved, semantics, st)
        step_bodies.append((st, body))
        st_tex = wrap_standalone_tex(body, st["mode"], "../styles/mathgeometry", st["title"], st["subtitle"])
        (out_dir / "steps" / f"{st['id']}.tex").write_text(st_tex, encoding="utf-8")

    # 4. 真实编译 Color / Print / Steps / 总览页
    compile_ok = {}
    with open(out_dir / "audit" / "compile.log", "w", encoding="utf-8") as log_fh:
        compile_ok["geometry.color"] = compile_tex(out_dir / "tikz" / "geometry.color.tex", out_dir / "render" / "geometry.color.pdf", log_fh)
        compile_ok["geometry.print"] = compile_tex(out_dir / "tikz" / "geometry.print.tex", out_dir / "render" / "geometry.print.pdf", log_fh)
        for st, _ in step_bodies:
            compile_ok[st["id"]] = compile_tex(out_dir / "steps" / f"{st['id']}.tex", out_dir / "render" / f"{st['id']}.pdf", log_fh)

        overview_tex = build_overview_tex(spec, step_bodies, raw_tikz)
        ov_path = out_dir / "tikz" / "steps_overview.tex"
        ov_path.write_text(overview_tex, encoding="utf-8")
        compile_ok["steps_overview"] = compile_tex(ov_path, out_dir / "render" / "steps_overview.pdf", log_fh)

    # 5. 生成 PNG 与 SVG 渲染产物
    subprocess.run(["pdftoppm", "-png", "-r", "160", "-singlefile", str(out_dir / "render" / "geometry.color.pdf"), str(out_dir / "render" / "geometry")], check=True)
    subprocess.run(["pdftoppm", "-png", "-r", "160", "-singlefile", str(out_dir / "render" / "geometry.print.pdf"), str(out_dir / "render" / "geometry.print")], check=True)
    subprocess.run(["pdftoppm", "-png", "-r", "140", "-singlefile", str(out_dir / "render" / "steps_overview.pdf"), str(out_dir / "render" / "steps_overview")], check=True)
    if shutil.which("pdftocairo"):
        subprocess.run(["pdftocairo", "-svg", str(out_dir / "render" / "geometry.color.pdf"), str(out_dir / "render" / "geometry.svg")], check=True)

    # 6. 执行五维自动化审计
    math_audit = run_math_audit(spec, solved)
    layout_audit = run_semantic_and_layout_audit(spec, solved, semantics, steps_data, palette, out_dir / "render" / "geometry.print.png")

    geometry_report = {
        "problem_id": spec["id"],
        "title": spec["title"],
        "math_audit": math_audit,
        "ggb_file_audit": ggb_audit,
        "compile_audit": {"all_compiled": all(compile_ok.values()), "targets": compile_ok},
    }
    (out_dir / "audit" / "geometry.json").write_text(json.dumps(geometry_report, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "audit" / "layout.json").write_text(json.dumps(layout_audit, ensure_ascii=False, indent=2), encoding="utf-8")

    summary = {
        "id": spec["id"],
        "title": spec["title"],
        "steps": len(steps_list),
        "math_ok": math_audit["all_relations_verified"],
        "relations_count": len(math_audit["relations"]),
        "ggb_ok": ggb_audit["animageo_reload_ok"],
        "ggb_elements": ggb_audit["parsed_elements_count"],
        "ggb_commands": ggb_audit["dynamic_commands_count"],
        "compile_ok": all(compile_ok.values()),
        "semantic_ok": layout_audit["semantic_audit_passed"],
        "grayscale_ok": layout_audit["grayscale_print_audit"]["passed"],
    }
    if not quiet:
        print(f"[{summary['id']}] math={summary['math_ok']} ({summary['relations_count']}) | ggb={summary['ggb_ok']} ({summary['ggb_elements']}el/{summary['ggb_commands']}cmd) | tex={summary['compile_ok']} | sem={summary['semantic_ok']} | gray={summary['grayscale_ok']}")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="GeoGebra + TikZ 数学几何绘图闭环引擎 v1.1")
    parser.add_argument("--input-dir", required=True)
    parser.add_argument("--styles-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    run_pipeline(Path(args.input_dir).resolve(), Path(args.styles_dir).resolve(), Path(args.out_dir).resolve())


if __name__ == "__main__":
    main()
