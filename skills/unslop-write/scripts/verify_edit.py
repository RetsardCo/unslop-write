#!/usr/bin/env python3
"""Edit verification gate: confirms slop reduction without dropping or fabricating facts."""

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

PLACEHOLDER_RE = re.compile(
    r"\[(?:VERIFY|N\s*=\s*\?|X%|CITATION\s+NEEDED)\]",
    re.IGNORECASE,
)

TEX_CITE_RE = re.compile(
    r"\\(?:cite|citep|citet|citeauthor|citeyear|autocite|textcite)\*?(?:\[[^\]]*\])*\{([^}]+)\}"
)
NUMERIC_BRACKET_CITE_RE = re.compile(
    r"(?<!\!)\[(\d+(?:\s*[-\u2013\u2014]\s*\d+)?(?:\s*,\s*\d+(?:\s*[-\u2013\u2014]\s*\d+)?)*)\](?![\(\[:])"
)
PAREN_CITE_BLOCK_RE = re.compile(
    r"\(([A-Z][A-Za-z'’\-]+(?:\s+(?:et\s+al\.|&\s*[A-Z][A-Za-z'’\-]+|and\s+[A-Z][A-Za-z'’\-]+))?(?:,\s*[A-Z][A-Za-z'’\-]+)*,?\s+(?:19|20)\d{2}[a-z]?(?:[^)]*))\)"
)
NARRATIVE_CITE_RE = re.compile(
    r"\b([A-Z][A-Za-z'’\-]+)(?:\s+(?:et\s+al\.|&\s*[A-Z][A-Za-z'’\-]+|and\s+[A-Z][A-Za-z'’\-]+))?\s+\(((?:19|20)\d{2}[a-z]?)\)"
)

NON_AUTHOR_WORDS = {
    "in",
    "on",
    "at",
    "by",
    "for",
    "from",
    "since",
    "until",
    "after",
    "before",
    "during",
    "between",
    "figure",
    "table",
    "section",
    "chapter",
    "equation",
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
}

FENCED_CODE_RE = re.compile(r"```[\s\S]*?```|~~~[\s\S]*?~~~")
INLINE_CODE_RE = re.compile(r"(`+)([^`\n]+?)\1")
LATEX_MATH_RE = re.compile(
    r"(?<!\\)\$\$[\s\S]+?(?<!\\)\$\$"
    r"|\\\[[\s\S]+?\\\]"
    r"|\\\([\s\S]+?\\\)"
    r"|(?<!\\)\$(?!\s)([^$\n]+?)(?<!\s)(?<!\\)\$"
)
URL_RE = re.compile(r"https?://[^\s)>\]\"']+")
DEFINED_ACRONYM_RE = re.compile(r"\b[A-Za-z][A-Za-z\-]{2,}\s+\(([A-Z][A-Z0-9\-]{1,10})\)")
ROMAN_NUMERALS = {"II", "III", "IV", "VI", "VII", "VIII", "IX", "XI", "XII"}

TEMPORAL_FABRICATION_RE = re.compile(
    r"\b(?:"
    r"yesterday"
    r"|last\s+(?:week|month|year|night|monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
    r"|this\s+(?:morning|afternoon|evening)"
    r"|earlier\s+today"
    r"|the\s+other\s+day"
    r"|a\s+few\s+days\s+ago"
    r"|two\s+weeks\s+ago"
    r"|monday|tuesday|wednesday|thursday|friday|saturday|sunday"
    r")\b",
    re.IGNORECASE,
)

EMOTION_FABRICATION_RE = re.compile(
    r"\b(?:"
    r"felt\s+(?:excited|thrilled|anxious|devastated|relieved|overwhelmed|proud|hopeful|grateful|terrified|nervous|inspired|frustrated|delighted)"
    r"|passionately"
    r"|heart\s+sank"
    r"|tears\s+(?:welled|flowed|of\s+joy)"
    r"|stomach\s+dropped"
    r"|breath\s+hitched"
    r"|deeply\s+moved"
    r"|couldn['’]?t\s+help\s+but\s+(?:smile|feel|wonder)"
    r")\b",
    re.IGNORECASE,
)

