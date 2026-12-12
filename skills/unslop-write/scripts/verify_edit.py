#!/usr/bin/env python3
"""Edit verification gate: confirms slop reduction without dropping or fabricating facts."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

import audit  # noqa: E402

PLACEHOLDER_RE = re.compile(
    r"\[\[TODO(?::[^\]]*)?\]\]|\[(?:VERIFY|N\s*=\s*\?|X%|CITATION\s+NEEDED|PLACEHOLDER(?::[^\]]*)?)\]",
    re.IGNORECASE,
)

# Citations: BibTeX, natbib, BibLaTeX (including multi-group \cites{a}{b}, ICML \yrcite, ACL \citeyearpar/\citeposs)
TEX_CITE_RE = re.compile(
    r"\\(?:[Cc]ite|[Cc]itep|[Cc]itet|[Cc]iteauthor|[Cc]iteyear|[Cc]iteyearpar|[Cc]iteposs|[Cc]itenum"
    r"|[Aa]utocite|[Tt]extcite|[Pp]arencite|[Cc]itealp|[Cc]itealt|[Ff]ootcite|[Ff]ullcite|[Cc]ites"
    r"|[Ss]martcite|[Ss]upercite|yrcite)\*?"
    r"(?:\[[^\]]*\])*(?:\{[^}]+\})+"
)
TEX_BRACED_GROUP_RE = re.compile(r"\{([^}]+)\}")

# Bracketed Pandoc/Quarto citations ([@key], [@a; @b], [-@key], [see @key, p. 4])
PANDOC_CITE_BLOCK_RE = re.compile(
    r"(?<!\!)\[(?!\^)(?:[^\[\]\n]*?(?<![A-Za-z0-9._%+-])-?@[A-Za-z][A-Za-z0-9_:.#$%&\-+?<>~/]*[^\[\]\n]*)\](?![\(\[:])"
)
PANDOC_CITE_KEY_RE = re.compile(r"(?<![A-Za-z0-9._%+-])-?@([A-Za-z][A-Za-z0-9_:.#$%&\-+?<>~/]*)")

# scientific-writing provenance tags ([claim:C001], [evidence:E001,E002])
PROVENANCE_CLAIM_RE = re.compile(r"\[claim:([A-Za-z0-9_-]+)\]", re.IGNORECASE)
PROVENANCE_EVIDENCE_RE = re.compile(r"\[evidence:([A-Za-z0-9_,\s-]+)\]", re.IGNORECASE)
PROVENANCE_TAG_RE = re.compile(
    r"\[(?:claim:[A-Za-z0-9_-]+|evidence:[A-Za-z0-9_,\s-]+)\]",
    re.IGNORECASE,
)

# Markdown footnotes [^1] (excluding definitions [^1]: ...)
MD_FOOTNOTE_RE = re.compile(r"\[\^([A-Za-z0-9_-]+)\](?!:)")

# Bracket author-year: [Smith, 2024] or [Smith et al., 2024]
BRACKET_AY_CITE_RE = re.compile(
    r"\[([A-Z][A-Za-z'’\-]+(?:\s+(?:et\s+al\.|&\s*[A-Z][A-Za-z'’\-]+|and\s+[A-Z][A-Za-z'’\-]+))?,\s*(?:19|20)\d{2}[a-z]?)\](?![\(\[:])"
)

# Numeric bracket citations: [1], [2, 3], [1-4] (ignore markdown links [text](url))
NUMERIC_BRACKET_CITE_RE = re.compile(
    r"(?<!\!)\[(\d+(?:\s*[-\u2013\u2014]\s*\d+)?(?:\s*,\s*\d+(?:\s*[-\u2013\u2014]\s*\d+)?)*)\](?![\(\[:])"
)

SURNAME_PARTICLE_RE = r"(?:(?:van|von|de|del|della|der|di|du|la|le|st\.?)\s+)*[A-Z][A-Za-z'’\-]+"
PAREN_CITE_BLOCK_RE = re.compile(
    r"\(("
    r"(?:(?:see|e\.g\.|i\.e\.|cf\.|compare|also|especially),?\s+)*"
    rf"{SURNAME_PARTICLE_RE}"
    r"(?:\s+(?:et\s+al\.|&\s*"
    rf"{SURNAME_PARTICLE_RE}"
    r"|and\s+"
    rf"{SURNAME_PARTICLE_RE}"
    r"))?"
    rf"(?:,\s*(?:&\s*|and\s+)?{SURNAME_PARTICLE_RE})*"
    r",?\s+(?:19|20)\d{2}[a-z]?(?:[^)]*))\)"
)
NARRATIVE_CITE_RE = re.compile(
    rf"\b({SURNAME_PARTICLE_RE})"
    r"(?:"
    r"\s+et\s+al\."
    rf"|\s+(?:&|and)\s+{SURNAME_PARTICLE_RE}"
    rf"|,\s*{SURNAME_PARTICLE_RE}(?:,\s*(?:&|and)\s+{SURNAME_PARTICLE_RE})+"
    rf"|,\s*(?:&|and)\s+{SURNAME_PARTICLE_RE}"
    r")?"
    r"\s+\(((?:19|20)\d{2}[a-z]?)\)"
)

NON_AUTHOR_WORDS = {
    "in", "on", "at", "by", "for", "from", "since", "until", "after", "before",
    "during", "between", "figure", "table", "section", "chapter", "equation",
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december", "see", "also", "compare",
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

TEMPORAL_PHRASE_RE = re.compile(
    r"\b(?:"
    r"yesterday"
    r"|last\s+(?:week|month|quarter|year|night|monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
    r"|this\s+(?:morning|afternoon|evening|week|month|quarter|year)"
    r"|earlier\s+today"
    r"|the\s+other\s+day"
    r"|\d+\s+(?:days?|weeks?|months?|years?)\s+ago"
    r"|(?:a\s+few|two|three|four|five|six)\s+(?:days?|weeks?|months?|years?)\s+ago"
    r"|monday|tuesday|wednesday|thursday|friday|saturday|sunday"
    r")\b",
    re.IGNORECASE,
)
MONTH_RE = re.compile(
    r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\b"
    r"|\b(?:Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\."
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
MID_SENTENCE_PROPER_RE = re.compile(r"(?<=[a-z,;])\s+([A-Z][a-z]{2,24})\b")
ALL_CAPS_ACRONYM_RE = re.compile(r"\b([A-Z]{2,6})\b")

ENTITY_LEAD_STOPWORDS = {
    "The", "A", "An", "In", "On", "At", "For", "To", "By", "With", "From", "As",
    "It", "This", "That", "These", "Those", "We", "Our", "You", "Your", "They", "Their",
    "When", "While", "If", "But", "And", "Or", "However", "Therefore", "Moreover",
    "Furthermore", "Additionally", "After", "Before", "During", "Since", "Although",
    "Because", "Table", "Figure", "Section", "Chapter", "Equation", "Appendix",
    "Note", "See", "Here", "There", "Now", "Then", "First", "Second", "Third",
    "Next", "Finally", "Using", "Running", "Testing", "Building", "Creating",
    "Writing", "Reading", "Parsing", "Checking", "Loading", "Saving", "Adding",
    "Removing", "Fixing", "Updating", "Comparing", "Measuring", "Evaluating",
    "Configuring", "Installing", "Deploying", "Enabling", "Disabling", "Following",
    "Given", "Unlike", "Without", "Across", "Within", "Through", "Every", "Each",
    "Some", "Many", "Most", "Both", "All", "No", "Not", "Only", "Even", "Still", "Just",
}

STANDARD_ACRONYMS = ROMAN_NUMERALS | {
    "CI", "SD", "IQR", "OR", "HR", "RR", "ANOVA", "MB", "GB", "KB", "TB", "MS",
    "HZ", "CLI", "API", "URL", "JSON", "PDF", "AI", "US", "UK", "EU", "OK",
    "AM", "PM", "PASS", "FAIL", "RFC", "PEP", "SDK", "ADR", "ML", "NLP", "UI",
}

SMALL_SPELLED = {
    "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}
ONES_11_19 = {
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
}
TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
UNIT_ONE_TO_NINE = {"one": 1, **SMALL_SPELLED}

SPELLED_NUMBER_RE = re.compile(
    r"\b("
    r"(?:two|three|four|five|six|seven|eight|nine|ten)"
    r"|(?:eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen)"
    r"|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:[-\s]+(?:one|two|three|four|five|six|seven|eight|nine))?"
    r"|(?:one|two|three|four|five|six|seven|eight|nine)\s+(?:hundred|thousand)"
    r")\b",
    re.IGNORECASE,
)

UNIT_ALIASES = {
    "%": "%",
    "percent": "%",
    "ms": "ms",
    "millisecond": "ms",
    "milliseconds": "ms",
    "s": "s",
    "sec": "s",
    "secs": "s",
    "second": "s",
    "seconds": "s",
    "min": "min",
    "mins": "min",
    "minute": "min",
    "minutes": "min",
    "h": "h",
    "hr": "h",
    "hrs": "h",
    "hour": "h",
    "hours": "h",
    "kb": "kb",
    "mb": "mb",
    "gb": "gb",
    "tb": "tb",
    "hz": "hz",
    "khz": "khz",
    "mhz": "mhz",
    "ghz": "ghz",
    "mm": "mm",
    "cm": "cm",
    "km": "km",
    "mg": "mg",
    "kg": "kg",
    "ml": "ml",
    "ppm": "ppm",
    "ppb": "ppb",
    "bps": "bps",
    "kbps": "kbps",
    "mbps": "mbps",
}
UNIT_PATTERN = "|".join(sorted((re.escape(k) for k in UNIT_ALIASES if k != "%"), key=len, reverse=True))

STAT_P_RE = re.compile(r"\bp\s*([<>≤≥=]{1,2})\s*(0?\.\d+)\b", re.IGNORECASE)
STAT_PARAM_RE = re.compile(r"\b(n|N|df|SD|IQR|R\^2|R²|r|d|z)\s*=\s*([-+]?\d+(?:\.\d+)?)\b")
STAT_TF_RE = re.compile(r"\b([tF])\s*\(([^)]+)\)\s*=\s*([-+]?\d+(?:\.\d+)?)\b")
STAT_CI_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:\\?%|percent)\s*CI\b", re.IGNORECASE)
SCI_NUM_RE = re.compile(r"(?<![A-Za-z0-9_.\-\u2013])([-+]?\d+(?:\.\d+)?[eE][-+]?\d+)\b")
DIGIT_NUM_RE = re.compile(
    rf"(?<![A-Za-z0-9_.\-\u2013])([-+])?(\d+(?:,\d{{3}})*(?:\.\d+)?)(?:\s*(\\?%|\b(?:{UNIT_PATTERN})\b))?",
    re.IGNORECASE,
)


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


def strip_non_content_for_verify(text: str, is_tex: bool) -> str:
    """Strip YAML frontmatter, ignore directives, and LaTeX % comments before invariant extraction."""
    lines = text.splitlines()
    start_idx = 0
    if lines and lines[0].strip() == "---" and not is_tex:
        for j in range(1, min(len(lines), 80)):
            if lines[j].strip() in ("---", "..."):
                start_idx = j + 1
                break

    out_lines: List[str] = []
    in_ignore = False
    for idx in range(start_idx, len(lines)):
        line = lines[idx]
        if audit.IGNORE_START_HTML_RE.search(line) or audit.IGNORE_START_TEX_RE.search(line):
            in_ignore = True
            continue
        if audit.IGNORE_END_HTML_RE.search(line) or audit.IGNORE_END_TEX_RE.search(line):
            in_ignore = False
            continue
        if in_ignore:
            continue
        if is_tex or line.lstrip().startswith("%"):
            line = audit._strip_tex_comment(line)
        out_lines.append(line)
    return "\n".join(out_lines)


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


def extract_provenance_tags(text: str) -> Dict[str, str]:
    """Extract scientific-writing provenance markers ([claim:C###], [evidence:E###,...])."""
    clean_text = _mask_spans(text, [FENCED_CODE_RE, INLINE_CODE_RE, URL_RE])
    tags: Dict[str, str] = {}
    for m in PROVENANCE_CLAIM_RE.finditer(clean_text):
        cid = m.group(1).strip()
        if cid:
            tags[f"claim:{cid}"] = f"[claim:{cid}]"
    for m in PROVENANCE_EVIDENCE_RE.finditer(clean_text):
        for part in m.group(1).split(","):
            eid = part.strip()
            if eid:
                tags[f"evidence:{eid}"] = f"[evidence:{eid}]"
    return tags


def extract_citations(text: str) -> Dict[str, str]:
    """Return mapping canonical_key -> display_label for all citations."""
    clean_text = _mask_spans(
        text,
        [FENCED_CODE_RE, INLINE_CODE_RE, URL_RE, PLACEHOLDER_RE, PROVENANCE_TAG_RE],
    )
    citations: Dict[str, str] = {}

    for m in TEX_CITE_RE.finditer(clean_text):
        for grp in TEX_BRACED_GROUP_RE.finditer(m.group(0)):
            for key in grp.group(1).split(","):
                k = key.strip()
                if k:
                    citations[f"tex:{k}"] = f"\\cite{{{k}}}"

    for m in PANDOC_CITE_BLOCK_RE.finditer(clean_text):
        for km in PANDOC_CITE_KEY_RE.finditer(m.group(0)):
            k = km.group(1).rstrip(".,;:!?)")
            if k:
                citations[f"pandoc:{k}"] = f"[@{k}]"

    # Mask Pandoc citation blocks before bracket author-year / numeric patterns
    clean_text = _mask_spans(clean_text, [PANDOC_CITE_BLOCK_RE])

    for m in MD_FOOTNOTE_RE.finditer(clean_text):
        fn = m.group(1)
        citations[f"fn:{fn}"] = f"[^{fn}]"

    for m in BRACKET_AY_CITE_RE.finditer(clean_text):
        inner = m.group(1).strip()
        seg_m = re.match(r"^([A-Z][A-Za-z'’\-]+).*?((?:19|20)\d{2}[a-z]?)\b", inner)
        if seg_m and seg_m.group(1).lower() not in NON_AUTHOR_WORDS:
            citations[f"ay:{seg_m.group(1).lower()}:{seg_m.group(2)}"] = f"[{inner}]"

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
            seg = re.sub(r"^(?:see|e\.g\.|i\.e\.|cf\.|compare|also|especially),?\s+", "", seg.strip(), flags=re.IGNORECASE)
            seg_m = re.match(rf"^({SURNAME_PARTICLE_RE}).*?((?:19|20)\d{{2}}[a-z]?)\b", seg)
            if seg_m:
                author = seg_m.group(1).split()[-1]
                if author.lower() not in NON_AUTHOR_WORDS:
                    year = seg_m.group(2)
                    citations[f"ay:{author.lower()}:{year}"] = f"({seg})"

    for m in NARRATIVE_CITE_RE.finditer(clean_text):
        author = m.group(1).split()[-1]
        if author.lower() not in NON_AUTHOR_WORDS:
            year = m.group(2)
            key = f"ay:{author.lower()}:{year}"
            citations.setdefault(key, f"{m.group(1)} ({year})")

    return citations


def _parse_spelled_int(phrase: str) -> Optional[int]:
    p = phrase.lower().strip()
    if p in SMALL_SPELLED:
        return SMALL_SPELLED[p]
    if p in ONES_11_19:
        return ONES_11_19[p]
    parts = re.split(r"[-\s]+", p)
    if len(parts) == 1 and parts[0] in TENS:
        return TENS[parts[0]]
    if len(parts) == 2 and parts[0] in TENS and parts[1] in UNIT_ONE_TO_NINE:
        return TENS[parts[0]] + UNIT_ONE_TO_NINE[parts[1]]
    if len(parts) == 2 and parts[0] in UNIT_ONE_TO_NINE:
        if parts[1] == "hundred":
            return UNIT_ONE_TO_NINE[parts[0]] * 100
        if parts[1] == "thousand":
            return UNIT_ONE_TO_NINE[parts[0]] * 1000
    return None


def _normalize_num_str(raw: str, strict_sigfigs: bool) -> str:
    cleaned = raw.replace(",", "")
    sign = ""
    if cleaned.startswith(("+", "-")):
        sign = cleaned[0]
        cleaned = cleaned[1:]
    if cleaned.startswith("."):
        cleaned = "0" + cleaned
    if not strict_sigfigs and "." in cleaned:
        cleaned = cleaned.rstrip("0").rstrip(".") or "0"
    return f"{sign}{cleaned}"


def extract_numbers_and_stats(text: str, mode: str = "research") -> Tuple[Counter[str], Dict[str, str]]:
    """Return (Counter of canonical tokens, canonical -> display_label)."""
    strict_sigfigs = mode in ("research", "technical")
    masked = _mask_spans(
        text,
        [
            FENCED_CODE_RE,
            INLINE_CODE_RE,
            LATEX_MATH_RE,
            URL_RE,
            PLACEHOLDER_RE,
            TEX_CITE_RE,
            PANDOC_CITE_BLOCK_RE,
            PROVENANCE_TAG_RE,
            MD_FOOTNOTE_RE,
            BRACKET_AY_CITE_RE,
            NUMERIC_BRACKET_CITE_RE,
            PAREN_CITE_BLOCK_RE,
            NARRATIVE_CITE_RE,
        ],
    )
    lines_cleaned: List[str] = []
    for line in masked.splitlines():
        if re.match(r"^\s*#{1,6}\s+", line):
            line = re.sub(r"^\s*#{1,6}\s+", "", line)
        line = re.sub(r"^\s*\d+\.\s+", "", line)
        lines_cleaned.append(line)
    prose = "\n".join(lines_cleaned)

    counts: Counter[str] = Counter()
    labels: Dict[str, str] = {}

    def add_tok(key: str, display: str) -> None:
        counts[key] += 1
        labels.setdefault(key, display)

    # Track stat spans so DIGIT_NUM_RE doesn't double-count the exact stat numbers differently
    for m in STAT_P_RE.finditer(prose):
        op = m.group(1)
        val = _normalize_num_str(m.group(2), strict_sigfigs)
        add_tok(f"stat:p{op}{val}", m.group(0).strip())

    for m in STAT_PARAM_RE.finditer(prose):
        var = m.group(1)
        val = _normalize_num_str(m.group(2), strict_sigfigs)
        add_tok(f"stat:{var}={val}", m.group(0).strip())

    for m in STAT_TF_RE.finditer(prose):
        fn = m.group(1)
        args = re.sub(r"\s+", "", m.group(2))
        val = _normalize_num_str(m.group(3), strict_sigfigs)
        add_tok(f"stat:{fn}({args})={val}", m.group(0).strip())

    for m in STAT_CI_RE.finditer(prose):
        val = _normalize_num_str(m.group(1), strict_sigfigs)
        add_tok(f"stat:{val}%CI", m.group(0).strip().replace(r"\%", "%"))

    # Mask statistical expressions before general number extraction so stat numbers aren't double-counted
    prose_non_stat = _mask_spans(prose, [STAT_P_RE, STAT_PARAM_RE, STAT_TF_RE, STAT_CI_RE])

    for m in SCI_NUM_RE.finditer(prose_non_stat):
        raw_sci = m.group(1).lower()
        add_tok(f"sci:{raw_sci}", m.group(1))

    prose_non_sci = _mask_spans(prose_non_stat, [SCI_NUM_RE])

    for m in DIGIT_NUM_RE.finditer(prose_non_sci):
        sign = m.group(1) or ""
        val = _normalize_num_str(sign + m.group(2), strict_sigfigs)
        raw_unit = m.group(3)
        if raw_unit:
            u_clean = raw_unit.replace("\\", "").lower()
            unit = UNIT_ALIASES.get(u_clean, u_clean)
            if unit == "%":
                add_tok(f"num:{val}%", f"{val}%")
            else:
                add_tok(f"unit:{val}:{unit}", f"{val} {unit}")
        else:
            add_tok(f"num:{val}", val)

    for m in SPELLED_NUMBER_RE.finditer(prose_non_sci):
        parsed = _parse_spelled_int(m.group(1))
        if parsed is not None:
            add_tok(f"num:{parsed}", str(parsed))

    return counts, labels


def _counter_diff_list(a: Counter[str], b: Counter[str], labels: Dict[str, str]) -> List[str]:
    diff = a - b
    out: List[str] = []
    for k in sorted(diff):
        out.extend([labels.get(k, k)] * diff[k])
    return out


def extract_fabrications(before_text: str, after_text: str) -> Dict[str, List[str]]:
    """Detect newly introduced temporal markers, proper-noun entities/acronyms, and emotions."""
    before_prose = _mask_spans(
        before_text,
        [FENCED_CODE_RE, INLINE_CODE_RE, LATEX_MATH_RE, URL_RE, TEX_CITE_RE, PANDOC_CITE_BLOCK_RE, PROVENANCE_TAG_RE],
    )
    after_prose = _mask_spans(
        after_text,
        [FENCED_CODE_RE, INLINE_CODE_RE, LATEX_MATH_RE, URL_RE, TEX_CITE_RE, PANDOC_CITE_BLOCK_RE, PROVENANCE_TAG_RE, PLACEHOLDER_RE],
    )
    before_lower = before_prose.lower()
    before_words_lower = set(re.findall(r"[a-z]+", before_lower))
    before_acronyms = set(ALL_CAPS_ACRONYM_RE.findall(before_prose))

    temporal: List[str] = []
    seen_temp: Set[str] = set()
    for pat in (TEMPORAL_PHRASE_RE, MONTH_RE):
        for m in pat.finditer(after_prose):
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
        # Multi-word proper nouns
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
        # Mid-sentence single proper nouns (skip months/weekdays already checked under temporal)
        for m in MID_SENTENCE_PROPER_RE.finditer(line):
            word = m.group(1)
            low = word.lower()
            if (
                word not in ENTITY_LEAD_STOPWORDS
                and not MONTH_RE.fullmatch(word)
                and not TEMPORAL_PHRASE_RE.fullmatch(word)
                and low not in before_words_lower
                and low not in seen_ent
            ):
                # Avoid double-reporting if part of an already caught multi-word entity
                if not any(low in e.lower().split() for e in entities):
                    seen_ent.add(low)
                    entities.append(word)

    # Newly introduced ALL-CAPS acronyms absent from before
    for m in ALL_CAPS_ACRONYM_RE.finditer(after_prose):
        acr = m.group(1)
        if acr in STANDARD_ACRONYMS or acr in before_acronyms:
            continue
        if acr.lower() not in seen_ent:
            seen_ent.add(acr.lower())
            entities.append(acr)

    return {
        "temporal": sorted(temporal),
        "entities": sorted(entities),
        "emotions": sorted(emotions),
    }


def _check_profile_drift(after_audit: Dict[str, Any], profile: Dict[str, Any]) -> List[str]:
    warnings: List[str] = []
    sents = after_audit["sentences"]
    words = after_audit["words"]
    if sents > 0 and words > 0 and profile.get("median_sentence_words", 0) > 0:
        mean_sw = words / sents
        target_sw = float(profile["median_sentence_words"])
        if mean_sw < target_sw * 0.5 or mean_sw > target_sw * 1.6:
            warnings.append(
                f"Profile drift: mean sentence length {mean_sw:.1f}w diverges from profile median {target_sw:.1f}w"
            )
    s_range = profile.get("sentence_cv_range")
    if isinstance(s_range, list) and len(s_range) == 2 and sents >= 4:
        scv = float(after_audit["sentence_length_cv"])
        if scv < float(s_range[0]) * 0.8 or scv > float(s_range[1]) * 1.25:
            warnings.append(
                f"Profile drift: sentence CV {scv:.3f} outside calibrated range [{s_range[0]}, {s_range[1]}]"
            )
    p_range = profile.get("paragraph_cv_range")
    if isinstance(p_range, list) and len(p_range) == 2 and after_audit["paragraphs"] >= 3:
        pcv = float(after_audit["paragraph_length_cv"])
        if pcv < float(p_range[0]) * 0.8 or pcv > float(p_range[1]) * 1.25:
            warnings.append(
                f"Profile drift: paragraph CV {pcv:.3f} outside calibrated range [{p_range[0]}, {p_range[1]}]"
            )
    med_em = float(profile.get("median_em_dash_per_1k", 0.0))
    if float(after_audit["em_dash_per_1k"]) > med_em + 4.0:
        warnings.append(
            f"Profile drift: em-dash/1k {after_audit['em_dash_per_1k']:.2f} exceeds profile median {med_em:.2f} + 4.0"
        )
    return warnings


def verify_texts(
    before_text: str,
    after_text: str,
    mode: str = "auto",
    ext: str = ".txt",
    max_after: Optional[float] = None,
    allow_placeholders: bool = False,
    fail_on_placeholders: bool = False,
    ignore_word_ratio: bool = False,
    profile: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Compare before/after texts and return structured verification report."""
    is_tex = ext == ".tex"
    resolved_mode = audit.detect_mode(before_text, ext) if mode == "auto" else mode
    before_audit = audit.audit_text(before_text, mode=resolved_mode, source="<before>", ext=ext)
    after_audit = audit.audit_text(after_text, mode=resolved_mode, source="<after>", ext=ext)

    before_clean = strip_non_content_for_verify(before_text, is_tex)
    after_clean = strip_non_content_for_verify(after_text, is_tex)

    before_idx = before_audit["slop_index"]
    after_idx = after_audit["slop_index"]
    delta = round(after_idx - before_idx, 2)
    reduction_pct = round(((before_idx - after_idx) / before_idx) * 100.0, 1) if before_idx > 0 else 0.0

    before_cites = extract_citations(before_clean)
    after_cites = extract_citations(after_clean)
    dropped_citations = sorted(before_cites[k] for k in before_cites if k not in after_cites)
    invented_citations = sorted(after_cites[k] for k in after_cites if k not in before_cites)

    before_prov = extract_provenance_tags(before_clean)
    after_prov = extract_provenance_tags(after_clean)
    dropped_provenance_tags = sorted(before_prov[k] for k in before_prov if k not in after_prov)
    invented_provenance_tags = sorted(after_prov[k] for k in after_prov if k not in before_prov)

    before_nums, before_num_labels = extract_numbers_and_stats(before_clean, mode=resolved_mode)
    after_nums, after_num_labels = extract_numbers_and_stats(after_clean, mode=resolved_mode)
    dropped_numbers = _counter_diff_list(before_nums, after_nums, before_num_labels)
    invented_numbers = _counter_diff_list(after_nums, before_nums, after_num_labels)

    before_spans = extract_protected_spans(before_clean)
    after_spans = extract_protected_spans(after_clean)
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
        if not re.search(rf"\b{re.escape(acr)}\b", after_clean)
    )

    fabrications = extract_fabrications(before_clean, after_clean)

    before_ph = Counter(m.group(0) for m in PLACEHOLDER_RE.finditer(before_clean))
    after_ph = Counter(m.group(0) for m in PLACEHOLDER_RE.finditer(after_clean))
    placeholders_found = sorted(after_ph.keys())
    new_placeholders = sorted((after_ph - before_ph).elements())
    if allow_placeholders:
        disallowed_placeholders = []
    elif fail_on_placeholders:
        disallowed_placeholders = sorted(after_ph.elements())
    else:
        disallowed_placeholders = new_placeholders

    before_words = before_audit["words"]
    after_words = after_audit["words"]
    word_ratio = round(after_words / before_words, 3) if before_words > 0 else 0.0
    warnings: List[str] = []
    word_ratio_violation = False
    if before_words > 0 and (word_ratio < 0.35 or word_ratio > 1.25):
        msg = f"Word ratio {word_ratio:.2f} outside normal range [0.35, 1.25] ({before_words} -> {after_words} words)"
        warnings.append(msg)
        if before_words >= 30 and not ignore_word_ratio:
            word_ratio_violation = True

    if profile:
        warnings.extend(_check_profile_drift(after_audit, profile))

    max_after_exceeded = max_after is not None and after_idx > max_after
    has_failures = any(
        [
            dropped_citations,
            invented_citations,
            dropped_provenance_tags,
            invented_provenance_tags,
            dropped_numbers,
            invented_numbers,
            dropped_code_or_math,
            dropped_urls,
            dropped_acronyms,
            fabrications["temporal"],
            fabrications["entities"],
            fabrications["emotions"],
            disallowed_placeholders,
            word_ratio_violation,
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
        "word_ratio_violation": word_ratio_violation,
        "dropped_citations": dropped_citations,
        "invented_citations": invented_citations,
        "dropped_provenance_tags": dropped_provenance_tags,
        "invented_provenance_tags": invented_provenance_tags,
        "dropped_numbers": dropped_numbers,
        "invented_numbers": invented_numbers,
        "dropped_code_or_math": dropped_code_or_math,
        "dropped_urls": dropped_urls,
        "dropped_acronyms": dropped_acronyms,
        "fabricated_temporal": fabrications["temporal"],
        "fabricated_entities": fabrications["entities"],
        "fabricated_emotions": fabrications["emotions"],
        "placeholders_found": placeholders_found,
        "disallowed_placeholders": disallowed_placeholders,
        "allow_placeholders": allow_placeholders,
        "fail_on_placeholders": fail_on_placeholders,
        "ignore_word_ratio": ignore_word_ratio,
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
    if res["word_ratio_violation"]:
        lines.append(f"Word ratio: FAIL (ratio {res['word_ratio']:.2f} outside [0.35, 1.25])")
    for label, key in (
        ("Dropped citations", "dropped_citations"),
        ("Invented citations", "invented_citations"),
        ("Dropped provenance tags", "dropped_provenance_tags"),
        ("Invented provenance tags", "invented_provenance_tags"),
        ("Dropped numbers", "dropped_numbers"),
        ("Invented numbers", "invented_numbers"),
        ("Dropped code/math", "dropped_code_or_math"),
        ("Dropped URLs", "dropped_urls"),
        ("Dropped acronyms", "dropped_acronyms"),
        ("Fabricated temporal", "fabricated_temporal"),
        ("Fabricated entities", "fabricated_entities"),
        ("Fabricated emotions", "fabricated_emotions"),
        ("Disallowed placeholders", "disallowed_placeholders"),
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
    parser.add_argument("--allow-placeholders", action="store_true", help="Allow newly inserted verification placeholders")
    parser.add_argument(
        "--fail-on-placeholders",
        action="store_true",
        help="Fail if any placeholder remains in the edited file (including pre-existing ones)",
    )
    parser.add_argument("--ignore-word-ratio", action="store_true", help="Do not fail on word_ratio outside [0.35, 1.25]")
    parser.add_argument("--profile", default=None, help="Optional voice-profile.json path for cadence drift warnings")

    args = parser.parse_args(argv)
    if args.allow_placeholders and args.fail_on_placeholders:
        print("Error: --allow-placeholders cannot be combined with --fail-on-placeholders.", file=sys.stderr)
        return 2
    for p in (args.before_file, args.after_file):
        if not os.path.isfile(p):
            print(f"Error: file not found: {p}", file=sys.stderr)
            return 2

    profile_data: Optional[Dict[str, Any]] = None
    if args.profile is not None:
        if not os.path.isfile(args.profile):
            print(f"Error: profile not found: {args.profile}", file=sys.stderr)
            return 2
        try:
            with open(args.profile, "r", encoding="utf-8") as pf:
                profile_data = json.load(pf)
        except Exception as exc:
            print(f"Error reading profile {args.profile}: {exc}", file=sys.stderr)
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
        fail_on_placeholders=args.fail_on_placeholders,
        ignore_word_ratio=args.ignore_word_ratio,
        profile=profile_data,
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
