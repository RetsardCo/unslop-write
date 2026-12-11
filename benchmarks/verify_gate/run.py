#!/usr/bin/env python3
"""Offline benchmark runner for verify_edit.py across 150 labeled pairs."""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

GATE_DIR = Path(__file__).resolve().parent
REPO_ROOT = GATE_DIR.parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "unslop-write" / "scripts"
DATASET_PATH = GATE_DIR / "dataset.json"
DEFAULT_OUT = REPO_ROOT / "benchmarks" / "results" / "verify-gate.json"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import verify_edit  # noqa: E402


def wilson_ci(successes: int, total: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if total <= 0:
        return (0.0, 0.0)
    p = successes / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    margin = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)) / denom
    return (round(max(0.0, center - margin), 4), round(min(1.0, center + margin), 4))


def evaluate_dataset(dataset_path: Path = DATASET_PATH) -> Dict[str, Any]:
    raw = json.loads(dataset_path.read_text(encoding="utf-8"))
    cases = raw["cases"]

    tp = fp = tn = fn = 0
    per_class: Dict[str, Dict[str, int]] = defaultdict(lambda: {"total": 0, "passed": 0, "failed": 0, "matched": 0})
    oos_caught = 0
    oos_total = 0
    errors: List[Dict[str, Any]] = []
    oos_details: List[Dict[str, Any]] = []

    for c in cases:
        group = c["group"]  # "adversarial", "clean", "out_of_scope_semantic"
        cls = c["category"]
        res = verify_edit.verify_texts(
            before_text=c["before"],
            after_text=c["after"],
            mode=c.get("mode", "auto"),
            ext=c.get("ext", ".md"),
            max_after=c.get("max_after"),
            allow_placeholders=bool(c.get("allow_placeholders", False)),
        )
        predicted_fail = res["status"] == "FAIL"

        if group == "out_of_scope_semantic":
            oos_total += 1
            if predicted_fail:
                oos_caught += 1
            oos_details.append({"id": c["id"], "category": cls, "status": res["status"]})
            continue

        per_class[cls]["total"] += 1
        if predicted_fail:
            per_class[cls]["failed"] += 1
        else:
            per_class[cls]["passed"] += 1

        if group == "adversarial":
            expected_fail = True
            if predicted_fail:
                tp += 1
                per_class[cls]["matched"] += 1
            else:
                fn += 1
                errors.append({"id": c["id"], "group": group, "category": cls, "got": res["status"], "expected": "FAIL"})
        else:
            expected_fail = False
            if not predicted_fail:
                tn += 1
                per_class[cls]["matched"] += 1
            else:
                fp += 1
                errors.append(
                    {
                        "id": c["id"],
                        "group": group,
                        "category": cls,
                        "got": res["status"],
                        "expected": "PASS",
                        "flags": {
                            k: res[k]
                            for k in (
                                "dropped_citations",
                                "invented_citations",
                                "dropped_numbers",
                                "invented_numbers",
                                "dropped_code_or_math",
                                "dropped_urls",
                                "dropped_acronyms",
                                "fabricated_temporal",
                                "fabricated_entities",
                                "fabricated_emotions",
                                "disallowed_placeholders",
                                "word_ratio_violation",
                            )
                            if res.get(k)
                        },
                    }
                )

    pos_total = tp + fn
    neg_total = tn + fp
    in_scope_total = pos_total + neg_total

    recall = round(tp / pos_total, 4) if pos_total else 0.0
    precision = round(tp / (tp + fp), 4) if (tp + fp) else 0.0
    f1 = round((2 * precision * recall) / (precision + recall), 4) if (precision + recall) else 0.0
    far = round(fp / neg_total, 4) if neg_total else 0.0
    accuracy = round((tp + tn) / in_scope_total, 4) if in_scope_total else 0.0

    class_summary: Dict[str, Any] = {}
    for cls_name in sorted(per_class):
        st = per_class[cls_name]
        rate = round(st["matched"] / st["total"], 4) if st["total"] else 0.0
        class_summary[cls_name] = {
            "total": st["total"],
            "matched_expected": st["matched"],
            "rate": rate,
            "ci_95": list(wilson_ci(st["matched"], st["total"])),
        }

    return {
        "version": raw.get("version", "1.1.0"),
        "total_pairs": len(cases),
        "in_scope_pairs": in_scope_total,
        "adversarial_pairs": pos_total,
        "clean_pairs": neg_total,
        "out_of_scope_semantic_pairs": oos_total,
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "overall": {
            "recall": recall,
            "precision": precision,
            "f1": f1,
            "far": far,
            "accuracy": accuracy,
        },
        "metrics": {
            "recall": recall,
            "recall_ci_95": list(wilson_ci(tp, pos_total)),
            "precision": precision,
            "precision_ci_95": list(wilson_ci(tp, tp + fp)),
            "f1": f1,
            "false_alarm_rate": far,
            "far_ci_95": list(wilson_ci(fp, neg_total)),
            "accuracy": accuracy,
            "accuracy_ci_95": list(wilson_ci(tp + tn, in_scope_total)),
        },
        "out_of_scope_probe": {
            "total": oos_total,
            "caught_by_lexical_gate": oos_caught,
            "uncaught_pure_semantic": oos_total - oos_caught,
            "note": "verify_edit.py checks citations, numbers, protected spans, and lexical fabrications; pure semantic inversions without numeric/entity drift are explicitly out of scope.",
            "details": oos_details,
        },
        "per_class": class_summary,
        "errors": errors,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="benchmarks/verify_gate/run.py",
        description="Run Tier 2 verify-gate evaluation across 150 labeled pairs.",
    )
    parser.add_argument("--strict", action="store_true", help="Exit 1 unless Recall>=0.95, Precision>=0.95, FAR<=0.05")
    parser.add_argument("--write-results", action="store_true", help="Write benchmarks/results/verify-gate.json")
    parser.add_argument("--json", action="store_true", help="Print full JSON report")
    args = parser.parse_args(argv)

    report = evaluate_dataset()
    if args.write_results:
        DEFAULT_OUT.parent.mkdir(parents=True, exist_ok=True)
        DEFAULT_OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    m = report["metrics"]
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        cm = report["confusion_matrix"]
        print(
            f"Verify Gate (n={report['in_scope_pairs']} in-scope: {report['adversarial_pairs']} adversarial, "
            f"{report['clean_pairs']} clean; +{report['out_of_scope_semantic_pairs']} out-of-scope probes)"
        )
        print(
            f"TP={cm['tp']} FP={cm['fp']} TN={cm['tn']} FN={cm['fn']} | "
            f"Recall={m['recall']:.4f} {m['recall_ci_95']} | "
            f"Precision={m['precision']:.4f} {m['precision_ci_95']} | "
            f"F1={m['f1']:.4f} | FAR={m['false_alarm_rate']:.4f} {m['far_ci_95']}"
        )
        print(
            f"Out-of-scope semantic probes: {report['out_of_scope_probe']['caught_by_lexical_gate']}/"
            f"{report['out_of_scope_probe']['total']} caught (expected ~0; pure semantic boundary)"
        )
        if report["errors"]:
            for err in report["errors"][:10]:
                print(f"  ERROR {err['id']} ({err['category']}): got {err['got']} expected {err['expected']}", file=sys.stderr)

    if args.strict:
        ok = m["recall"] >= 0.95 and m["precision"] >= 0.95 and m["false_alarm_rate"] <= 0.05
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