PROPER_ENTITY_RE = re.compile(r"\b([A-Z][a-z]{1,24}(?:\s+[A-Z][a-z]{1,24})+)\b")
ENTITY_LEAD_STOPWORDS = {
    "The",
    "An",
    "In",
    "On",
    "At",
    "For",
    "To",
    "By",
    "With",
    "From",
    "As",
    "It",
    "This",
    "That",
    "These",
    "Those",
    "We",
    "Our",
    "You",
    "Your",
    "They",
    "Their",
    "When",
    "While",
    "If",
    "But",
    "And",
    "Or",
    "However",
    "Therefore",
    "Moreover",
    "Furthermore",
    "Additionally",
    "After",
    "Before",
    "During",
    "Since",
    "Although",
    "Because",
    "Table",
    "Figure",
    "Section",
    "Chapter",
    "Equation",
    "Appendix",
    "Note",
    "See",
    "Here",
    "There",
}

ONES_11_19 = {
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
}
TENS = {
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}
SMALL_ONES = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
}

SPELLED_NUMBER_RE = re.compile(
    r"\b("
    r"(?:eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen)"
    r"|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:[-\s]+(?:one|two|three|four|five|six|seven|eight|nine))?"
    r"|(?:one|two|three|four|five|six|seven|eight|nine)\s+(?:hundred|thousand)"
    r")\b",
    re.IGNORECASE,
)

STAT_P_RE = re.compile(r"\bp\s*([<>≤≥=]{1,2})\s*(0?\.\d+)\b", re.IGNORECASE)
STAT_PARAM_RE = re.compile(r"\b(n|df|SD|IQR|R\^2|R²|r|d|z)\s*=\s*([-+]?\d+(?:\.\d+)?)\b")
STAT_TF_RE = re.compile(r"\b([tF])\s*\(([^)]+)\)\s*=\s*([-+]?\d+(?:\.\d+)?)\b")
STAT_CI_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*%\s*CI\b", re.IGNORECASE)
DIGIT_NUM_RE = re.compile(r"(?<![A-Za-z0-9_.])(\d+(?:,\d{3})*(?:\.\d+)?)(?:\s*(%|\bpercent\b))?", re.IGNORECASE)


def _norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip())


def _mask_spans(text: str, patterns: Sequence[re.Pattern[str]]) -> str:
    chars = list(text)
    for pat in patterns:
        for m in pat.finditer(text):
            for i in range(m.start(), m.end()):
                if chars[i] != "\n":
                    chars[i] = " "
    return "".join(chars)


def _strip_code_delimiters(span: str) -> str:
    s = span.strip()
    if s.startswith("```") or s.startswith("~~~"):
        lines = s.splitlines()
        if len(lines) >= 2:
            lines = lines[1:]
        if lines and (lines[-1].strip().startswith("```") or lines[-1].strip().startswith("~~~")):
            lines = lines[:-1]
        return _norm_ws("\n".join(lines))
    return _norm_ws(s.strip("`"))


