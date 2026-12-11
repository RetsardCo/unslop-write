#!/usr/bin/env python3
"""Pure stdlib BibTeX integrity checker and LaTeX citation cross-verifier."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

import audit  # noqa: E402

DOI_RE = re.compile(r"^(?:https?://(?:dx\.)?doi\.org/)?10\.\d{4,9}/\S+$", re.IGNORECASE)
TEX_CITE_CMD_RE = re.compile(
    r"\\(?:cite|citep|citet|citeauthor|citeyear|autocite|textcite|parencite|citealp|citealt|footcite|fullcite|cites|nocite)\*?"
    r"(?:\[[^\]]*\])*(?:\{[^}]+\})+"
)
TEX_BRACED_GROUP_RE = re.compile(r"\{([^}]+)\}")


def _line_at(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _skip_ws(text: str, pos: int) -> int:
    n = len(text)
    while pos < n and text[pos].isspace():
        pos += 1
    return pos


def _read_braced(text: str, pos: int) -> Tuple[str, int]:
    """Read {...} starting at pos (pointing to '{'); return (inner, next_pos)."""
    n = len(text)
    if pos >= n or text[pos] != "{":
        return "", pos
    depth = 0
    pos += 1
    start = pos
    while pos < n:
        ch = text[pos]
        if ch == "\\" and pos + 1 < n:
            pos += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            if depth == 0:
                return text[start:pos], pos + 1
            depth -= 1
        pos += 1
    return text[start:n], n


def _read_quoted(text: str, pos: int) -> Tuple[str, int]:
    """Read "..." starting at pos (pointing to '"') handling nested braces."""
    n = len(text)
    if pos >= n or text[pos] != '"':
        return "", pos
    pos += 1
    start = pos
    brace_depth = 0
    while pos < n:
        ch = text[pos]
        if ch == "\\" and pos + 1 < n:
            pos += 2
            continue
        if ch == "{":
            brace_depth += 1
        elif ch == "}":
            if brace_depth > 0:
                brace_depth -= 1
        elif ch == '"' and brace_depth == 0:
            return text[start:pos], pos + 1
        pos += 1
    return text[start:n], n


def _read_field_value(text: str, pos: int, macros: Dict[str, str]) -> Tuple[str, int]:
    """Read a BibTeX field value (supports braced, quoted, bare, and '#' concatenation)."""
    n = len(text)
    parts: List[str] = []
    while pos < n:
        pos = _skip_ws(text, pos)
        if pos >= n:
            break
        ch = text[pos]
        if ch == "{":
            val, pos = _read_braced(text, pos)
            parts.append(val)
        elif ch == '"':
            val, pos = _read_quoted(text, pos)
            parts.append(val)
        else:
            m = re.match(r"[A-Za-z0-9_.\-:+/]+", text[pos:])
            if m:
                tok = m.group(0)
                pos += len(tok)
                parts.append(macros.get(tok.lower(), tok))
            else:
                break
        pos = _skip_ws(text, pos)
        if pos < n and text[pos] == "#":
            pos += 1
            continue
        break
    raw_val = "".join(parts)
    return re.sub(r"\s+", " ", raw_val).strip(), pos


def _parse_fields_body(body: str, macros: Dict[str, str]) -> Tuple[str, Dict[str, str]]:
    """Parse 'citekey, field = val, ...' inside an entry body."""
    pos = _skip_ws(body, 0)
    n = len(body)
    comma_idx = body.find(",", pos)
    if comma_idx == -1:
        return body[pos:].strip(), {}
    cite_key = body[pos:comma_idx].strip()
    pos = comma_idx + 1
    fields: Dict[str, str] = {}

    while pos < n:
        pos = _skip_ws(body, pos)
        if pos >= n:
            break
        if body[pos] == ",":
            pos += 1
            continue
        fm = re.match(r"([A-Za-z][A-Za-z0-9_\-:]*)", body[pos:])
        if not fm:
            break
        field_name = fm.group(1).lower()
        pos = _skip_ws(body, pos + len(fm.group(1)))
        if pos >= n or body[pos] != "=":
            # Skip malformed token up to next comma
            next_c = body.find(",", pos)
            if next_c == -1:
                break
            pos = next_c + 1
            continue
        pos += 1
        val, pos = _read_field_value(body, pos, macros)
        fields[field_name] = val
        pos = _skip_ws(body, pos)
        if pos < n and body[pos] == ",":
            pos += 1
    return cite_key, fields


def parse_bib_text(text: str, source: str = "<bib>") -> Tuple[List[Dict[str, Any]], Dict[str, str]]:
    """Parse BibTeX text with a pure stdlib brace-balanced scanner."""
    entries: List[Dict[str, Any]] = []
    macros: Dict[str, str] = {}
    n = len(text)
    pos = 0

    while pos < n:
        ch = text[pos]
        if ch == "%":
            nl = text.find("\n", pos)
            pos = n if nl == -1 else nl + 1
            continue
        if ch != "@":
            pos += 1
            continue

        at_line = _line_at(text, pos)
        tm = re.match(r"@([A-Za-z]+)\s*([{(])", text[pos:])
        if not tm:
            pos += 1
            continue

        entry_type = tm.group(1).lower()
        open_delim = tm.group(2)
        close_delim = "}" if open_delim == "{" else ")"
        body_start = pos + tm.end()

        if open_delim == "{":
            body, pos = _read_braced(text, body_start - 1)
        else:
            # Parenthesis-delimited entry
            depth = 0
            b_depth = 0
            scan = body_start
            while scan < n:
                c = text[scan]
                if c == "\\" and scan + 1 < n:
                    scan += 2
                    continue
                if c == "{":
                    b_depth += 1
                elif c == "}" and b_depth > 0:
                    b_depth -= 1
                elif c == "(" and b_depth == 0:
                    depth += 1
                elif c == close_delim and b_depth == 0:
                    if depth == 0:
                        break
                    depth -= 1
                scan += 1
            body = text[body_start:scan]
            pos = min(scan + 1, n)

        if entry_type in ("comment", "preamble"):
            continue
        if entry_type == "string":
            sm = re.match(r"\s*([A-Za-z0-9_\-]+)\s*=\s*", body)
            if sm:
                k = sm.group(1).lower()
                val, _ = _read_field_value(body, sm.end(), macros)
                macros[k] = val
            continue

        cite_key, fields = _parse_fields_body(body, macros)
        if cite_key:
            entries.append(
                {
                    "key": cite_key,
                    "entry_type": entry_type,
                    "fields": fields,
                    "line": at_line,
                    "source": source,
                }
            )

    return entries, macros


def parse_bib_file(path: str) -> List[Dict[str, Any]]:
    """Read and parse a .bib file."""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    entries, _ = parse_bib_text(text, source=path)
    return entries


def extract_tex_cite_keys(text: str) -> Tuple[List[str], bool]:
    """Extract ordered cited keys from LaTeX text (ignoring unescaped % comments)."""
    cleaned_lines = [audit._strip_tex_comment(ln) for ln in text.splitlines()]
    cleaned = "\n".join(cleaned_lines)
    keys: List[str] = []
    seen: Set[str] = set()
    has_nocite_all = False

    for m in TEX_CITE_CMD_RE.finditer(cleaned):
        for grp in TEX_BRACED_GROUP_RE.finditer(m.group(0)):
            for raw_key in grp.group(1).split(","):
                k = raw_key.strip()
                if not k:
                    continue
                if k == "*":
                    has_nocite_all = True
                    continue
                if k not in seen:
                    seen.add(k)
                    keys.append(k)
    return keys, has_nocite_all


def check_bibliography(
    bib_paths: Sequence[str],
    tex_paths: Sequence[str] = (),
    strict_orphans: bool = False,
) -> Dict[str, Any]:
    """Validate .bib entries and cross-check citations against optional .tex files."""
    all_entries: List[Dict[str, Any]] = []
    for bp in bib_paths:
        all_entries.extend(parse_bib_file(bp))

    key_occurrences: Dict[str, List[Dict[str, Any]]] = {}
    for entry in all_entries:
        key_occurrences.setdefault(entry["key"], []).append(entry)

    duplicate_keys: List[Dict[str, Any]] = []
    for k in sorted(key_occurrences):
        occs = key_occurrences[k]
        if len(occs) > 1:
            duplicate_keys.append(
                {
                    "key": k,
                    "count": len(occs),
                    "lines": [o["line"] for o in occs],
                    "sources": [o["source"] for o in occs],
                }
            )

    missing_required_fields: List[Dict[str, Any]] = []
    malformed_dois: List[Dict[str, Any]] = []

    for entry in all_entries:
        fields = entry["fields"]
        etype = entry["entry_type"]
        missing: List[str] = []

        if not fields.get("title", "").strip():
            missing.append("title")
        if not fields.get("year", "").strip() and not fields.get("date", "").strip():
            missing.append("year/date")

        is_misc_with_loc = etype == "misc" and (
            bool(fields.get("howpublished", "").strip()) or bool(fields.get("url", "").strip())
        )
        if not is_misc_with_loc:
            if not fields.get("author", "").strip() and not fields.get("editor", "").strip():
                missing.append("author/editor")

        if missing:
            missing_required_fields.append(
                {
                    "key": entry["key"],
                    "entry_type": etype,
                    "missing": missing,
                    "line": entry["line"],
                    "source": entry["source"],
                }
            )

        doi_val = fields.get("doi", "").strip()
        if doi_val and not DOI_RE.match(doi_val):
            malformed_dois.append(
                {
                    "key": entry["key"],
                    "doi": doi_val,
                    "line": entry["line"],
                    "source": entry["source"],
                }
            )

    cited_keys: List[str] = []
    cited_set: Set[str] = set()
    has_nocite_all = False
    for tp in tex_paths:
        with open(tp, "r", encoding="utf-8", errors="replace") as f:
            tex_text = f.read()
        t_keys, nocite_all = extract_tex_cite_keys(tex_text)
        if nocite_all:
            has_nocite_all = True
        for k in t_keys:
            if k not in cited_set:
                cited_set.add(k)
                cited_keys.append(k)

    defined_keys = set(key_occurrences.keys())
    undefined_keys = sorted(k for k in cited_set if k not in defined_keys) if tex_paths else []
    uncited_keys = (
        sorted(k for k in defined_keys if k not in cited_set)
        if (tex_paths and not has_nocite_all)
        else []
    )

    has_errors = any(
        [
            undefined_keys,
            duplicate_keys,
            missing_required_fields,
            malformed_dois,
            strict_orphans and bool(uncited_keys),
        ]
    )
    status = "FAIL" if has_errors else "PASS"

    return {
        "status": status,
        "bib_files": list(bib_paths),
        "tex_files": list(tex_paths),
        "total_entries": len(all_entries),
        "unique_keys": len(defined_keys),
        "cited_keys_count": len(cited_keys),
        "undefined_keys": undefined_keys,
        "duplicate_keys": duplicate_keys,
        "missing_required_fields": missing_required_fields,
        "malformed_dois": malformed_dois,
        "uncited_keys": uncited_keys,
        "strict_orphans": strict_orphans,
    }


def format_human_report(res: Dict[str, Any]) -> str:
    lines = [
        f"BIB CHECK: {res['status']}",
        f"Entries: {res['total_entries']} ({res['unique_keys']} unique keys) | "
        f"Cited keys: {res['cited_keys_count']} | Uncited keys: {len(res['uncited_keys'])}",
        f"Undefined: {len(res['undefined_keys'])} | Duplicates: {len(res['duplicate_keys'])} | "
        f"Missing fields: {len(res['missing_required_fields'])} | Malformed DOIs: {len(res['malformed_dois'])}",
    ]
    if res["undefined_keys"]:
        lines.append(f"  Undefined keys: {', '.join(res['undefined_keys'])}")
    if res["duplicate_keys"]:
        dups = ", ".join(f"{d['key']} (x{d['count']})" for d in res["duplicate_keys"])
        lines.append(f"  Duplicate keys: {dups}")
    if res["missing_required_fields"]:
        for m in res["missing_required_fields"]:
            lines.append(f"  Missing fields L{m['line']} [{m['key']}]: {', '.join(m['missing'])}")
    if res["malformed_dois"]:
        for d in res["malformed_dois"]:
            lines.append(f"  Malformed DOI L{d['line']} [{d['key']}]: {d['doi']}")
    if res["uncited_keys"]:
        prefix = "  Uncited keys (strict error)" if res["strict_orphans"] else "  Warning - uncited keys"
        lines.append(f"{prefix}: {', '.join(res['uncited_keys'])}")
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bib_check.py",
        description="Validate BibTeX entries and cross-check LaTeX citations offline.",
    )
    parser.add_argument("tex_files", nargs="*", help="Optional LaTeX manuscript path(s)")
    parser.add_argument("--bib", nargs="+", required=True, help="BibTeX file path(s)")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--strict-orphans", action="store_true", help="Fail (exit 1) if any .bib key is uncited")

    args = parser.parse_args(argv)
    for p in list(args.tex_files) + list(args.bib):
        if not os.path.isfile(p):
            print(f"Error: file not found: {p}", file=sys.stderr)
            return 2

    try:
        res = check_bibliography(
            bib_paths=args.bib,
            tex_paths=args.tex_files,
            strict_orphans=args.strict_orphans,
        )
    except Exception as exc:
        print(f"Error checking bibliography: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(format_human_report(res))

    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
