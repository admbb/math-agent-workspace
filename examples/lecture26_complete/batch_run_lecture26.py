#!/usr/bin/env python3
"""
第 26 讲全部 15 道例题批量流水线运行器：
  1. 生成全部 15 题的 construction.json / semantics.json / steps.json
  2. 多进程并行执行 mathgeo_pipeline.run_pipeline()
  3. 汇总五维审计报告 (batch_audit_summary.json)
  4. 合并 15 页分步推导总览手册 (lecture26_all15_steps_overview.pdf)
"""
from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from pypdf import PdfWriter

ENGINE_DIR = Path(__file__).resolve().parent
ROOT = ENGINE_DIR.parent
sys.path.insert(0, str(ENGINE_DIR))

import build_lecture26_specs
import mathgeo_pipeline

PROBLEM_IDS = [
    "ex1-1", "ex1-2",
    "ex2-1", "ex2-2", "ex2-3",
    "ex3-1", "ex3-2",
    "ex4-1", "ex4-2",
    "ex5-1", "ex5-2",
    "ex6-1", "ex6-2", "ex6-3", "ex6-4",
]


def _run_one(pid: str) -> dict:
    in_dir = ROOT / "problems" / pid
    st_dir = ROOT / "styles"
    out_dir = ROOT / "output_batch" / pid
    return mathgeo_pipeline.run_pipeline(in_dir, st_dir, out_dir, quiet=True)


def main() -> None:
    t0 = time.time()
    build_lecture26_specs.main()

    out_root = ROOT / "output_batch"
    out_root.mkdir(parents=True, exist_ok=True)

    results_by_id: dict[str, dict] = {}
    errors: dict[str, str] = {}

    with ProcessPoolExecutor(max_workers=5) as ex:
        futs = {ex.submit(_run_one, pid): pid for pid in PROBLEM_IDS}
        for fut in as_completed(futs):
            pid = futs[fut]
            try:
                res = fut.result()
                results_by_id[pid] = res
                print(
                    f"[OK] {pid:6s} | steps={res['steps']} | math={res['math_ok']}({res['relations_count']}) "
                    f"| ggb={res['ggb_ok']}({res['ggb_elements']}el/{res['ggb_commands']}cmd) "
                    f"| tex={res['compile_ok']} | sem={res['semantic_ok']} | gray={res['grayscale_ok']}",
                    flush=True,
                )
            except Exception as e:
                errors[pid] = repr(e)
                print(f"[ERR] {pid:6s} | {e}", flush=True)

    ordered = [results_by_id[pid] for pid in PROBLEM_IDS if pid in results_by_id]

    # 合并 15 页分步总览 PDF
    merged_pdf = out_root / "lecture26_all15_steps_overview.pdf"
    writer = PdfWriter()
    for pid in PROBLEM_IDS:
        ov = out_root / pid / "render" / "steps_overview.pdf"
        if ov.exists():
            writer.append(str(ov))
    with open(merged_pdf, "wb") as fh:
        writer.write(fh)

    summary = {
        "total_problems": len(PROBLEM_IDS),
        "succeeded": len(ordered),
        "failed": errors,
        "all_math_ok": all(r["math_ok"] for r in ordered) and not errors,
        "all_ggb_ok": all(r["ggb_ok"] for r in ordered) and not errors,
        "all_compile_ok": all(r["compile_ok"] for r in ordered) and not errors,
        "all_semantic_ok": all(r["semantic_ok"] for r in ordered) and not errors,
        "all_grayscale_ok": all(r["grayscale_ok"] for r in ordered) and not errors,
        "elapsed_seconds": round(time.time() - t0, 2),
        "problems": ordered,
    }
    (out_root / "batch_audit_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== BATCH SUMMARY ===")
    print(json.dumps({k: v for k, v in summary.items() if k != "problems"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
