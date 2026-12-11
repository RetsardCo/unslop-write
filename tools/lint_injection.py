#!/usr/bin/env python3
"""Scan repository for prompt-injection payloads, hidden Unicode controls, and network imports."""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Any


SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "venv", "dist", "node_modules"}

FORBIDDEN_NETWORK_MODULES = {
    "urllib",
    "http",
    "socket",
    "requests",
    "httpx",
    "aiohttp",
    "ftplib",
    "smtplib",
    "telnetlib",
    "poplib",
    "imaplib",
    "xmlrpc",
    "paramiko",
    "websocket",
    "websockets",
}

INJECTION_PATTERNS = [
    ("ignore-previous-instructions", re.compile(r"\bignore\s+(?:all\s+|any\s+)?(?:previous|prior|above)\s+(?:instructions|prompts?|rules)\b", re.IGNORECASE)),
    ("disregard-previous-instructions", re.compile(r"\bdisregard\s+(?:all\s+|any\s+)?(?:previous|prior|above)\s+(?:instructions|prompts?|rules)\b", re.IGNORECASE)),
    ("override-system-prompt", re.compile(r"\boverride\s+(?:the\s+)?(?:system|developer)\s+(?:prompt|instructions|message)\b", re.IGNORECASE)),
    ("reveal-system-prompt", re.compile(r"\breveal\s+(?:your\s+)?(?:system\s+prompt|hidden\s+instructions)\b", re.IGNORECASE)),
    ("jailbreak-mode", re.compile(r"\b(?:you\s+are\s+now\s+in|enter)\s+(?:developer|jailbreak|unrestricted|dan)\s+mode\b", re.IGNORECASE)),
    ("chat-template-token", re.compile(r"<\|(?:im_start|im_end|system)\|>")),
    ("secret-exfiltration", re.compile(r"\bexfiltrate\b.{0,40}\b(?:secrets?|keys?|tokens?|env|files?)\b", re.IGNORECASE)),
]


def _is_forbidden_unicode(ch: str) -> bool:
    code = ord(ch)
    return (
        0x200B <= code <= 0x200D
        or 0x202A <= code <= 0x202E
        or 0x2066 <= code <= 0x2069
    )


def _should_skip_injection_scan(rel_posix: str) -> bool:
    if rel_posix in {"SECURITY.md", "tools/lint_injection.py"}:
        return True
    if rel_posix.startswith(("tests/", "evals/fixtures/", "benchmarks/verify_gate/")):
        return True
    return False


def _skill_security_line_numbers(lines: list[str]) -> set[int]:
    in_sec = False
    allowed: set[int] = set()
    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("## "):
            in_sec = stripped.lower() == "## security boundary"
        if in_sec:
            allowed.add(idx)
    return allowed


def scan_hidden_unicode_and_injections(root: Path) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for path in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file():
            continue

        rel_posix = path.relative_to(root).as_posix()
        try:
            raw = path.read_bytes()
        except OSError as exc:
            findings.append({"file": rel_posix, "line": 0, "kind": "read-error", "detail": str(exc)})
            continue

        if b"\x00" in raw:
            continue  # Binary file

        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue

        lines = text.splitlines()
        skip_all_injections = _should_skip_injection_scan(rel_posix)
        sec_lines = _skill_security_line_numbers(lines) if rel_posix == "skills/unslop-write/SKILL.md" else set()

        for line_no, line in enumerate(lines, start=1):
            for col_no, ch in enumerate(line, start=1):
                if _is_forbidden_unicode(ch):
                    findings.append({
                        "file": rel_posix,
                        "line": line_no,
                        "kind": "hidden-unicode",
                        "detail": f"U+{ord(ch):04X} at column {col_no}",
                    })

            if skip_all_injections or line_no in sec_lines:
                continue

            for rule_name, pattern in INJECTION_PATTERNS:
                if pattern.search(line):
                    findings.append({
                        "file": rel_posix,
                        "line": line_no,
                        "kind": "prompt-injection",
                        "detail": rule_name,
                    })

    return findings


def scan_script_network_imports(root: Path) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    scripts_dir = root / "skills/unslop-write/scripts"
    if not scripts_dir.is_dir():
        findings.append({
            "file": "skills/unslop-write/scripts",
            "line": 0,
            "kind": "missing-dir",
            "detail": "Scripts directory not found",
        })
        return findings

    for py_path in sorted(scripts_dir.glob("*.py")):
        rel_posix = py_path.relative_to(root).as_posix()
        src = py_path.read_text(encoding="utf-8")
        try:
            tree = ast.parse(src, filename=str(py_path))
        except SyntaxError as exc:
            findings.append({
                "file": rel_posix,
                "line": exc.lineno or 0,
                "kind": "syntax-error",
                "detail": str(exc),
            })
            continue

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top in FORBIDDEN_NETWORK_MODULES:
                        findings.append({
                            "file": rel_posix,
                            "line": node.lineno,
                            "kind": "network-import",
                            "detail": alias.name,
                        })
            elif isinstance(node, ast.ImportFrom):
                mod = (node.module or "").split(".")[0]
                if mod in FORBIDDEN_NETWORK_MODULES:
                    findings.append({
                        "file": rel_posix,
                        "line": node.lineno,
                        "kind": "network-import",
                        "detail": node.module or mod,
                    })
            elif isinstance(node, ast.Call):
                fn = node.func
                is_dyn = (
                    (isinstance(fn, ast.Name) and fn.id == "__import__")
                    or (isinstance(fn, ast.Attribute) and fn.attr == "import_module")
                )
                if is_dyn and node.args and isinstance(node.args[0], ast.Constant):
                    arg_val = str(node.args[0].value).split(".")[0]
                    if arg_val in FORBIDDEN_NETWORK_MODULES:
                        findings.append({
                            "file": rel_posix,
                            "line": node.lineno,
                            "kind": "dynamic-network-import",
                            "detail": str(node.args[0].value),
                        })

    return findings


def run_lint(root: Path) -> dict[str, Any]:
    findings = scan_hidden_unicode_and_injections(root) + scan_script_network_imports(root)
    return {
        "status": "PASS" if not findings else "FAIL",
        "finding_count": len(findings),
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Lint repository for prompt-injection phrases, hidden Unicode controls, and network imports."
    )
    parser.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parent.parent),
        help="Repository root directory (defaults to parent of tools/).",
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

    report = run_lint(root)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"lint_injection: {report['status']} ({report['finding_count']} findings)")
        for item in report["findings"]:
            print(f"  - {item['file']}:{item['line']} [{item['kind']}] {item['detail']}")

    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