def extract_protected_spans(text: str) -> Dict[str, Set[str]]:
    code_or_math: Set[str] = set()
    code_bodies: Set[str] = set()
    urls: Set[str] = set()
    acronyms: Set[str] = set()

    for m in LATEX_MATH_RE.finditer(text):
        code_or_math.add(_norm_ws(m.group(0)))

    text_no_math = _mask_spans(text, [LATEX_MATH_RE])
    for m in FENCED_CODE_RE.finditer(text_no_math):
        raw = _norm_ws(m.group(0))
        code_or_math.add(raw)
        body = _strip_code_delimiters(m.group(0))
        if body:
            code_bodies.add(body)

    text_no_blocks = _mask_spans(text_no_math, [FENCED_CODE_RE])
    for m in INLINE_CODE_RE.finditer(text_no_blocks):
        raw = _norm_ws(m.group(0))
        code_or_math.add(raw)
        body = _norm_ws(m.group(2))
        if body:
            code_bodies.add(body)

    for m in URL_RE.finditer(text):
        urls.add(m.group(0).rstrip(".,;:!?"))

    prose_only = _mask_spans(text, [LATEX_MATH_RE, FENCED_CODE_RE, INLINE_CODE_RE, URL_RE])
    for m in DEFINED_ACRONYM_RE.finditer(prose_only):
        acr = m.group(1)
        if acr not in ROMAN_NUMERALS:
            acronyms.add(acr)

    return {
        "code_or_math": code_or_math,
        "code_bodies": code_bodies,
        "urls": urls,
        "acronyms": acronyms,
    }


def extract_citations(text: str) -> Dict[str, str]:
    """Return mapping canonical_key -> display_label for all citations."""
    clean_text = _mask_spans(text, [FENCED_CODE_RE, INLINE_CODE_RE, URL_RE, PLACEHOLDER_RE])
    citations: Dict[str, str] = {}

    for m in TEX_CITE_RE.finditer(clean_text):
        for key in m.group(1).split(","):
            k = key.strip()
            if k:
                citations[f"tex:{k}"] = f"\\cite{{{k}}}"

    for m in NUMERIC_BRACKET_CITE_RE.finditer(clean_text):
        inner = m.group(1)
        for part in inner.split(","):
            part = part.strip()
            range_m = re.match(r"^(\d+)\s*[-\u2013\u2014]\s*(\d+)$", part)
            if range_m:
                start_n = int(range_m.group(1))
                end_n = int(range_m.group(2))
                if start_n <= end_n and (end_n - start_n) <= 200:
                    for n in range(start_n, end_n + 1):
                        citations[f"num:{n}"] = f"[{n}]"
                else:
                    citations[f"num:{part}"] = f"[{part}]"
            elif part.isdigit():
                citations[f"num:{int(part)}"] = f"[{int(part)}]"

    for m in PAREN_CITE_BLOCK_RE.finditer(clean_text):
        block = m.group(1)
        for seg in block.split(";"):
            seg = seg.strip()
            seg_m = re.match(r"^([A-Z][A-Za-z'’\-]+).*?((?:19|20)\d{2}[a-z]?)\b", seg)
            if seg_m:
                author = seg_m.group(1)
                if author.lower() not in NON_AUTHOR_WORDS:
                    year = seg_m.group(2)
                    citations[f"ay:{author.lower()}:{year}"] = f"({seg})"

    for m in NARRATIVE_CITE_RE.finditer(clean_text):
        author = m.group(1)
        if author.lower() not in NON_AUTHOR_WORDS:
            year = m.group(2)
            key = f"ay:{author.lower()}:{year}"
            citations.setdefault(key, f"{author} ({year})")

    return citations


def _parse_spelled_int(phrase: str) -> Optional[int]:
    p = phrase.lower().strip()
    if p in ONES_11_19:
        return ONES_11_19[p]
    parts = re.split(r"[-\s]+", p)
    if len(parts) == 1 and parts[0] in TENS:
        return TENS[parts[0]]
    if len(parts) == 2 and parts[0] in TENS and parts[1] in SMALL_ONES:
        return TENS[parts[0]] + SMALL_ONES[parts[1]]
    if len(parts) == 2 and parts[0] in SMALL_ONES:
        if parts[1] == "hundred":
            return SMALL_ONES[parts[0]] * 100
        if parts[1] == "thousand":
            return SMALL_ONES[parts[0]] * 1000
    return None


def _normalize_num_str(raw: str) -> str:
    cleaned = raw.replace(",", "")
    if cleaned.startswith("."):
        cleaned = "0" + cleaned
    return cleaned


