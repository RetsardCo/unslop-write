#!/usr/bin/env python3
"""Tier 4 benchmark runner for section_audit.py and bib_check.py across 60 cases."""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

ROUTER_DIR = Path(__file__).resolve().parent
REPO_ROOT = ROUTER_DIR.parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "unslop-write" / "scripts"
SECTION_SCRIPT = SCRIPTS_DIR / "section_audit.py"
BIB_SCRIPT = SCRIPTS_DIR / "bib_check.py"
DATASET_PATH = ROUTER_DIR / "dataset.json"
DEFAULT_OUT = REPO_ROOT / "benchmarks" / "results" / "section-router.json"


def wilson_ci(successes: int, total: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if total <= 0:
        return (0.0, 0.0)
    p = successes / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    margin = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)) / denom
    return (round(max(0.0, center - margin), 4), round(min(1.0, center + margin), 4))


def _run_json(cmd: List[str]) -> Tuple[int, Dict[str, Any]]:
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if not proc.stdout.strip():
        raise RuntimeError(f"No stdout from {' '.join(cmd)}: {proc.stderr.strip()}")
    return proc.returncode, json.loads(proc.stdout)


def _extract_check_ids(section_report: Dict[str, Any]) -> List[str]:
    found: set[str] = set()
    # Collect section-specific checks across per-section and document-level arrays
    for key in ("section_findings", "cross_section_findings", "terminology_findings", "findings"):
        for item in section_report.get(key, []) or []:
            rid = item.get("rule_id")
            if rid:
                found.add(rid)
    for sec in section_report.get("sections", []) or []:
        for key in ("section_findings", "structural_findings", "checks", "findings"):
            for item in sec.get(key, []) or []:
                rid = item.get("rule_id") if isinstance(item, dict) else str(item)
                if rid:
                    found.add(rid)
    # Keep only the 10 section-specific structural/terminology check IDs
    known_checks = {
        "abstract-word-budget",
        "abstract-framing-opener",
        "intro-historical-warmup",
        "intro-missing-gap",
        "lit-serial-recitation",
        "methods-textbook-padding",
        "discussion-generic-future-work",
        "discussion-causal-overclaim",
        "rebuttal-sycophancy",
        "terminology-drift",
    }
    return sorted(found & known_checks)


