#!/usr/bin/env python3
"""Mechanical verification of repository claims, versions, CLI docs, license, and benchmark parity."""
from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


MIT_LICENSE_LINES = [
    "MIT License",
    "",
    "Copyright (c) 2026 Richard Mampo (RetsardCo)",
    "",
    'Permission is hereby granted, free of charge, to any person obtaining a copy',
    'of this software and associated documentation files (the "Software"), to deal',
    'in the Software without restriction, including without limitation the rights',
    'to use, copy, modify, merge, publish, distribute, sublicense, and/or sell',
    'copies of the Software, and to permit persons to whom the Software is',
    'furnished to do so, subject to the following conditions:',
    "",
    'The above copyright notice and this permission notice shall be included in all',
    'copies or substantial portions of the Software.',
    "",
    'THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR',
    'IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,',
    'FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE',
    'AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER',
    'LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,',
    'OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE',
    'SOFTWARE.',
]

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "venv", "dist", "node_modules"}

PLUGIN_JSON_FILES = [
    "plugin.json",
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    ".codex-plugin/plugin.json",
    ".cursor-plugin/plugin.json",
    ".agents/plugins/marketplace.json",
]

CANONICAL_SKILLS = [
    "unslop-write",
    "unslop-abstract-title",
    "unslop-introduction",
    "unslop-literature-review",
    "unslop-methods-results",
    "unslop-discussion-limitations",
    "unslop-peer-review-rebuttal",
    "unslop-thesis-capstone",
    "unslop-citation-integrity",
    "unslop-technical-docs",
    "unslop-everyday-narrative",
]

BENCHMARK_JSON_FILES = [
    "benchmarks/results/calibration.json",
    "benchmarks/results/verify-gate.json",
    "benchmarks/results/perf.json",
    "benchmarks/results/trigger-evals.json",
    "benchmarks/results/section-router.json",
]


def _extract_skill_frontmatter_fields(skill_md: Path) -> tuple[str | None, str | None]:
    text = skill_md.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, None
    end_idx = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx < 0:
        return None, None
    frontmatter = "\n".join(lines[1:end_idx])
    name_match = re.search(r'(?m)^name:\s*["\']?([A-Za-z0-9._-]+)["\']?\s*$', frontmatter)
    ver_match = re.search(r'(?m)^\s*version:\s*["\']?([0-9]+\.[0-9]+\.[0-9]+)["\']?\s*$', frontmatter)
    return (
        name_match.group(1) if name_match else None,
        ver_match.group(1) if ver_match else None,
    )


def _extract_skill_frontmatter_version(skill_md: Path) -> str | None:
    _, ver = _extract_skill_frontmatter_fields(skill_md)
    return ver


def _extract_cff_version(cff_path: Path) -> str | None:
    text = cff_path.read_text(encoding="utf-8")
    match = re.search(r'(?m)^version:\s*["\']?([0-9]+\.[0-9]+\.[0-9]+)["\']?\s*$', text)
    return match.group(1) if match else None


def _extract_changelog_latest_version(changelog_path: Path) -> str | None:
    text = changelog_path.read_text(encoding="utf-8")
    match = re.search(r'(?m)^##\s+\[([0-9]+\.[0-9]+\.[0-9]+)\]', text)
    return match.group(1) if match else None