def extract_numbers_and_stats(text: str) -> Dict[str, str]:
    """Return mapping canonical_token -> display_label for numbers and stats."""
    masked = _mask_spans(
        text,
        [
            FENCED_CODE_RE,
            INLINE_CODE_RE,
            LATEX_MATH_RE,
            URL_RE,
            PLACEHOLDER_RE,
            TEX_CITE_RE,
            NUMERIC_BRACKET_CITE_RE,
            PAREN_CITE_BLOCK_RE,
            NARRATIVE_CITE_RE,
        ],
    )
    # Remove markdown headings and leading numbered list markers
    lines_cleaned: List[str] = []
    for line in masked.splitlines():
        if re.match(r"^\s*#{1,6}\s+", line):
            line = re.sub(r"^\s*#{1,6}\s+", "", line)
        line = re.sub(r"^\s*\d+\.\s+", "", line)
        lines_cleaned.append(line)
    prose = "\n".join(lines_cleaned)

    tokens: Dict[str, str] = {}

    for m in STAT_P_RE.finditer(prose):
        op = m.group(1)
        val = _normalize_num_str(m.group(2))
        tokens[f"stat:p{op}{val}"] = m.group(0).strip()

    for m in STAT_PARAM_RE.finditer(prose):
        var = m.group(1)
        val = _normalize_num_str(m.group(2))
        tokens[f"stat:{var}={val}"] = m.group(0).strip()

    for m in STAT_TF_RE.finditer(prose):
        fn = m.group(1)
        args = re.sub(r"\s+", "", m.group(2))
        val = _normalize_num_str(m.group(3))
        tokens[f"stat:{fn}({args})={val}"] = m.group(0).strip()

    for m in STAT_CI_RE.finditer(prose):
        val = _normalize_num_str(m.group(1))
        tokens[f"stat:{val}%CI"] = m.group(0).strip()

    for m in DIGIT_NUM_RE.finditer(prose):
        val = _normalize_num_str(m.group(1))
        pct = "%" if m.group(2) else ""
        key = f"num:{val}{pct}"
        display = f"{val}%" if pct else val
        tokens[key] = display

    for m in SPELLED_NUMBER_RE.finditer(prose):
        parsed = _parse_spelled_int(m.group(1))
        if parsed is not None and parsed >= 11:
            tokens[f"num:{parsed}"] = str(parsed)

    return tokens


def extract_fabrications(before_text: str, after_text: str) -> Dict[str, List[str]]:
    """Detect newly introduced temporal markers, proper-noun entities, and emotions."""
    before_prose = _mask_spans(
        before_text,
        [FENCED_CODE_RE, INLINE_CODE_RE, LATEX_MATH_RE, URL_RE, TEX_CITE_RE],
    )
    after_prose = _mask_spans(
        after_text,
        [FENCED_CODE_RE, INLINE_CODE_RE, LATEX_MATH_RE, URL_RE, TEX_CITE_RE, PLACEHOLDER_RE],
    )
    before_lower = before_prose.lower()

    temporal: List[str] = []
    seen_temp: Set[str] = set()
    for m in TEMPORAL_FABRICATION_RE.finditer(after_prose):
        phrase = _norm_ws(m.group(0))
        low = phrase.lower()
        if not re.search(rf"\b{re.escape(low)}\b", before_lower) and low not in seen_temp:
            seen_temp.add(low)
            temporal.append(phrase)

    emotions: List[str] = []
    seen_emo: Set[str] = set()
    for m in EMOTION_FABRICATION_RE.finditer(after_prose):
        phrase = _norm_ws(m.group(0))
        low = phrase.lower()
        if not re.search(rf"\b{re.escape(low)}\b", before_lower) and low not in seen_emo:
            seen_emo.add(low)
            emotions.append(phrase)

    entities: List[str] = []
    seen_ent: Set[str] = set()
    for line in after_prose.splitlines():
        if re.match(r"^\s*#{1,6}\s+", line):
            continue
        for m in PROPER_ENTITY_RE.finditer(line):
            words = m.group(1).split()
            while words and words[0] in ENTITY_LEAD_STOPWORDS:
                words.pop(0)
            if len(words) < 2:
                continue
            cand = " ".join(words)
            low = cand.lower()
            if low not in before_lower and low not in seen_ent:
                seen_ent.add(low)
                entities.append(cand)

    return {
        "temporal": sorted(temporal),
        "entities": sorted(entities),
        "emotions": sorted(emotions),
    }


