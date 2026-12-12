#!/usr/bin/env python3
"""Section-aware manuscript auditor and sub-skill router (Python 3.9+ stdlib)."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

import audit  # noqa: E402

ROLE_TO_SUBSKILL = {
    "abstract": "unslop-abstract-title",
    "introduction": "unslop-introduction",
    "literature_review": "unslop-literature-review",
    "methods": "unslop-methods-results",
    "results": "unslop-methods-results",
    "discussion": "unslop-discussion-limitations",
    "rebuttal": "unslop-peer-review-rebuttal",
    "references": "unslop-citation-integrity",
    "technical_doc": "unslop-technical-docs",
    "general": "unslop-write",
}

SCHOLARLY_ROLES = {
    "abstract",
    "introduction",
    "literature_review",
    "methods",
    "results",
    "discussion",
    "rebuttal",
    "references",
}

TEX_HEADING_CMD_RE = re.compile(r"^\s*\\(chapter|section|subsection|subsubsection)\*?(?:\[[^\]]*\])?\{")
TEX_BEGIN_ABSTRACT_RE = re.compile(r"^\s*\\begin\{abstract\}")
TEX_END_ABSTRACT_RE = re.compile(r"\\end\{abstract\}")
MD_HEADING_RE = re.compile(r"^\s{0,3}(#{1,4})\s+(.+?)\s*#*\s*$")
FENCE_OPEN_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")

# Structural check patterns
ABSTRACT_FRAMING_RE = re.compile(
    r"\b(?:in\s+recent\s+years|over\s+the\s+past\s+decade|has\s+become\s+increasingly|plays\s+a)\b",
    re.IGNORECASE,
)
INTRO_WARMUP_RE = re.compile(
    r"\b(?:in\s+recent\s+years|over\s+the\s+past\s+decade|since\s+the\s+advent\s+of|since\s+the\s+dawn\s+of|has\s+transformed\s+every)\b",
    re.IGNORECASE,
)
INTRO_GAP_SIGNAL_RE = re.compile(
    r"\b(?:however|yet|remains|gap|limitation|limitations|lack|lacks|we\s+propose|we\s+present|we\s+evaluate"
    r"|this\s+paper|this\s+study|research\s+question|objective|objectives|hypothesis|hypotheses)\b",
    re.IGNORECASE,
)
LIT_AUTHOR_OPENER_RE = re.compile(
    r"^\s*[A-Z][A-Za-z'’\-]+(?:\s+(?:and|&)\s+[A-Z][A-Za-z'’\-]+)?\s*"
    r"(?:et\s+al\.?\s*)?(?:\((?:19|20)\d{2}[a-z]?\)|\[\d+(?:[,\-\u2013]\s*\d+)*\]|~?\\cite[a-z]*\*?(?:\[[^\]]*\])*\{[^}]+\})"
)
METHODS_PADDING_RE = re.compile(
    r"\b(?:"
    r"is\s+a\s+widely\s+used\s+(?:algorithm|method|technique)"
    r"|is\s+a\s+popular\s+(?:machine\s+learning|statistical)\s+(?:algorithm|method|technique)"
    r"|is\s+a\s+statistical\s+technique\s+used\s+to"
    r")\b",
    re.IGNORECASE,
)
DISCUSSION_FUTURE_RE = re.compile(
    r"\bfuture\s+(?:work|studies|research)\s+should\s+(?:explore|investigate|consider|examine)\s+"
    r"(?:larger|more\s+diverse|additional|broader)\s+(?:datasets|samples|populations)\b",
    re.IGNORECASE,
)
CAUSAL_OVERCLAIM_RE = re.compile(
    r"\b(?:proves\s+that|definitively\s+demonstrates|establishes\s+causality|confirms\s+that\s+[^.!?]{1,80}?\bcauses)\b",
    re.IGNORECASE,
)
OBSERVATIONAL_CONTEXT_RE = re.compile(
    r"\b(?:correlat[a-z]*|observational|cross-sectional|associated\s+with|retrospective)\b",
    re.IGNORECASE,
)
REBUTTAL_SYCOPHANCY_RE = re.compile(
    r"\bthank\s+you\s+for\s+(?:this|your)\s+(?:insightful|thought-provoking|excellent|wonderful|valuable)\s+"
    r"(?:comment|suggestion|feedback|question)\b",
    re.IGNORECASE,
)

TERMINOLOGY_FAMILIES: Dict[str, Tuple[str, ...]] = {
    "study_population": ("participants", "subjects", "respondents", "learners"),
    "student_cohort": ("students", "pupils", "learners", "trainees"),
    "clinician_group": ("physicians", "clinicians", "doctors", "practitioners"),
    "instrument_type": ("questionnaire", "survey", "inventory"),
}


@dataclass
class Section:
    title: str
    level: int
    start_line: int
    text: str
    words: int
    role: str = "general"
    subskill: str = "unslop-write"


def _clean_heading_title(title: str) -> str:
    cleaned = re.sub(r"\\[A-Za-z]+\*?\{([^}]*)\}", r"\1", title)
    cleaned = re.sub(r"[`*_~{}]", "", cleaned)
    cleaned = re.sub(r"^\s*(?:\d+(?:\.\d+)*\.?|[IVXLC]+\.)\s+", "", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


BACKMATTER_GENERAL_RE = re.compile(
    r"\b(?:supplementary\s+materials?|supporting\s+information|declarations?|appendi(?:x|ces)"
    r"|acknowledg(?:e)?ments?|competing\s+interests?|conflicts?\s+of\s+interest"
    r"|author\s+contributions?|funding|ethics(?:\s+statement)?|data\s+availability|code\s+availability)\b",
    re.IGNORECASE,
)


def classify_section_with_strength(title: str, text: str) -> Tuple[str, str, str]:
    """Deterministically map a section title/text to (role, subskill, strength)."""
    t = _clean_heading_title(title).lower()
    _ = text  # signature preserved for deterministic classification

    if re.search(r"\babstract\b", t):
        return ("abstract", ROLE_TO_SUBSKILL["abstract"], "strong")

    if re.search(r"\b(?:response\s+to\s+reviewers?|rebuttal|cover\s+letter|peer\s+review|reviewer)\b", t):
        return ("rebuttal", ROLE_TO_SUBSKILL["rebuttal"], "strong")

    if re.search(r"\b(?:references|bibliography|works\s+cited)\b", t):
        return ("references", ROLE_TO_SUBSKILL["references"], "strong")

    if BACKMATTER_GENERAL_RE.search(t):
        return ("general", ROLE_TO_SUBSKILL["general"], "strong")

    if re.search(r"\b(?:related\s+work|literature\s+review|prior\s+work|state\s+of\s+the\s+art|chapter\s+2)\b", t):
        return ("literature_review", ROLE_TO_SUBSKILL["literature_review"], "strong")

    if re.search(r"\b(?:introduction|background|problem\s+statement|motivation|chapter\s+1)\b", t):
        return ("introduction", ROLE_TO_SUBSKILL["introduction"], "strong")

    if re.search(
        r"\b(?:installation|usage|quickstart|api|architecture|configuration|rfc|adr|postmortem|cli)\b",
        t,
    ):
        return ("technical_doc", ROLE_TO_SUBSKILL["technical_doc"], "strong")

    if re.search(
        r"\b(?:experimental\s+setup|materials\s+and\s+methods|method|methods|methodology|implementation|design|chapter\s+3)\b",
        t,
    ):
        return ("methods", ROLE_TO_SUBSKILL["methods"], "strong")

    if re.search(r"\b(?:result|results|evaluation|experiment|experiments|benchmark|chapter\s+4)\b", t):
        return ("results", ROLE_TO_SUBSKILL["results"], "strong")

    if re.search(
        r"\b(?:discussion|limitation|limitations|threats\s+to\s+validity|conclusion|conclusions"
        r"|future\s+(?:work|research|directions)|chapter\s+5)\b",
        t,
    ):
        return ("discussion", ROLE_TO_SUBSKILL["discussion"], "strong")

    # Contextual weak matches: yield to an enclosing non-general parent section when nested
    if re.search(r"\boverview\b", t):
        return ("introduction", ROLE_TO_SUBSKILL["introduction"], "weak")

    if re.search(r"\bmaterials\b", t):
        return ("methods", ROLE_TO_SUBSKILL["methods"], "weak")

    if re.search(r"\b(?:findings|analysis)\b", t):
        return ("results", ROLE_TO_SUBSKILL["results"], "weak")

    return ("general", ROLE_TO_SUBSKILL["general"], "none")


def classify_section(title: str, text: str) -> Tuple[str, str]:
    """Deterministically map a section title/text to (role, subskill)."""
    role, subskill, _ = classify_section_with_strength(title, text)
    return role, subskill


def _apply_hierarchy_roles(sections: List[Section], is_md: bool) -> None:
    """Inherit non-general parent roles for unmatched or weak subsections without H1 title leakage."""
    if not sections:
        return

    skip_first_h1 = False
    if is_md and sections[0].level == 1 and sum(1 for s in sections if s.level == 1) == 1:
        l2_strong_roles: Set[str] = set()
        strong_count = 0
        for s in sections:
            if s.level == 2:
                r, _, st = classify_section_with_strength(s.title, s.text)
                if st == "strong" and r != "general":
                    l2_strong_roles.add(r)
                    strong_count += 1
        if len(l2_strong_roles) >= 2 and strong_count >= 2:
            skip_first_h1 = True

    parent_stack: List[Tuple[int, str]] = []
    for idx, sec in enumerate(sections):
        role, subskill, strength = classify_section_with_strength(sec.title, sec.text)
        while parent_stack and parent_stack[-1][0] >= sec.level:
            parent_stack.pop()

        parent_role: Optional[str] = None
        for _, p_role in reversed(parent_stack):
            if p_role != "general":
                parent_role = p_role
                break

        if parent_role is not None and strength in ("none", "weak"):
            sec.role = parent_role
            sec.subskill = ROLE_TO_SUBSKILL[parent_role]
        else:
            sec.role = role
            sec.subskill = subskill

        if not (skip_first_h1 and idx == 0):
            parent_stack.append((sec.level, sec.role))


def _extract_braced_arg(line: str, open_brace_idx: int) -> str:
    depth = 0
    chars: List[str] = []
    for ch in line[open_brace_idx:]:
        if ch == "{":
            depth += 1
            if depth > 1:
                chars.append(ch)
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return "".join(chars)
            chars.append(ch)
        else:
            chars.append(ch)
    return "".join(chars).rstrip("}")


def parse_tex_sections(text: str) -> List[Section]:
    lines = text.splitlines()
    start_idx = 0
    for idx, ln in enumerate(lines):
        if "\\begin{document}" in audit._strip_tex_comment(ln):
            start_idx = idx + 1
            break

    sections: List[Section] = []
    has_chapter = any("\\chapter" in audit._strip_tex_comment(ln) for ln in lines[start_idx:])
    level_map = {
        "chapter": 1,
        "section": 2 if has_chapter else 1,
        "subsection": 3 if has_chapter else 2,
        "subsubsection": 4 if has_chapter else 3,
    }

    current_title: Optional[str] = None
    current_level = 1
    current_start = start_idx + 1
    current_lines: List[str] = []
    in_abstract = False

    def flush() -> None:
        nonlocal current_title, current_lines
        body = "\n".join(current_lines).strip()
        if current_title is not None:
            role, subskill = classify_section(current_title, body)
            sections.append(
                Section(
                    title=current_title,
                    level=current_level,
                    start_line=current_start,
                    text=body,
                    words=audit.count_words(body, is_tex=True),
                    role=role,
                    subskill=subskill,
                )
            )
        elif body and audit.count_words(body, is_tex=True) > 0 and not sections:
            role, subskill = classify_section("Document", body)
            sections.append(
                Section(
                    title="Document",
                    level=1,
                    start_line=current_start,
                    text=body,
                    words=audit.count_words(body, is_tex=True),
                    role=role,
                    subskill=subskill,
                )
            )
        current_lines = []

    for idx in range(start_idx, len(lines)):
        line_no = idx + 1
        raw = lines[idx]
        uncommented = audit._strip_tex_comment(raw)

        if not in_abstract and TEX_BEGIN_ABSTRACT_RE.match(uncommented):
            flush()
            current_title = "Abstract"
            current_level = 1
            current_start = line_no
            after = re.sub(r"^\s*\\begin\{abstract\}\s*", "", uncommented)
            if TEX_END_ABSTRACT_RE.search(after):
                inner = TEX_END_ABSTRACT_RE.split(after, maxsplit=1)[0]
                if inner.strip():
                    current_lines.append(inner)
                flush()
                current_title = None
            else:
                if after.strip():
                    current_lines.append(after)
                in_abstract = True
            continue

        if in_abstract:
            if TEX_END_ABSTRACT_RE.search(uncommented):
                before = TEX_END_ABSTRACT_RE.split(uncommented, maxsplit=1)[0]
                if before.strip():
                    current_lines.append(before)
                flush()
                current_title = None
                in_abstract = False
            else:
                current_lines.append(raw)
            continue

        if "\\end{document}" in uncommented:
            flush()
            current_title = None
            break

        hm = TEX_HEADING_CMD_RE.match(uncommented)
        if hm:
            flush()
            cmd = hm.group(1)
            open_idx = uncommented.find("{", hm.end() - 1)
            title = _extract_braced_arg(uncommented, open_idx).strip() or cmd.title()
            current_title = title
            current_level = level_map.get(cmd, 1)
            current_start = line_no
            continue

        current_lines.append(raw)

    flush()
    if not sections and text.strip():
        role, subskill = classify_section("Document", text)
        sections.append(
            Section(
                title="Document",
                level=1,
                start_line=1,
                text=text,
                words=audit.count_words(text, is_tex=True),
                role=role,
                subskill=subskill,
            )
        )
    _apply_hierarchy_roles(sections, is_md=False)
    return sections


def parse_md_sections(text: str) -> List[Section]:
    lines = text.splitlines()
    start_idx = 0
    if lines and lines[0].strip() == "---":
        for j in range(1, min(len(lines), 80)):
            if lines[j].strip() in ("---", "..."):
                start_idx = j + 1
                break

    sections: List[Section] = []
    current_title: Optional[str] = None
    current_level = 1
    current_start = start_idx + 1
    current_lines: List[str] = []

    in_fence = False
    fence_char = ""
    fence_len = 0

    def flush() -> None:
        nonlocal current_title, current_lines
        body = "\n".join(current_lines).strip()
        if current_title is not None:
            role, subskill = classify_section(current_title, body)
            sections.append(
                Section(
                    title=current_title,
                    level=current_level,
                    start_line=current_start,
                    text=body,
                    words=audit.count_words(body, is_tex=False),
                    role=role,
                    subskill=subskill,
                )
            )
        elif body and audit.count_words(body, is_tex=False) > 0:
            role, subskill = classify_section("Document", body)
            sections.append(
                Section(
                    title="Document",
                    level=1,
                    start_line=current_start,
                    text=body,
                    words=audit.count_words(body, is_tex=False),
                    role=role,
                    subskill=subskill,
                )
            )
        current_lines = []

    for idx in range(start_idx, len(lines)):
        line_no = idx + 1
        raw = lines[idx]

        if not in_fence:
            fm = FENCE_OPEN_RE.match(raw)
            if fm:
                in_fence = True
                fence_char = fm.group(1)[0]
                fence_len = len(fm.group(1))
                current_lines.append(raw)
                continue
        else:
            current_lines.append(raw)
            if re.match(rf"^\s*{re.escape(fence_char)}{{{fence_len},}}\s*$", raw):
                in_fence = False
            continue

        hm = MD_HEADING_RE.match(raw)
        if hm:
            flush()
            current_level = len(hm.group(1))
            current_title = hm.group(2).strip()
            current_start = line_no
            continue

        current_lines.append(raw)

    flush()
    if not sections and text.strip():
        role, subskill = classify_section("Document", text)
        sections.append(
            Section(
                title="Document",
                level=1,
                start_line=1,
                text=text,
                words=audit.count_words(text, is_tex=False),
                role=role,
                subskill=subskill,
            )
        )
    _apply_hierarchy_roles(sections, is_md=True)
    return sections


def parse_sections(text: str, ext: str) -> List[Section]:
    if ext == ".tex":
        return parse_tex_sections(text)
    return parse_md_sections(text)


def _find_first_line(section: Section, regex: re.Pattern[str], is_tex: bool) -> Optional[Tuple[int, str]]:
    blocks, _ = audit.extract_prose_blocks(section.text, ".tex" if is_tex else ".md")
    for block in blocks:
        raw_u, masked_u, spans = block.unwrap(is_tex)
        m = regex.search(masked_u)
        if m:
            rel_line = audit.offset_to_line(m.start(), spans)
            return section.start_line + rel_line, raw_u[m.start() : m.end()]
    return None


def _run_section_checks(
    section: Section,
    is_tex: bool,
    abstract_max_words: int,
) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    role = section.role

    blocks, _ = audit.extract_prose_blocks(section.text, ".tex" if is_tex else ".md")
    prose_sents: List[Tuple[str, int]] = []
    unwrapped_masked_all: List[str] = []
    for block in blocks:
        if block.is_heading:
            continue
        raw_u, masked_u, spans = block.unwrap(is_tex)
        if not raw_u.strip():
            continue
        unwrapped_masked_all.append(masked_u)
        search_pos = 0
        for sent in audit.split_sentences(raw_u):
            pos = raw_u.find(sent[:24], search_pos)
            if pos == -1:
                pos = search_pos
            else:
                search_pos = pos + len(sent)
            rel_line = audit.offset_to_line(pos, spans)
            prose_sents.append((sent, section.start_line + rel_line))

    prose_blob = " ".join(unwrapped_masked_all)

    # 1. abstract-word-budget
    if role == "abstract" and section.words > abstract_max_words:
        findings.append(
            {
                "rule_id": "abstract-word-budget",
                "section": section.title,
                "role": role,
                "line": section.start_line,
                "match": f"{section.words} words",
                "message": f"Abstract has {section.words} words (exceeds {abstract_max_words}-word budget)",
            }
        )

    # 2. abstract-framing-opener
    if role == "abstract":
        opener_text = " ".join(s for s, _ in prose_sents[:2]) if prose_sents else prose_blob
        m = ABSTRACT_FRAMING_RE.search(opener_text)
        if m:
            hit = _find_first_line(section, ABSTRACT_FRAMING_RE, is_tex)
            findings.append(
                {
                    "rule_id": "abstract-framing-opener",
                    "section": section.title,
                    "role": role,
                    "line": hit[0] if hit else section.start_line,
                    "match": m.group(0),
                    "message": "Abstract opens with broad throat-clearing framing; open with problem or result.",
                }
            )

    # 3. intro-historical-warmup
    if role == "introduction":
        hit = _find_first_line(section, INTRO_WARMUP_RE, is_tex)
        if hit:
            findings.append(
                {
                    "rule_id": "intro-historical-warmup",
                    "section": section.title,
                    "role": role,
                    "line": hit[0],
                    "match": hit[1],
                    "message": "Introduction uses sweeping historical warm-up; start with the specific problem.",
                }
            )

    # 4. intro-missing-gap
    if role == "introduction" and section.words >= 60:
        if not INTRO_GAP_SIGNAL_RE.search(prose_blob):
            findings.append(
                {
                    "rule_id": "intro-missing-gap",
                    "section": section.title,
                    "role": role,
                    "line": section.start_line,
                    "match": f"{section.words} words, no gap signal",
                    "message": "Introduction >=60 words lacks a clear research gap, question, or objective signal.",
                }
            )

    # 5. lit-serial-recitation (>=3 consecutive sentences starting with Author (Year) / Author [n])
    if role == "literature_review":
        run = 0
        run_line = section.start_line
        for sent, line_no in prose_sents:
            if LIT_AUTHOR_OPENER_RE.match(sent):
                if run == 0:
                    run_line = line_no
                run += 1
                if run == 3:
                    findings.append(
                        {
                            "rule_id": "lit-serial-recitation",
                            "section": section.title,
                            "role": role,
                            "line": run_line,
                            "match": sent[:60],
                            "message": "Serial author-by-author recitation (>=3 consecutive sentences); synthesize by theme.",
                        }
                    )
                    break
            else:
                run = 0

    # 6. methods-textbook-padding
    if role == "methods":
        hit = _find_first_line(section, METHODS_PADDING_RE, is_tex)
        if hit:
            findings.append(
                {
                    "rule_id": "methods-textbook-padding",
                    "section": section.title,
                    "role": role,
                    "line": hit[0],
                    "match": hit[1],
                    "message": "Textbook definition padding in Methods; cite standard methods and report your parameters.",
                }
            )

    # 7. discussion-generic-future-work
    if role == "discussion":
        hit = _find_first_line(section, DISCUSSION_FUTURE_RE, is_tex)
        if hit:
            findings.append(
                {
                    "rule_id": "discussion-generic-future-work",
                    "section": section.title,
                    "role": role,
                    "line": hit[0],
                    "match": hit[1],
                    "message": "Generic future-work closer; name the specific unresolved failure mode or bound.",
                }
            )

    # 8. discussion-causal-overclaim
    if role in ("discussion", "results"):
        if OBSERVATIONAL_CONTEXT_RE.search(prose_blob):
            hit = _find_first_line(section, CAUSAL_OVERCLAIM_RE, is_tex)
            if hit:
                findings.append(
                    {
                        "rule_id": "discussion-causal-overclaim",
                        "section": section.title,
                        "role": role,
                        "line": hit[0],
                        "match": hit[1],
                        "message": "Causal overclaim inside an observational/correlational section.",
                    }
                )

    # 9. rebuttal-sycophancy (>=2 occurrences)
    if role == "rebuttal":
        syc_hits = list(REBUTTAL_SYCOPHANCY_RE.finditer(prose_blob))
        if len(syc_hits) >= 2:
            hit = _find_first_line(section, REBUTTAL_SYCOPHANCY_RE, is_tex)
            findings.append(
                {
                    "rule_id": "rebuttal-sycophancy",
                    "section": section.title,
                    "role": role,
                    "line": hit[0] if hit else section.start_line,
                    "match": f"{len(syc_hits)} praise openers",
                    "message": f"Repeated sycophantic reviewer praise ({len(syc_hits)} occurrences); address the technical point directly.",
                }
            )

    return findings


def _check_terminology_drift(sections: Sequence[Section], is_tex: bool) -> List[Dict[str, Any]]:
    if len(sections) < 2:
        return []
    findings: List[Dict[str, Any]] = []

    section_prose: List[Tuple[Section, str]] = []
    for sec in sections:
        blocks, _ = audit.extract_prose_blocks(sec.text, ".tex" if is_tex else ".md")
        masked_parts = [b.unwrap(is_tex)[1] for b in blocks if not b.is_heading]
        section_prose.append((sec, " ".join(masked_parts).lower()))

    for family_name, terms in sorted(TERMINOLOGY_FAMILIES.items()):
        term_re = re.compile(r"\b(" + "|".join(re.escape(t) for t in terms) + r")\b", re.IGNORECASE)
        all_terms: Set[str] = set()
        sec_sets: List[Tuple[Section, Set[str]]] = []
        for sec, blob in section_prose:
            found = {m.group(1).lower() for m in term_re.finditer(blob)}
            if found:
                all_terms.update(found)
                sec_sets.append((sec, found))

        if len(all_terms) >= 3 and len(sec_sets) >= 2:
            # Ensure terms actually rotate across sections rather than all appearing in a single glossary sentence
            distinct_sec_signatures = {frozenset(s) for _, s in sec_sets}
            if len(distinct_sec_signatures) >= 2:
                sorted_terms = sorted(all_terms)
                findings.append(
                    {
                        "rule_id": "terminology-drift",
                        "family": family_name,
                        "section": "cross-section",
                        "role": "cross-section",
                        "line": sec_sets[0][0].start_line,
                        "match": ", ".join(sorted_terms),
                        "message": f"Construct terminology drifts across sections ({family_name}: {', '.join(sorted_terms)}).",
                    }
                )
    return findings


def audit_sections(
    text: str,
    source: str = "<text>",
    ext: str = "",
    max_slop: Optional[float] = None,
    abstract_max_words: int = 250,
    strict_sections: bool = False,
    check_terminology: bool = False,
) -> Dict[str, Any]:
    if not ext:
        ext = os.path.splitext(source)[1].lower() or ".md"
    is_tex = ext == ".tex"
    sections = parse_sections(text, ext)

    section_reports: List[Dict[str, Any]] = []
    total_words = 0
    section_check_count = 0

    for sec in sections:
        if sec.role == "technical_doc":
            sec_mode = "technical"
        elif sec.role in SCHOLARLY_ROLES:
            sec_mode = "research"
        else:
            sec_mode = "auto"

        if sec.role == "references":
            audit_res = {
                "slop_index": 0.0,
                "band": "clean",
                "findings": [],
            }
        else:
            audit_res = audit.audit_text(sec.text, mode=sec_mode, source=f"{source}#{sec.title}", ext=ext)

        sec_findings = _run_section_checks(sec, is_tex=is_tex, abstract_max_words=abstract_max_words)
        section_check_count += len(sec_findings)
        total_words += sec.words

        # Offset line numbers inside audit_findings to manuscript line coordinates
        shifted_audit_findings = []
        for f in audit_res["findings"]:
            f_copy = dict(f)
            f_copy["line"] = sec.start_line + int(f["line"])
            shifted_audit_findings.append(f_copy)

        section_reports.append(
            {
                "title": sec.title,
                "level": sec.level,
                "start_line": sec.start_line,
                "role": sec.role,
                "subskill": sec.subskill,
                "words": sec.words,
                "slop_index": audit_res["slop_index"],
                "band": audit_res["band"],
                "audit_findings": shifted_audit_findings,
                "section_findings": sec_findings,
            }
        )

    scholarly_sections = sum(1 for s in sections if s.role in SCHOLARLY_ROLES)
    run_term = check_terminology or (len(sections) >= 2 and scholarly_sections >= 2)
    cross_findings = _check_terminology_drift(sections, is_tex=is_tex) if run_term else []

    max_sec_slop = max((s["slop_index"] for s in section_reports), default=0.0)
    exceeded_max = max_slop is not None and max_sec_slop > max_slop
    strict_failed = strict_sections and (section_check_count > 0 or len(cross_findings) > 0)
    passed = not exceeded_max and not strict_failed

    return {
        "source": source,
        "total_words": total_words,
        "section_count": len(section_reports),
        "max_slop_index": max_sec_slop,
        "section_check_count": section_check_count,
        "cross_section_findings": cross_findings,
        "sections": section_reports,
        "passed": passed,
    }


def format_human_report(res: Dict[str, Any]) -> str:
    lines = [
        f"Section Audit: {res['source']} ({res['section_count']} sections, {res['total_words']} words)",
        f"Max Section Slop: {res['max_slop_index']:.2f} | Section Checks: {res['section_check_count']} | "
        f"Cross-Section Checks: {len(res['cross_section_findings'])} | Status: {'PASS' if res['passed'] else 'FAIL'}",
    ]
    for sec in res["sections"]:
        lines.append(
            f"  L{sec['start_line']} [{sec['role']} -> {sec['subskill']}] "
            f"\"{sec['title']}\" ({sec['words']}w, slop={sec['slop_index']:.2f} [{sec['band']}])"
        )
        for sf in sec["section_findings"]:
            lines.append(f"    L{sf['line']} [section/{sf['rule_id']}] {sf['message']} (\"{sf['match']}\")")
        for af in sec["audit_findings"]:
            lines.append(f"    L{af['line']} [{af['category']}/{af['rule_id']}] {af['message']} (\"{af['match']}\")")
    for cf in res["cross_section_findings"]:
        lines.append(f"  L{cf['line']} [cross-section/{cf['rule_id']}] {cf['message']} (\"{cf['match']}\")")
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="section_audit.py",
        description="Parse manuscript sections, route to sub-skills, and run section structural checks offline.",
    )
    parser.add_argument("path", help="Manuscript path (.tex, .md, .txt)")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--max", dest="max_slop", type=float, default=None, help="Fail (exit 1) if any section slop_index > FLOAT")
    parser.add_argument("--abstract-max-words", type=int, default=250, help="Maximum abstract word budget (default: 250)")
    parser.add_argument("--strict-sections", action="store_true", help="Fail (exit 1) if any structural or terminology check triggers")
    parser.add_argument("--check-terminology", action="store_true", help="Force cross-section terminology drift check")

    args = parser.parse_args(argv)
    if not os.path.isfile(args.path):
        print(f"Error: file not found: {args.path}", file=sys.stderr)
        return 2
    if args.abstract_max_words < 1:
        print("Error: --abstract-max-words must be >= 1", file=sys.stderr)
        return 2

    try:
        content, ext = audit.read_input_file(args.path)
    except Exception as exc:
        print(f"Error reading {args.path}: {exc}", file=sys.stderr)
        return 2

    res = audit_sections(
        text=content,
        source=args.path,
        ext=ext,
        max_slop=args.max_slop,
        abstract_max_words=args.abstract_max_words,
        strict_sections=args.strict_sections,
        check_terminology=args.check_terminology,
    )

    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(format_human_report(res))

    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