def check_versions(root: Path) -> list[str]:
    errors: list[str] = []
    found: dict[str, str] = {}

    plugin_path = root / "plugin.json"
    if not plugin_path.exists():
        return ["Missing root plugin.json"]

    try:
        root_plugin = json.loads(plugin_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"Invalid JSON in plugin.json: {exc}"]

    canonical_version = str(root_plugin.get("version", "")).strip()
    if not re.match(r"^[0-9]+\.[0-9]+\.[0-9]+$", canonical_version):
        errors.append(f"plugin.json version is not valid semver: {canonical_version!r}")
        return errors

    found["plugin.json"] = canonical_version

    for rel in PLUGIN_JSON_FILES[1:]:
        p = root / rel
        if not p.exists():
            errors.append(f"Missing manifest: {rel}")
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in {rel}: {exc}")
            continue

        top_ver = data.get("version")
        if top_ver is not None:
            found[rel] = str(top_ver)
        else:
            errors.append(f"{rel} is missing top-level 'version'")

        plugins_list = data.get("plugins")
        if isinstance(plugins_list, list):
            for idx, entry in enumerate(plugins_list):
                if isinstance(entry, dict):
                    pver = entry.get("version")
                    if pver is None:
                        errors.append(f"{rel} plugins[{idx}] is missing 'version'")
                    else:
                        found[f"{rel}#plugins[{idx}]"] = str(pver)

    skill_md = root / "skills/unslop-write/SKILL.md"
    if not skill_md.exists():
        errors.append("Missing skills/unslop-write/SKILL.md")
    else:
        sv = _extract_skill_frontmatter_version(skill_md)
        if sv is None:
            errors.append("Could not parse metadata.version from skills/unslop-write/SKILL.md")
        else:
            found["skills/unslop-write/SKILL.md"] = sv

    cff_path = root / "CITATION.cff"
    if not cff_path.exists():
        errors.append("Missing CITATION.cff")
    else:
        cv = _extract_cff_version(cff_path)
        if cv is None:
            errors.append("Could not parse version from CITATION.cff")
        else:
            found["CITATION.cff"] = cv

    changelog_path = root / "CHANGELOG.md"
    if not changelog_path.exists():
        errors.append("Missing CHANGELOG.md")
    else:
        clv = _extract_changelog_latest_version(changelog_path)
        if clv is None:
            errors.append("Could not parse latest version heading from CHANGELOG.md")
        else:
            found["CHANGELOG.md"] = clv

    for label, ver in found.items():
        if ver != canonical_version:
            errors.append(f"Version mismatch in {label}: {ver!r} != {canonical_version!r}")

    return errors


def _parse_skill_script_table(skill_md: Path) -> dict[str, dict[str, str]]:
    text = skill_md.read_text(encoding="utf-8")
    rows: dict[str, dict[str, str]] = {}
    in_section = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            in_section = stripped.lower() == "## script reference"
            continue
        if not in_section or not stripped.startswith("|"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cells) < 4:
            continue
        script_col = cells[0].strip("` ")
        if script_col.endswith(".py"):
            rows[script_col] = {
                "purpose": cells[1],
                "flags": cells[2],
                "exit_codes": cells[3],
            }
    return rows


def _extract_long_flags(text: str) -> set[str]:
    return set(re.findall(r"--[a-z][a-z0-9-]*", text))


def _extract_int_constants(expr: ast.AST | None) -> set[int]:
    vals: set[int] = set()
    if expr is None:
        return vals
    for sub in ast.walk(expr):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, int) and not isinstance(sub.value, bool):
            vals.add(sub.value)
    return vals


def _script_exit_codes_in_source(script_path: Path) -> set[int]:
    src = script_path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(script_path))
    codes: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "main":
            for sub in ast.walk(node):
                if isinstance(sub, ast.Return):
                    codes.update(_extract_int_constants(sub.value))
        elif isinstance(node, ast.Call):
            fn = node.func
            is_exit = (
                (isinstance(fn, ast.Attribute) and fn.attr == "exit")
                or (isinstance(fn, ast.Name) and fn.id == "exit")
            )
            if is_exit and node.args:
                codes.update(_extract_int_constants(node.args[0]))
    return codes


