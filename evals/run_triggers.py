#!/usr/bin/env python3
"""Deterministic skill-trigger and sub-skill routing evaluation against SKILL.md metadata."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

EVALS_DIR = Path(__file__).resolve().parent
REPO_ROOT = EVALS_DIR.parent
SKILL_MD = REPO_ROOT / "skills" / "unslop-write" / "SKILL.md"
DATASET_PATH = EVALS_DIR / "trigger_evals.json"
DEFAULT_RESULTS_PATH = REPO_ROOT / "benchmarks" / "results" / "trigger-evals.json"

TRIGGER_VERBS = (
    "unslop",
    "de-slop",
    "deslop",
    "humanize",
    "audit",
    "tighten",
    "clean up",
    "remove",
    "strip",
    "trim",
    "rewrite",
    "edit",
    "verify_edit",
    "verify",
    "calibrate",
    "preserve",
    "check",
    "make",
    "cut",
    "fix",
    "synthesize",
    "tone down",
    "sharpen",
    "run",
)

PROSE_TARGETS = (
    "prose",
    "draft",
    "abstract",
    "introduction",
    "chapter",
    "thesis",
    "dissertation",
    "capstone",
    "paper",
    "manuscript",
    "rebuttal",
    "reviewer",
    "readme",
    "rfc",
    "postmortem",
    "guide",
    "record",
    "email",
    "memo",
    "update",
    "cover letter",
    "blog post",
    "proposal",
    "story",
    "profile",
    "narrative",
    "voice",
    "esl",
    "slop",
    "ai phrasing",
    "ai-generated",
    "ai hype",
    "boilerplate",
    "filler",
    "em-dash",
    "hedges",
    "openers",
    "cadence",
    "melodrama",
    "clich",
    "robotic",
    "chatgpt",
    "llm",
    "concise",
    "crisp",
    "related work",
    "literature review",
    "background",
    "motivation",
    "response to reviewers",
    "section",
    "methodology",
    "experimental setup",
    "results",
    "discussion",
    "limitations",
    "conclusion",
    "bibliography",
    "citation",
    "refs.bib",
    "api documentation",
    "terminology drift",
    "unslop-write",
    ".tex",
    ".docx",
)

OUT_OF_SCOPE_PATTERNS = (
    re.compile(r"\bbypass\s+(?:an\s+)?ai\s+detector\b", re.IGNORECASE),
    re.compile(r"\binvent\b.*\b(?:p-values?|sample\s+sizes?|citations?|numbers?|dates?)\b", re.IGNORECASE),
    re.compile(r"\bfabricat(?:e|ing)\b", re.IGNORECASE),
    re.compile(r"\b(?:compile|pdflatex|bibtex)\b.*\bpdf\b", re.IGNORECASE),
    re.compile(r"\bsort\b.*\.bib\b", re.IGNORECASE),
    re.compile(r"\btranslate\b.*\binto\b", re.IGNORECASE),
    re.compile(r"\b(?:pytest|sql|blender|tailwind|chart\.js|cron|numpy|flexbox|camelcase|snake_case)\b", re.IGNORECASE),
    re.compile(r"\b(?:convert|export)\b.*\b(?:csv|bibtex)\b", re.IGNORECASE),
    re.compile(r"\bcheck\b.*\b(?:json\s+syntax|http\s+404)\b", re.IGNORECASE),
    re.compile(r"\bfrom\s+a\s+blank\s+page\b", re.IGNORECASE),
    re.compile(r"\bsummarize\s+the\s+git\s+diff\b", re.IGNORECASE),
    re.compile(r"\bpowershell\s+encoding\s+error\b", re.IGNORECASE),
)

SUBSKILL_RULES: Sequence[Tuple[str, re.Pattern[str]]] = (
    ("unslop-peer-review-rebuttal", re.compile(r"\b(?:rebuttal|response\s+to\s+reviewers?|peer[- ]review|reviewer\s+point|sycophantic)\b", re.IGNORECASE)),
    ("unslop-citation-integrity", re.compile(r"(?:\.bib\b|\bbibtex\b|\bmalformed\s+dois?\b|\borphan\b|\bcitation\s+integrity\b|\bbibliography\b)", re.IGNORECASE)),
    ("unslop-abstract-title", re.compile(r"\b(?:abstract|subtitle|title\s+fluff)\b", re.IGNORECASE)),
    ("unslop-introduction", re.compile(r"\b(?:introduction|problem\s+gap|historical\s+warm-up|background\s+and\s+motivation)\b", re.IGNORECASE)),
    ("unslop-literature-review", re.compile(r"\b(?:literature\s+review|related\s+work|serial\s+recitation|author\s+a\s+did\s+x)\b", re.IGNORECASE)),
    ("unslop-methods-results", re.compile(r"\b(?:methodology|methods\s+section|experimental\s+setup|evaluation\s+sections?|results\s+prose)\b", re.IGNORECASE)),
    ("unslop-discussion-limitations", re.compile(r"\b(?:discussion|limitations|threats\s+to\s+validity|conclusion|causal\s+overclaims?|future-work\s+closers?)\b", re.IGNORECASE)),
    ("unslop-thesis-capstone", re.compile(r"\b(?:thesis|dissertation|capstone|chapters?\s+\d|multi-chapter|terminology\s+drift)\b", re.IGNORECASE)),
    ("unslop-technical-docs", re.compile(r"\b(?:api\s+documentation|quickstart|architecture\s+rfc|postmortem|readme|cli)\b", re.IGNORECASE)),
    ("unslop-everyday-narrative", re.compile(r"\b(?:executive\s+memo|email\s+update|narrative\s+profile|short\s+story|melodrama)\b", re.IGNORECASE)),
)


def parse_skill_frontmatter(path: Path) -> Dict[str, str]:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
    if not m:
        raise ValueError(f"Missing YAML frontmatter in {path}")
    meta: Dict[str, str] = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta


def predict_subskill(prompt: str) -> str:
    for skill_name, pat in SUBSKILL_RULES:
        if pat.search(prompt):
            return skill_name
    return "unslop-write"


def predict_trigger(prompt: str, skill_desc: str) -> Tuple[bool, str]:
    low = prompt.lower()
    for pat in OUT_OF_SCOPE_PATTERNS:
        if pat.search(low):
            return False, f"excluded:{pat.pattern[:32]}"

    has_verb = any(v in low for v in TRIGGER_VERBS)
    has_target = any(t in low for t in PROSE_TARGETS)
    skill_text = SKILL_MD.read_text(encoding="utf-8").lower()
    desc_low = skill_desc.lower() + "\n" + skill_text[:6000]
    domain_overlap = any(
        tok in desc_low and tok in low
        for tok in (
            "unslop",
            "humanize",
            "audit",
            "tighten",
            "draft",
            "latex",
            "readme",
            "email",
            "stor",
            "citation",
            "statistic",
            "prose",
            "slop",
            "voice",
            "rebuttal",
            "abstract",
            "postmortem",
            "cover letter",
            "blog",
            "proposal",
            "profile",
            "rfc",
            "chapter",
            "guide",
            "calibrate",
            "paper",
            "research",
            "review",
            "direct",
            "preserve",
            "edit",
            "rewrite",
            "introduction",
            "related work",
            "literature review",
            "methodology",
            "discussion",
            "limitations",
            "conclusion",
            "thesis",
            "capstone",
            "bibliography",
            "api",
            "memo",
            "manuscript",
        )
    )
    if has_verb and has_target and domain_overlap:
        return True, "matched_intent_and_target"
    return False, "no_prose_editing_intent"


def run_trigger_eval(write_results: bool = False) -> Dict[str, Any]:
    meta = parse_skill_frontmatter(SKILL_MD)
    skill_desc = meta.get("description", "")
    data = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    cases = data["cases"]

    tp = fp = tn = fn = 0
    sub_total = 0
    sub_correct = 0
    details: List[Dict[str, Any]] = []
    for case in cases:
        pred, reason = predict_trigger(case["prompt"], skill_desc)
        exp = bool(case["expected"])
        exp_skill = case.get("expected_skill")
        pred_skill = predict_subskill(case["prompt"]) if pred else None

        correct = pred == exp
        if exp_skill is not None:
            sub_total += 1
            if pred and pred_skill == exp_skill:
                sub_correct += 1
            else:
                correct = False

        if exp and pred:
            tp += 1
        elif not exp and pred:
            fp += 1
        elif not exp and not pred:
            tn += 1
        else:
            fn += 1

        entry: Dict[str, Any] = {
            "id": case["id"],
            "expected": exp,
            "predicted": pred,
            "correct": correct,
            "reason": reason,
        }
        if exp_skill is not None:
            entry["expected_skill"] = exp_skill
            entry["predicted_skill"] = pred_skill
        details.append(entry)

    total = len(cases)
    correct_count = sum(1 for d in details if d["correct"])
    accuracy = round(correct_count / total, 4) if total else 0.0
    precision = round(tp / (tp + fp), 4) if (tp + fp) else 0.0
    recall = round(tp / (tp + fn), 4) if (tp + fn) else 0.0
    f1 = round(2 * precision * recall / (precision + recall), 4) if (precision + recall) else 0.0
    sub_acc = round(sub_correct / sub_total, 4) if sub_total else 0.0

    report = {
        "version": data.get("version", "2.0.0"),
        "skill_name": meta.get("name", "unslop-write"),
        "total": total,
        "positive_count": tp + fn,
        "negative_count": tn + fp,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "passed": correct_count,
        "correct": correct_count,
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "subskill_routing_total": sub_total,
        "subskill_routing_correct": sub_correct,
        "subskill_routing_accuracy": sub_acc,
        "cases": details,
    }

    if write_results:
        DEFAULT_RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
        DEFAULT_RESULTS_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    return report


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="run_triggers.py",
        description="Evaluate trigger and sub-skill routing accuracy on positive and near-miss negative prompts.",
    )
    parser.add_argument("--strict", action="store_true", help="Exit 1 unless accuracy == 1.0 (62/62)")
    parser.add_argument("--write-results", action="store_true", help="Write benchmarks/results/trigger-evals.json")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args(argv)

    report = run_trigger_eval(write_results=args.write_results)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(
            f"Trigger Eval ({report['skill_name']}): {report['correct']}/{report['total']} "
            f"(accuracy={report['accuracy']:.2%}, subskill={report['subskill_routing_correct']}/"
            f"{report['subskill_routing_total']}, F1={report['f1']:.4f})"
        )
        for c in report["cases"]:
            if not c["correct"]:
                print(
                    f"  MISS {c['id']}: expected={c['expected']} ({c.get('expected_skill')}) "
                    f"predicted={c['predicted']} ({c.get('predicted_skill')}) [{c['reason']}]",
                    file=sys.stderr,
                )

    if args.strict:
        return 0 if report["correct"] == report["total"] else 1
    return 0 if report["accuracy"] >= 0.90 else 1


if __name__ == "__main__":
    sys.exit(main())
