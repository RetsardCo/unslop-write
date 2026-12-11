#!/usr/bin/env python3
"""Offline benchmark runner for unslop-write audit and edit verification."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

EVALS_DIR = Path(__file__).resolve().parent
REPO_ROOT = EVALS_DIR.parent
FIXTURES_DIR = EVALS_DIR / "fixtures"
SCRIPTS_DIR = REPO_ROOT / "skills" / "unslop-write" / "scripts"
AUDIT_SCRIPT = SCRIPTS_DIR / "audit.py"
VERIFY_SCRIPT = SCRIPTS_DIR / "verify_edit.py"


@dataclass(frozen=True)
class EvalCase:
    case_id: str
    mode: str
    kind: str  # "positive", "control", or "negative"
    before_file: str
    after_file: str


CASES: Sequence[EvalCase] = (
    EvalCase(
        case_id="research_abstract",
        mode="research",
        kind="positive",
        before_file="research_abstract_before.tex",
        after_file="research_abstract_after.tex",
    ),
    EvalCase(
        case_id="capstone_intro",
        mode="research",
        kind="positive",
        before_file="capstone_intro_before.md",
        after_file="capstone_intro_after.md",
    ),
    EvalCase(
        case_id="technical_readme",
        mode="technical",
        kind="positive",
        before_file="technical_readme_before.md",
        after_file="technical_readme_after.md",
    ),
    EvalCase(
        case_id="everyday_update",
        mode="everyday",
        kind="positive",
        before_file="everyday_update_before.txt",
        after_file="everyday_update_after.txt",
    ),
    EvalCase(
        case_id="clean_human_control",
        mode="research",
        kind="control",
        before_file="clean_human_control.md",
        after_file="clean_human_control.md",
    ),
    EvalCase(
        case_id="fabricated_negative",
        mode="research",
        kind="negative",
        before_file="fabricated_negative_before.tex",
        after_file="fabricated_negative_after.tex",
    ),
)


def _run_json_cli(cmd: List[str]) -> Tuple[int, Dict[str, Any]]:
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if not proc.stdout.strip():
        raise RuntimeError(f"Command produced no stdout ({' '.join(cmd)}): {proc.stderr.strip()}")
    return proc.returncode, json.loads(proc.stdout)


def evaluate_case(case: EvalCase, strict: bool) -> Dict[str, Any]:
    before_path = FIXTURES_DIR / case.before_file
    after_path = FIXTURES_DIR / case.after_file

    before_rc, before_audit = _run_json_cli(
        [sys.executable, str(AUDIT_SCRIPT), str(before_path), "--mode", case.mode, "--json"]
    )
    after_rc, after_audit = _run_json_cli(
        [sys.executable, str(AUDIT_SCRIPT), str(after_path), "--mode", case.mode, "--max", "5", "--json"]
    )
    verify_rc, verify_res = _run_json_cli(
        [
            sys.executable,
            str(VERIFY_SCRIPT),
            str(before_path),
            str(after_path),
            "--mode",
            case.mode,
            "--max-after",
            "5",
            "--json",
        ]
    )

    failures: List[str] = []
    if before_rc not in (0, 1):
        failures.append(f"before audit error exit={before_rc}")

    before_idx = float(before_audit["slop_index"])
    after_idx = float(after_audit["slop_index"])
    fab_count = (
        len(verify_res["fabricated_temporal"])
        + len(verify_res["fabricated_entities"])
        + len(verify_res["fabricated_emotions"])
    )

    if case.kind == "positive":
        if verify_rc != 0 or verify_res["status"] != "PASS":
            failures.append(f"expected PASS (exit 0), got {verify_res['status']} (exit {verify_rc})")
        if after_idx >= 5.0 or after_rc != 0:
            failures.append(f"after_index={after_idx:.2f} not < 5.0 (audit exit {after_rc})")
        if strict and before_idx <= after_idx:
            failures.append(f"strict: before_index {before_idx:.2f} <= after_index {after_idx:.2f}")
        if strict and (
            verify_res["dropped_citations"]
            or verify_res["invented_citations"]
            or verify_res["dropped_numbers"]
            or verify_res["invented_numbers"]
            or verify_res["dropped_code_or_math"]
            or verify_res["dropped_urls"]
            or verify_res["dropped_acronyms"]
            or fab_count > 0
        ):
            failures.append("strict: non-zero integrity or fabrication flags on positive pair")
        expected = "PASS"
        detail = (
            f"cites_drop={len(verify_res['dropped_citations'])}, "
            f"stats_drop={len(verify_res['dropped_numbers'])}, "
            f"fab={fab_count}"
        )
    elif case.kind == "control":
        if after_idx >= 5.0 or after_rc != 0:
            failures.append(f"control slop_index={after_idx:.2f} not < 5.0 (audit exit {after_rc})")
        if verify_rc != 0 or verify_res["status"] != "PASS":
            failures.append(f"control self-verify expected PASS, got {verify_res['status']} (exit {verify_rc})")
        expected = "PASS (<5.0)"
        detail = f"control_index={after_idx:.2f}, fab={fab_count}"
    else:
        if verify_rc != 1 or verify_res["status"] != "FAIL":
            failures.append(f"expected FAIL (exit 1), got {verify_res['status']} (exit {verify_rc})")
        if strict:
            if not verify_res["dropped_citations"]:
                failures.append("strict: missed dropped citation")
            if not verify_res["invented_numbers"]:
                failures.append("strict: missed invented number")
            if not verify_res["fabricated_temporal"]:
                failures.append("strict: missed fabricated temporal phrase")
        expected = "FAIL (guard)"
        caught: List[str] = []
        if verify_res["dropped_citations"]:
            caught.append(f"dropped {','.join(verify_res['dropped_citations'])}")
        if verify_res["invented_numbers"]:
            caught.append(f"invented {','.join(verify_res['invented_numbers'])}")
        if verify_res["fabricated_temporal"]:
            caught.append(f"temporal {','.join(verify_res['fabricated_temporal'])}")
        detail = "; ".join(caught) if caught else "no flags"

    return {
        "case_id": case.case_id,
        "mode": case.mode,
        "kind": case.kind,
        "before_index": before_idx,
        "after_index": after_idx,
        "reduction_pct": float(verify_res["reduction_pct"]),
        "verify_status": verify_res["status"],
        "verify_exit": verify_rc,
        "expected": expected,
        "detail": detail,
        "ok": len(failures) == 0,
        "failures": failures,
    }


def format_markdown_table(rows: Sequence[Dict[str, Any]]) -> str:
    lines = [
        "| Case | Mode | Before Slop | After Slop | Reduction | Verify Gate | Expected | Outcome | Notes |",
        "| --- | --- | ---: | ---: | ---: | --- | --- | --- | --- |",
    ]
    for r in rows:
        outcome = "OK" if r["ok"] else "ERROR"
        lines.append(
            f"| `{r['case_id']}` | `{r['mode']}` | {r['before_index']:.2f} | {r['after_index']:.2f} | "
            f"{r['reduction_pct']:.1f}% | `{r['verify_status']}` (exit {r['verify_exit']}) | "
            f"`{r['expected']}` | **{outcome}** | {r['detail']} |"
        )
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="run_eval.py",
        description="Run offline evaluation suite across all 6 fixture cases.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Enforce strict invariants (slop reduction, zero integrity drift, exact negative catches).",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON report instead of Markdown table")
    args = parser.parse_args(argv)

    rows = [evaluate_case(case, strict=args.strict) for case in CASES]
    all_ok = all(r["ok"] for r in rows)

    if args.json:
        print(json.dumps({"strict": args.strict, "passed": all_ok, "cases": rows}, indent=2))
    else:
        print(format_markdown_table(rows))
        passed_count = sum(1 for r in rows if r["ok"])
        print()
        print(
            f"Summary: {passed_count}/{len(rows)} evaluation cases met expectations "
            f"(strict={str(args.strict).lower()})."
        )
        for r in rows:
            if not r["ok"]:
                print(f"FAIL {r['case_id']}: {'; '.join(r['failures'])}", file=sys.stderr)

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