def evaluate_suite(dataset_path: Path = DATASET_PATH) -> Dict[str, Any]:
    data = json.loads(dataset_path.read_text(encoding="utf-8"))
    sec_cases = data["section_cases"]
    bib_cases = data["bib_cases"]

    routing_correct = 0
    routing_total = 0
    tp = fp = tn = fn = 0
    sec_errors: List[Dict[str, Any]] = []

    bib_correct = 0
    bib_errors: List[Dict[str, Any]] = []

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)

        for c in sec_cases:
            doc_path = tmp_dir / f"{c['id']}{c['ext']}"
            doc_path.write_text(c["doc_text"], encoding="utf-8")
            cmd = [sys.executable, str(SECTION_SCRIPT), str(doc_path), "--json", "--strict-sections"]
            if len(c.get("expected_all_roles", [])) >= 2:
                cmd.append("--check-terminology")
            rc, report = _run_json(cmd)

            sections = report.get("sections", [])
            # Routing evaluation
            routing_total += 1
            if "expected_all_roles" in c:
                got_roles = [[s.get("role"), s.get("subskill")] for s in sections]
                if got_roles == c["expected_all_roles"]:
                    routing_correct += 1
                else:
                    sec_errors.append({
                        "id": c["id"],
                        "type": "routing",
                        "expected": c["expected_all_roles"],
                        "got": got_roles,
                    })
            else:
                if sections and sections[0].get("role") == c["expected_role"] and sections[0].get("subskill") == c["expected_subskill"]:
                    routing_correct += 1
                else:
                    got = [sections[0].get("role"), sections[0].get("subskill")] if sections else None
                    sec_errors.append({
                        "id": c["id"],
                        "type": "routing",
                        "expected": [c["expected_role"], c["expected_subskill"]],
                        "got": got,
                    })

            # Section-check evaluation
            got_checks = _extract_check_ids(report)
            exp_checks = sorted(c["expected_checks"])
            if c["is_positive_check"]:
                if all(ec in got_checks for ec in exp_checks) and rc == 1:
                    tp += 1
                else:
                    fn += 1
                    sec_errors.append({
                        "id": c["id"],
                        "type": "section_check_fn",
                        "expected": exp_checks,
                        "got": got_checks,
                        "rc": rc,
                    })
            else:
                if not got_checks and rc == 0:
                    tn += 1
                else:
                    fp += 1
                    sec_errors.append({
                        "id": c["id"],
                        "type": "section_check_fp",
                        "expected": [],
                        "got": got_checks,
                        "rc": rc,
                    })

        for b in bib_cases:
            tex_path = tmp_dir / f"{b['id']}.tex"
            bib_path = tmp_dir / f"{b['id']}.bib"
            tex_path.write_text(b["tex"], encoding="utf-8")
            bib_path.write_text(b["bib"], encoding="utf-8")
            cmd = [sys.executable, str(BIB_SCRIPT), str(tex_path), "--bib", str(bib_path), "--json"]
            if b.get("strict_orphans"):
                cmd.append("--strict-orphans")
            rc, report = _run_json(cmd)

            issues_ok = all(bool(report.get(k)) for k in b["expected_issues"])
            if rc == b["expected_exit"] and issues_ok:
                bib_correct += 1
            else:
                bib_errors.append({
                    "id": b["id"],
                    "expected_exit": b["expected_exit"],
                    "got_exit": rc,
                    "expected_issues": b["expected_issues"],
                    "report_keys": {k: report.get(k) for k in b["expected_issues"]},
                })

    routing_acc = round(routing_correct / routing_total, 4) if routing_total else 0.0
    pos_total = tp + fn
    neg_total = tn + fp
    recall = round(tp / pos_total, 4) if pos_total else 0.0
    precision = round(tp / (tp + fp), 4) if (tp + fp) else 0.0
    f1 = round((2 * precision * recall) / (precision + recall), 4) if (precision + recall) else 0.0
    far = round(fp / neg_total, 4) if neg_total else 0.0
    bib_total = len(bib_cases)
    bib_acc = round(bib_correct / bib_total, 4) if bib_total else 0.0

    return {
        "version": data.get("version", "2.0.0"),
        "total_cases": routing_total + bib_total,
        "section_cases": routing_total,
        "bib_cases": bib_total,
        "routing_accuracy": routing_acc,
        "routing_correct": routing_correct,
        "routing_ci_95": list(wilson_ci(routing_correct, routing_total)),
        "section_check_confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "section_check_recall": recall,
        "section_check_recall_ci_95": list(wilson_ci(tp, pos_total)),
        "section_check_precision": precision,
        "section_check_precision_ci_95": list(wilson_ci(tp, tp + fp)),
        "section_check_f1": f1,
        "section_check_far": far,
        "section_check_far_ci_95": list(wilson_ci(fp, neg_total)),
        "bib_check_correct": bib_correct,
        "bib_check_accuracy": bib_acc,
        "bib_check_ci_95": list(wilson_ci(bib_correct, bib_total)),
        "errors": sec_errors + bib_errors,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="benchmarks/section_router/run.py",
        description="Run Tier 4 section-router and bib-check benchmark across 60 cases.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit 1 unless routing_accuracy >= 0.95, section_check_f1 >= 0.95, and bib_check_accuracy == 1.0",
    )
    parser.add_argument("--write-results", action="store_true", help="Write benchmarks/results/section-router.json")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args(argv)

    report = evaluate_suite()
    if args.write_results:
        DEFAULT_OUT.parent.mkdir(parents=True, exist_ok=True)
        DEFAULT_OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        cm = report["section_check_confusion_matrix"]
        print(
            f"Section Router (n={report['total_cases']}: {report['section_cases']} sections, {report['bib_cases']} bib pairs)"
        )
        print(
            f"  Routing: {report['routing_correct']}/{report['section_cases']} ({report['routing_accuracy']:.2%}) "
            f"CI {report['routing_ci_95']}"
        )
        print(
            f"  Section Checks: TP={cm['tp']} FP={cm['fp']} TN={cm['tn']} FN={cm['fn']} | "
            f"Recall={report['section_check_recall']:.4f}, Precision={report['section_check_precision']:.4f}, "
            f"F1={report['section_check_f1']:.4f}, FAR={report['section_check_far']:.4f}"
        )
        print(
            f"  Bib Check: {report['bib_check_correct']}/{report['bib_cases']} ({report['bib_check_accuracy']:.2%}) "
            f"CI {report['bib_check_ci_95']}"
        )
        for err in report["errors"][:10]:
            print(f"  ERROR {err}", file=sys.stderr)

    if args.strict:
        ok = (
            report["routing_accuracy"] >= 0.95
            and report["section_check_f1"] >= 0.95
            and report["bib_check_accuracy"] == 1.0
        )
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