def verify_texts(
    before_text: str,
    after_text: str,
    mode: str = "auto",
    ext: str = ".txt",
    max_after: Optional[float] = None,
    allow_placeholders: bool = False,
) -> Dict[str, Any]:
    """Compare before/after texts and return structured verification report."""
    resolved_mode = audit.detect_mode(before_text, ext) if mode == "auto" else mode
    before_audit = audit.audit_text(before_text, mode=resolved_mode, source="<before>", ext=ext)
    after_audit = audit.audit_text(after_text, mode=resolved_mode, source="<after>", ext=ext)

    before_idx = before_audit["slop_index"]
    after_idx = after_audit["slop_index"]
    delta = round(after_idx - before_idx, 2)
    reduction_pct = round(((before_idx - after_idx) / before_idx) * 100.0, 1) if before_idx > 0 else 0.0

    before_cites = extract_citations(before_text)
    after_cites = extract_citations(after_text)
    dropped_citations = sorted(before_cites[k] for k in before_cites if k not in after_cites)
    invented_citations = sorted(after_cites[k] for k in after_cites if k not in before_cites)

    before_nums = extract_numbers_and_stats(before_text)
    after_nums = extract_numbers_and_stats(after_text)
    dropped_numbers = sorted(before_nums[k] for k in before_nums if k not in after_nums)
    invented_numbers = sorted(after_nums[k] for k in after_nums if k not in before_nums)

    before_spans = extract_protected_spans(before_text)
    after_spans = extract_protected_spans(after_text)
    after_code_blob = "\n".join(after_spans["code_bodies"])
    dropped_code_or_math = sorted(
        span
        for span in before_spans["code_or_math"]
        if span not in after_spans["code_or_math"]
        and (
            not (span.startswith("`") or span.startswith("~"))
            or _strip_code_delimiters(span) not in after_code_blob
        )
    )
    dropped_urls = sorted(before_spans["urls"] - after_spans["urls"])
    dropped_acronyms = sorted(
        acr
        for acr in before_spans["acronyms"]
        if not re.search(rf"\b{re.escape(acr)}\b", after_text)
    )

    fabrications = extract_fabrications(before_text, after_text)
    placeholders_found = sorted({m.group(0) for m in PLACEHOLDER_RE.finditer(after_text)})

    before_words = before_audit["words"]
    after_words = after_audit["words"]
    word_ratio = round(after_words / before_words, 3) if before_words > 0 else 0.0
    warnings: List[str] = []
    if before_words > 0 and (word_ratio < 0.35 or word_ratio > 1.25):
        warnings.append(
            f"Word ratio {word_ratio:.2f} outside normal range [0.35, 1.25] ({before_words} -> {after_words} words)"
        )

    max_after_exceeded = max_after is not None and after_idx > max_after
    has_failures = any(
        [
            dropped_citations,
            invented_citations,
            dropped_numbers,
            invented_numbers,
            dropped_code_or_math,
            dropped_urls,
            dropped_acronyms,
            fabrications["temporal"],
            fabrications["entities"],
            fabrications["emotions"],
            max_after_exceeded,
        ]
    )
    status = "FAIL" if has_failures else "PASS"

    return {
        "status": status,
        "mode": resolved_mode,
        "before_index": before_idx,
        "after_index": after_idx,
        "delta": delta,
        "reduction_pct": reduction_pct,
        "before_words": before_words,
        "after_words": after_words,
        "word_ratio": word_ratio,
        "dropped_citations": dropped_citations,
        "invented_citations": invented_citations,
        "dropped_numbers": dropped_numbers,
        "invented_numbers": invented_numbers,
        "dropped_code_or_math": dropped_code_or_math,
        "dropped_urls": dropped_urls,
        "dropped_acronyms": dropped_acronyms,
        "fabricated_temporal": fabrications["temporal"],
        "fabricated_entities": fabrications["entities"],
        "fabricated_emotions": fabrications["emotions"],
        "placeholders_found": placeholders_found,
        "allow_placeholders": allow_placeholders,
        "max_after": max_after,
        "max_after_exceeded": max_after_exceeded,
        "warnings": warnings,
    }