def check_cli_docs_parity(root: Path) -> list[str]:
    errors: list[str] = []
    skill_md = root / "skills/unslop-write/SKILL.md"
    if not skill_md.exists():
        return ["Missing skills/unslop-write/SKILL.md"]

    rows = _parse_skill_script_table(skill_md)
    expected_scripts = [
        "scripts/audit.py",
        "scripts/verify_edit.py",
        "scripts/calibrate.py",
        "scripts/section_audit.py",
        "scripts/bib_check.py",
    ]
    for rel_script in expected_scripts:
        if rel_script not in rows:
            errors.append(f"SKILL.md Script Reference table is missing row for {rel_script}")
            continue

        script_path = root / "skills/unslop-write" / rel_script
        if not script_path.exists():
            errors.append(f"Missing script file: {script_path}")
            continue

        proc = subprocess.run(
            [sys.executable, str(script_path), "--help"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            errors.append(f"{rel_script} --help exited with {proc.returncode}: {proc.stderr.strip()}")
            continue

        help_flags = _extract_long_flags(proc.stdout) - {"--help"}
        doc_flags = _extract_long_flags(rows[rel_script]["flags"])

        undocumented = sorted(help_flags - doc_flags)
        unknown_doc = sorted(doc_flags - help_flags)
        if undocumented:
            errors.append(f"{rel_script} flags missing from SKILL.md Script Reference: {', '.join(undocumented)}")
        if unknown_doc:
            errors.append(f"SKILL.md documents unknown flags for {rel_script}: {', '.join(unknown_doc)}")

        doc_exits = set(re.findall(r"\b([0-9])\b", rows[rel_script]["exit_codes"]))
        for required_code in ("0", "1", "2"):
            if required_code not in doc_exits:
                errors.append(f"SKILL.md {rel_script} Exit codes cell missing code {required_code}")

        src_codes = _script_exit_codes_in_source(script_path)
        for required_int in (0, 1):
            if required_int not in src_codes:
                errors.append(f"{rel_script} source never returns/exits {required_int}")
        if 2 not in src_codes:
            # Verify argparse returns 2 on bad CLI usage as fallback
            bad_proc = subprocess.run(
                [sys.executable, str(script_path), "--nonexistent-claim-audit-flag"],
                capture_output=True,
                text=True,
            )
            if bad_proc.returncode != 2:
                errors.append(f"{rel_script} neither returns 2 in source nor exits 2 on bad CLI usage")

    return errors


def check_skill_suite(root: Path) -> list[str]:
    errors: list[str] = []
    if (root / "SKILL.md").exists():
        errors.append("Forbidden root SKILL.md exists; canonical skills live under skills/unslop-*/SKILL.md")

    canonical_version: str | None = None
    plugin_path = root / "plugin.json"
    if plugin_path.exists():
        try:
            canonical_version = str(json.loads(plugin_path.read_text(encoding="utf-8")).get("version", "")).strip() or None
        except json.JSONDecodeError:
            canonical_version = None

    found: list[str] = []
    for path in root.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.is_file() and path.name.lower() == "skill.md":
            found.append(path.relative_to(root).as_posix())

    expected = sorted(f"skills/{name}/SKILL.md" for name in CANONICAL_SKILLS)
    found.sort()
    if found != expected:
        missing = sorted(set(expected) - set(found))
        extra = sorted(set(found) - set(expected))
        if missing:
            errors.append(f"Missing canonical SKILL.md files: {missing}")
        if extra:
            errors.append(f"Unexpected SKILL.md files: {extra}")

    for skill_name in CANONICAL_SKILLS:
        skill_md = root / "skills" / skill_name / "SKILL.md"
        if not skill_md.exists():
            continue
        fm_name, fm_ver = _extract_skill_frontmatter_fields(skill_md)
        if fm_name != skill_name:
            errors.append(
                f"skills/{skill_name}/SKILL.md frontmatter name {fm_name!r} != directory name {skill_name!r}"
            )
        if fm_ver is None:
            errors.append(f"skills/{skill_name}/SKILL.md missing metadata.version")
        elif canonical_version is not None and fm_ver != canonical_version:
            errors.append(
                f"skills/{skill_name}/SKILL.md version {fm_ver!r} != {canonical_version!r}"
            )
    return errors


def check_license(root: Path) -> list[str]:
    lic = root / "LICENSE"
    if not lic.exists():
        return ["Missing LICENSE file"]
    lines = lic.read_text(encoding="utf-8").splitlines()
    if lines != MIT_LICENSE_LINES:
        return [
            f"LICENSE is not exact 21-line verbatim OSI MIT text "
            f"(got {len(lines)} lines vs expected {len(MIT_LICENSE_LINES)})"
        ]
    return []


def _format_candidates(val: float) -> list[str]:
    cands = {
        f"{val:.4f}".rstrip("0").rstrip("."),
        f"{val:.3f}",
        f"{val:.2f}",
        f"{val:.1f}",
        f"{val * 100:.1f}%",
        f"{val * 100:.2f}%",
        f"{round(val * 100)}%",
        f"{val:.1f}%",
        f"{val:.2f}%",
    }
    if val.is_integer():
        cands.add(str(int(val)))
    return sorted(cands)


def _walk_numeric_claims(obj: Any, prefix: str = "") -> list[tuple[str, float]]:
    items: list[tuple[str, float]] = []
    if isinstance(obj, dict):
        for key, val in obj.items():
            sub_prefix = f"{prefix}.{key}" if prefix else str(key)
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                items.append((sub_prefix, float(val)))
            elif isinstance(val, (dict, list)):
                items.extend(_walk_numeric_claims(val, sub_prefix))
    elif isinstance(obj, list):
        for idx, val in enumerate(obj):
            if isinstance(val, (dict, list)):
                items.extend(_walk_numeric_claims(val, f"{prefix}[{idx}]"))
    return items


def check_benchmark_readme_parity(root: Path) -> list[str]:
    errors: list[str] = []
    readme = root / "README.md"
    if not readme.exists():
        return ["Missing README.md"]
    readme_text = readme.read_text(encoding="utf-8")

    loaded: dict[str, Any] = {}
    for rel in BENCHMARK_JSON_FILES:
        p = root / rel
        if not p.exists():
            errors.append(f"Missing benchmark result JSON: {rel}")
            continue
        try:
            loaded[rel] = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in {rel}: {exc}")

    if errors:
        return errors

    # Verify key headline figures from committed JSONs appear verbatim when referenced in README.md
    verify_gate = loaded["benchmarks/results/verify-gate.json"]
    if isinstance(verify_gate, dict):
        overall = verify_gate.get("overall") if isinstance(verify_gate.get("overall"), dict) else verify_gate
        for metric_key in ("recall", "precision", "f1", "far"):
            val = overall.get(metric_key)
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                cands = _format_candidates(float(val))
                if not any(c in readme_text for c in cands):
                    errors.append(
                        f"README.md missing headline verify-gate '{metric_key}' value "
                        f"(expected one of {cands} from benchmarks/results/verify-gate.json)"
                    )

    triggers = loaded["benchmarks/results/trigger-evals.json"]
    if isinstance(triggers, dict):
        passed = triggers.get("passed")
        total = triggers.get("total")
        if isinstance(passed, int) and isinstance(total, int) and total > 0:
            ratio_str = f"{passed}/{total}"
            pct_vals = _format_candidates(passed / total)
            if ratio_str not in readme_text and not any(p in readme_text for p in pct_vals):
                errors.append(
                    f"README.md missing trigger-evals headline score ({ratio_str} or {pct_vals})"
                )

    calibration = loaded["benchmarks/results/calibration.json"]
    if isinstance(calibration, dict):
        held_out = calibration.get("held_out_clean_rates")
        if isinstance(held_out, dict):
            for mode_name in ("research", "technical", "everyday", "narrative"):
                entry = held_out.get(mode_name)
                if isinstance(entry, dict) and isinstance(entry.get("clean_rate"), (int, float)):
                    cands = _format_candidates(float(entry["clean_rate"]))
                    if not any(c in readme_text for c in cands):
                        errors.append(
                            f"README.md missing calibration '{mode_name}' clean_rate "
                            f"(expected one of {cands})"
                        )
        det = calibration.get("detect_mode_research")
        if isinstance(det, dict) and isinstance(det.get("accuracy"), (int, float)):
            cands = _format_candidates(float(det["accuracy"]))
            if not any(c in readme_text for c in cands):
                errors.append(
                    f"README.md missing calibration detect_mode_research accuracy (expected one of {cands})"
                )
        numeric_pairs = _walk_numeric_claims(calibration)
        auroc_vals = [v for k, v in numeric_pairs if k.lower().endswith("auroc")]
        if auroc_vals:
            cands = _format_candidates(auroc_vals[0])
            if not any(c in readme_text for c in cands):
                errors.append(
                    f"README.md missing calibration AUROC headline value (expected one of {cands})"
                )

    perf = loaded["benchmarks/results/perf.json"]
    if isinstance(perf, dict):
        numeric_pairs = _walk_numeric_claims(perf)
        if not numeric_pairs:
            errors.append("benchmarks/results/perf.json contains no numeric metrics")
        cells = perf.get("cells")
        if isinstance(cells, list):
            md_2k = [c for c in cells if isinstance(c, dict) and c.get("format") == ".md" and c.get("target_words") == 2000]
            if md_2k and isinstance(md_2k[0].get("median_ms"), (int, float)):
                ms_val = float(md_2k[0]["median_ms"])
                ms_cands = [f"{ms_val:.2f}", f"{ms_val:.1f}", f"{ms_val:.3f}"]
                if not any(c in readme_text for c in ms_cands):
                    errors.append(
                        f"README.md missing perf.json 2000-word .md median_ms (expected one of {ms_cands})"
                    )

    section_router = loaded.get("benchmarks/results/section-router.json")
    if isinstance(section_router, dict):
        numeric_pairs = _walk_numeric_claims(section_router)
        routing_vals = [
            v for k, v in numeric_pairs
            if any(tok in k.lower() for tok in ("routing_accuracy", "section_routing.accuracy", "routing.accuracy"))
        ]
        if routing_vals:
            cands = _format_candidates(routing_vals[0])
            if not any(c in readme_text for c in cands):
                errors.append(
                    f"README.md missing section-router routing accuracy (expected one of {cands})"
                )
        bib_vals = [
            v for k, v in numeric_pairs
            if any(tok in k.lower() for tok in ("bib_check_accuracy", "bib_accuracy", "bibliography_accuracy", "bib_check.accuracy", "bib.accuracy"))
        ]
        if bib_vals:
            cands = _format_candidates(bib_vals[0])
            if not any(c in readme_text for c in cands):
                errors.append(
                    f"README.md missing section-router bib-check accuracy (expected one of {cands})"
                )

    return errors


def run_audit(root: Path, skip_benchmarks: bool = False) -> dict[str, Any]:
    checks = {
        "versions": check_versions(root),
        "cli_docs_parity": check_cli_docs_parity(root),
        "skill_suite": check_skill_suite(root),
        "license": check_license(root),
    }
    if not skip_benchmarks:
        checks["benchmark_readme_parity"] = check_benchmark_readme_parity(root)

    all_errors = [err for errs in checks.values() for err in errs]
    return {
        "status": "PASS" if not all_errors else "FAIL",
        "checks": {name: ("PASS" if not errs else errs) for name, errs in checks.items()},
        "error_count": len(all_errors),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Mechanically audit version parity, SKILL.md CLI docs, LICENSE, and README benchmark parity."
    )
    parser.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parent.parent),
        help="Repository root directory (defaults to parent of tools/).",
    )
    parser.add_argument(
        "--skip-benchmarks",
        action="store_true",
        help="Skip comparing README.md against benchmarks/results/*.json.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit JSON report.",
    )
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"Error: Repository root does not exist: {root}", file=sys.stderr)
        return 2

    report = run_audit(root, skip_benchmarks=args.skip_benchmarks)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"claim_audit: {report['status']} ({report['error_count']} errors)")
        for name, outcome in report["checks"].items():
            if outcome == "PASS":
                print(f"  [PASS] {name}")
            else:
                print(f"  [FAIL] {name}")
                for msg in outcome:
                    print(f"    - {msg}")

    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
