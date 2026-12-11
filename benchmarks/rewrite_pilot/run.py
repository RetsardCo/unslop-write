#!/usr/bin/env python3
"""Opt-in scaffold for dual-order blind A/B rewrite evaluation via `claude -p`.

This script is NOT run in CI and requires an external authenticated CLI (`claude`)
only when invoked with `--execute`. By default it validates the local prompt-pair
configuration in `--dry-run` mode with zero network calls.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

PILOT_DIR = Path(__file__).resolve().parent
REPO_ROOT = PILOT_DIR.parent.parent
FIXTURES_DIR = REPO_ROOT / "evals" / "fixtures"

PILOT_PAIRS = (
    ("research_abstract", "research", "research_abstract_before.tex", "research_abstract_after.tex"),
    ("capstone_intro", "research", "capstone_intro_before.md", "capstone_intro_after.md"),
    ("technical_readme", "technical", "technical_readme_before.md", "technical_readme_after.md"),
    ("everyday_update", "everyday", "everyday_update_before.txt", "everyday_update_after.txt"),
)

JUDGE_SYSTEM_PROMPT = (
    "You are a blind editorial reviewer. Compare Candidate A and Candidate B against the Original text. "
    "Score clarity, directness, register fit, and factual preservation (1-5). "
    "Return strict JSON: {\"winner\": \"A\"|\"B\"|\"tie\", \"clarity_a\": int, \"clarity_b\": int, \"notes\": str}."
)


def build_dual_order_tasks() -> List[Dict[str, Any]]:
    tasks: List[Dict[str, Any]] = []
    for case_id, mode, before_name, after_name in PILOT_PAIRS:
        before_text = (FIXTURES_DIR / before_name).read_text(encoding="utf-8")
        after_text = (FIXTURES_DIR / after_name).read_text(encoding="utf-8")
        for order_tag, cand_a, cand_b, a_label, b_label in (
            ("orig_then_edited", before_text, after_text, "before", "after"),
            ("edited_then_orig", after_text, before_text, "after", "before"),
        ):
            prompt = (
                f"{JUDGE_SYSTEM_PROMPT}\n\n"
                f"Mode: {mode}\n\n"
                f"--- ORIGINAL ---\n{before_text}\n\n"
                f"--- CANDIDATE A ---\n{cand_a}\n\n"
                f"--- CANDIDATE B ---\n{cand_b}\n"
            )
            tasks.append(
                {
                    "case_id": case_id,
                    "mode": mode,
                    "order": order_tag,
                    "a_label": a_label,
                    "b_label": b_label,
                    "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:16],
                    "prompt": prompt,
                }
            )
    return tasks


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="benchmarks/rewrite_pilot/run.py",
        description="Opt-in dual-order blind A/B judging scaffold (dry-run by default).",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Invoke local `claude -p` CLI on dual-order blind pairs (opt-in only; never run in CI).",
    )
    parser.add_argument("--out", default=None, help="Optional JSON output path when --execute is set")
    args = parser.parse_args(argv)

    tasks = build_dual_order_tasks()
    if not args.execute:
        summary = [
            {
                "case_id": t["case_id"],
                "mode": t["mode"],
                "order": t["order"],
                "a_label": t["a_label"],
                "b_label": t["b_label"],
                "prompt_sha256": t["prompt_sha256"],
            }
            for t in tasks
        ]
        print(json.dumps({"mode": "dry-run", "pairs": len(PILOT_PAIRS), "judgments": len(tasks), "tasks": summary}, indent=2))
        return 0

    claude_bin = shutil.which("claude")
    if not claude_bin:
        print("Error: `claude` CLI not found on PATH; opt-in execution aborted.", file=sys.stderr)
        return 2

    results: List[Dict[str, Any]] = []
    for t in tasks:
        proc = subprocess.run(
            [claude_bin, "-p", t["prompt"]],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        results.append(
            {
                "case_id": t["case_id"],
                "order": t["order"],
                "a_label": t["a_label"],
                "b_label": t["b_label"],
                "returncode": proc.returncode,
                "raw_output": proc.stdout.strip(),
            }
        )

    payload = {"mode": "executed", "results": results}
    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    else:
        print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
