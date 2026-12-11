#!/usr/bin/env python3
"""
通用双版（学生讲义版 / 教师解析版）LuaLaTeX 编译、自动化审计与 PNG 预览渲染脚本。
用法示例：
  python3 engine/audit_build.py --lecture-dir examples/lecture26_complete --name lecture26
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from PIL import Image
import numpy as np

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
CLASSES_DIR = WORKSPACE_ROOT / "tex_core" / "classes"
STYLES_DIR = WORKSPACE_ROOT / "tex_core" / "styles"


def run_lualatex(src_dir: Path, pdf_dir: Path, audit_dir: Path, prev_dir: Path, tex_name: str, jobname: str) -> dict:
    env = os.environ.copy()
    env["TEXINPUTS"] = f"{CLASSES_DIR}:{STYLES_DIR}:"
    cmd = [
        "lualatex",
        "-interaction=nonstopmode",
        "-halt-on-error",
        f"-jobname={jobname}",
        tex_name,
    ]
    logs = []
    for p in (1, 2):
        res = subprocess.run(cmd, cwd=src_dir, env=env, capture_output=True, text=True)
        logs.append(f"=== {jobname} pass {p} (rc={res.returncode}) ===\n" + res.stdout + res.stderr)
        if res.returncode != 0:
            (audit_dir / f"{jobname}_fail.log").write_text("\n".join(logs), encoding="utf-8")
            tail = "\n".join((res.stdout + res.stderr).splitlines()[-45:])
            print(f"[ERROR] {jobname} pass {p} failed:\n{tail}")
            return {"ok": False, "rc": res.returncode, "log": "\n".join(logs)}

    pdf_src = src_dir / f"{jobname}.pdf"
    pdf_dst = pdf_dir / f"{jobname}.pdf"
    shutil.copy2(pdf_src, pdf_dst)

    pass2_log = logs[-1]
    overfull_h = re.findall(r"Overfull \\hbox.*", pass2_log)
    overfull_v = re.findall(r"Overfull \\vbox.*", pass2_log)
    undef_ref = re.findall(r"LaTeX Warning: Reference .* undefined", pass2_log)
    missing_char = re.findall(r"Missing character:.*", pass2_log)
    unused_opt = re.findall(r"LaTeX Warning: Unused global option.*", pass2_log)

    fonts_res = subprocess.run(["pdffonts", str(pdf_dst)], capture_output=True, text=True)
    font_lines = [ln for ln in fonts_res.stdout.splitlines()[2:] if ln.strip()]
    all_embedded = True
    for ln in font_lines:
        parts = ln.split()
        if "no" in parts[-5:-2]:
            all_embedded = False

    out_prefix = prev_dir / jobname
    for old in prev_dir.glob(f"{jobname}-*.png"):
        old.unlink()
    subprocess.run(["pdftoppm", "-png", "-r", "140", str(pdf_dst), str(out_prefix)], check=True)
    pngs = sorted(prev_dir.glob(f"{jobname}-*.png"))

    max_chroma = 0.0
    for png in pngs:
        arr = np.asarray(Image.open(png).convert("RGB"), dtype=np.float32)
        chroma = float(np.max(np.max(arr, axis=2) - np.min(arr, axis=2)))
        if chroma > max_chroma:
            max_chroma = chroma

    return {
        "ok": True,
        "rc": 0,
        "pdf": str(pdf_dst),
        "pages": len(pngs),
        "overfull_hbox_count": len(overfull_h),
        "overfull_hbox_samples": overfull_h[:5],
        "overfull_vbox_count": len(overfull_v),
        "undefined_refs": len(undef_ref),
        "missing_chars": len(missing_char),
        "unused_options": len(unused_opt),
        "fonts_count": len(font_lines),
        "all_fonts_embedded": all_embedded,
        "max_rgb_chroma": round(max_chroma, 1),
        "log": "\n".join(logs),
    }


def main():
    parser = argparse.ArgumentParser(description="Compile & audit Student/Teacher math lecture PDFs.")
    parser.add_argument("--lecture-dir", required=True, help="Path to lecture directory containing source/")
    parser.add_argument("--name", default="lecture", help="Base jobname prefix (e.g. lecture26)")
    args = parser.parse_args()

    lec_dir = Path(args.lecture_dir).resolve()
    src_dir = lec_dir / "source"
    pdf_dir = lec_dir / "pdf"
    audit_dir = lec_dir / "audit"
    prev_dir = lec_dir / "previews"
    for d in (pdf_dir, audit_dir, prev_dir):
        d.mkdir(parents=True, exist_ok=True)

    st = run_lualatex(src_dir, pdf_dir, audit_dir, prev_dir, "student.tex", f"{args.name}_student")
    te = run_lualatex(src_dir, pdf_dir, audit_dir, prev_dir, "teacher.tex", f"{args.name}_teacher")

    compile_log = st.get("log", "") + "\n\n" + te.get("log", "")
    (audit_dir / "compile.log").write_text(compile_log, encoding="utf-8")

    report = {
        "student": {k: v for k, v in st.items() if k != "log"},
        "teacher": {k: v for k, v in te.items() if k != "log"},
    }
    (audit_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not (st.get("ok") and te.get("ok")):
        sys.exit(1)


if __name__ == "__main__":
    main()