def format_human_summary(res: Dict[str, Any]) -> str:
    fab_total = (
        len(res["fabricated_temporal"])
        + len(res["fabricated_entities"])
        + len(res["fabricated_emotions"])
    )
    lines = [
        f"VERIFICATION: {res['status']}",
        f"Mode: {res['mode']}",
        f"Slop Index: {res['before_index']:.2f} -> {res['after_index']:.2f} "
        f"(delta {res['delta']:+.2f}, {res['reduction_pct']:.1f}% reduction)",
        f"Words: {res['before_words']} -> {res['after_words']} (ratio {res['word_ratio']:.2f})",
        f"Citations: dropped={len(res['dropped_citations'])}, invented={len(res['invented_citations'])}",
        f"Numbers/Stats: dropped={len(res['dropped_numbers'])}, invented={len(res['invented_numbers'])}",
        f"Protected spans: dropped_code_or_math={len(res['dropped_code_or_math'])}, "
        f"dropped_urls={len(res['dropped_urls'])}, dropped_acronyms={len(res['dropped_acronyms'])}",
        f"Fabrication guard: {fab_total} flag(s)",
    ]
    if res["max_after_exceeded"]:
        lines.append(f"Threshold: FAIL (after_index {res['after_index']:.2f} > max_after {res['max_after']:.2f})")
    for label, key in (
        ("Dropped citations", "dropped_citations"),
        ("Invented citations", "invented_citations"),
        ("Dropped numbers", "dropped_numbers"),
        ("Invented numbers", "invented_numbers"),
        ("Dropped code/math", "dropped_code_or_math"),
        ("Dropped URLs", "dropped_urls"),
        ("Dropped acronyms", "dropped_acronyms"),
        ("Fabricated temporal", "fabricated_temporal"),
        ("Fabricated entities", "fabricated_entities"),
        ("Fabricated emotions", "fabricated_emotions"),
    ):
        if res[key]:
            lines.append(f"  {label}: {', '.join(res[key])}")
    for w in res["warnings"]:
        lines.append(f"Warning: {w}")
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="verify_edit.py",
        description="Verify an edited document preserves citations, stats, code/math, and facts.",
    )
    parser.add_argument("before_file", help="Path to original file")
    parser.add_argument("after_file", help="Path to edited file")
    parser.add_argument("--mode", choices=audit.VALID_MODES, default="auto", help="Writing mode")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--max-after", type=float, default=None, help="Fail if after_index > FLOAT")
    parser.add_argument("--allow-placeholders", action="store_true", help="Allow verification placeholders")

    args = parser.parse_args(argv)
    for p in (args.before_file, args.after_file):
        if not os.path.isfile(p):
            print(f"Error: file not found: {p}", file=sys.stderr)
            return 2

    try:
        before_text, before_ext = audit.read_input_file(args.before_file)
        after_text, _ = audit.read_input_file(args.after_file)
    except Exception as exc:
        print(f"Error reading input files: {exc}", file=sys.stderr)
        return 2

    res = verify_texts(
        before_text=before_text,
        after_text=after_text,
        mode=args.mode,
        ext=before_ext,
        max_after=args.max_after,
        allow_placeholders=args.allow_placeholders,
    )
    res["before_file"] = args.before_file
    res["after_file"] = args.after_file

    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(format_human_summary(res))

    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
