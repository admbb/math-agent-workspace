#!/usr/bin/env python3
"""
一键发布打包脚本：输出 <title>_教师解析版.pdf、<title>_学生讲义版.pdf 与纯净可复现工程压缩包。
用法示例：
  python3 engine/package_release.py --lecture-dir work/lecture27 --lecture-name lecture27 --title "第27讲_专题名称" --out-dir release_out
"""
import argparse
import shutil
import zipfile
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
SKIP_EXTS = {".aux", ".out", ".toc", ".fls", ".fdb_latexmk", ".synctex.gz"}
SKIP_DIRS = {"previews", "__pycache__"}


def main():
    parser = argparse.ArgumentParser(description="Package final Student/Teacher PDFs and reproducible project ZIP.")
    parser.add_argument("--lecture-dir", required=True, help="Path to compiled lecture directory")
    parser.add_argument("--lecture-name", required=True, help="Jobname prefix used in audit_build.py")
    parser.add_argument("--title", required=True, help="Output file title prefix, e.g. 第27讲_专题名称")
    parser.add_argument("--out-dir", default="release_out", help="Output directory for deliverables")
    args = parser.parse_args()

    lec_dir = Path(args.lecture_dir).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    st_pdf = lec_dir / "pdf" / f"{args.lecture_name}_student.pdf"
    te_pdf = lec_dir / "pdf" / f"{args.lecture_name}_teacher.pdf"
    assert st_pdf.exists(), f"Missing {st_pdf}"
    assert te_pdf.exists(), f"Missing {te_pdf}"

    shutil.copy2(te_pdf, out_dir / f"{args.title}_教师解析版.pdf")
    shutil.copy2(st_pdf, out_dir / f"{args.title}_学生讲义版.pdf")

    zip_path = out_dir / f"{args.title}_完整工程.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        # 1. Include tex_core/ and engine/
        for folder in ("tex_core", "engine"):
            base = WORKSPACE_ROOT / folder
            for p in sorted(base.rglob("*")):
                if p.is_file() and not any(part in SKIP_DIRS for part in p.parts):
                    zf.write(p, Path("math-project") / p.relative_to(WORKSPACE_ROOT))
        # 2. Include lecture_dir cleanly
        for p in sorted(lec_dir.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(lec_dir)
            if any(part in SKIP_DIRS for part in rel.parts) or p.suffix in SKIP_EXTS:
                continue
            if rel.parts[:1] == ("source",) and p.suffix in {".pdf", ".log"}:
                continue
            zf.write(p, Path("math-project") / args.lecture_name / rel)

    print("Release created:")
    print(" -", out_dir / f"{args.title}_教师解析版.pdf")
    print(" -", out_dir / f"{args.title}_学生讲义版.pdf")
    print(" -", zip_path, f"({zip_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
