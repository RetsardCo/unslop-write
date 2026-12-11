#!/usr/bin/env python3
"""Offline performance microbenchmark for audit.py across document sizes and formats."""

from __future__ import annotations

import argparse
import io
import json
import os
import statistics
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

PERF_DIR = Path(__file__).resolve().parent
REPO_ROOT = PERF_DIR.parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "unslop-write" / "scripts"
DEFAULT_OUT = REPO_ROOT / "benchmarks" / "results" / "perf.json"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit  # noqa: E402

SAMPLE_MD_PARAGRAPHS = [
    (
        "Adaptive compression reduces link jitter across 48 edge sensors when symbol "
        "histograms update every 200 ms. In controlled rack tests, packet drops fell "
        "from 4.2% to 1.1% (p < 0.01, n = 48). Moreover, operators can inspect per-node "
        "queues via `queue-stat --json` without restarting the daemon."
    ),
    (
        "Field deployments often expose clock skew under thermal load. Rather than "
        "polling GPS every second, the daemon tracks drift with an exponential filter "
        "and logs anomalies after 15 consecutive samples. Short checks catch buffer "
        "pressure early."
    ),
]

SAMPLE_TEX_PARAGRAPHS = [
    (
        "Adaptive quantization encoders bound symbol variation across 48 edge nodes "
        "\\cite{smith2024}. Using Shannon entropy $H(X) = -\\sum p(x)\\log_2 p(x)$, "
        "packet overhead dropped by 12.4\\% ($p < 0.01$, 95\\% CI 7.1--11.7~kbps)."
    ),
    (
        "Thermal drift across outdoor enclosures raises bit error rates during midday "
        "peaks. Calibration tables stored in flash memory correct offset bias within "
        "18~ms of wake-up without reallocating DMA buffers."
    ),
]


def _build_text(paragraphs: Sequence[str], target_words: int) -> str:
    chunks: List[str] = []
    words = 0
    idx = 0
    while words < target_words:
        p = paragraphs[idx % len(paragraphs)]
        chunks.append(p)
        words += len(p.split())
        idx += 1
    return "\n\n".join(chunks) + "\n"


def _write_minimal_docx(path: Path, text: str) -> None:
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    body_xml = "".join(
        f"<w:p><w:r><w:t>{_xml_escape(p)}</w:t></w:r></w:p>" for p in paras
    )
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body_xml}</w:body></w:document>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("word/document.xml", doc_xml)
    path.write_bytes(buf.getvalue())


def _xml_escape(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def run_benchmark(iterations: int = 15, warmup: int = 3) -> Dict[str, Any]:
    sizes = (500, 2000, 10000)
    formats = (".md", ".tex", ".docx")
    rows: List[Dict[str, Any]] = []

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for fmt in formats:
            for target_words in sizes:
                if fmt == ".tex":
                    content = _build_text(SAMPLE_TEX_PARAGRAPHS, target_words)
                    mode = "research"
                else:
                    content = _build_text(SAMPLE_MD_PARAGRAPHS, target_words)
                    mode = "technical" if fmt == ".md" else "research"

                file_path = tmp_dir / f"bench_{target_words}{fmt}"
                if fmt == ".docx":
                    _write_minimal_docx(file_path, content)
                else:
                    file_path.write_text(content, encoding="utf-8")

                for _ in range(warmup):
                    raw_text, ext = audit.read_input_file(str(file_path))
                    audit.audit_text(raw_text, mode=mode, source=str(file_path), ext=ext)

                timings_ms: List[float] = []
                actual_words = 0
                for _ in range(iterations):
                    t0 = time.perf_counter()
                    raw_text, ext = audit.read_input_file(str(file_path))
                    res = audit.audit_text(raw_text, mode=mode, source=str(file_path), ext=ext)
                    dt_ms = (time.perf_counter() - t0) * 1000.0
                    timings_ms.append(dt_ms)
                    actual_words = int(res["words"])

                timings_sorted = sorted(timings_ms)
                median_ms = round(statistics.median(timings_sorted), 3)
                p95_idx = min(len(timings_sorted) - 1, max(0, int(0.95 * len(timings_sorted)) - 1))
                p95_ms = round(timings_sorted[p95_idx], 3)
                words_per_sec = round(actual_words / (median_ms / 1000.0), 1) if median_ms > 0 else 0.0

                rows.append(
                    {
                        "format": fmt,
                        "target_words": target_words,
                        "actual_words": actual_words,
                        "iterations": iterations,
                        "median_ms": median_ms,
                        "p95_ms": p95_ms,
                        "words_per_sec": words_per_sec,
                    }
                )

    return {
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "platform": sys.platform,
        "iterations_per_cell": iterations,
        "cells": rows,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="benchmarks/perf/run.py",
        description="Run offline performance microbenchmark across .md, .tex, and .docx documents.",
    )
    parser.add_argument("--iterations", type=int, default=15, help="Timed iterations per cell (default: 15)")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Output JSON path")
    parser.add_argument("--json", action="store_true", help="Print JSON to stdout")
    args = parser.parse_args(argv)

    report = run_benchmark(iterations=args.iterations)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("| Format | Target Words | Actual Words | Median (ms) | p95 (ms) | Words/sec |")
        print("| --- | ---: | ---: | ---: | ---: | ---: |")
        for r in report["cells"]:
            print(
                f"| `{r['format']}` | {r['target_words']} | {r['actual_words']} | "
                f"{r['median_ms']:.2f} | {r['p95_ms']:.2f} | {r['words_per_sec']:.0f} |"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
