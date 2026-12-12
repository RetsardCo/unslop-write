#!/usr/bin/env python3
"""Offline AI-slop auditor for markdown, LaTeX, docx, and plain text."""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import statistics
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Pattern, Sequence, Set, Tuple

VALID_MODES = ("auto", "research", "technical", "everyday", "narrative")
WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’\-][A-Za-z0-9]+)*")
EM_DASH_CHAR = "\u2014"
TEX_TEXTEMDASH_RE = re.compile(r"\\textemdash(?:\{\}|\b)")
PROSE_TRIPLE_HYPHEN_RE = re.compile(r"(?<!-)---(?!-)")

IGNORE_START_HTML_RE = re.compile(r"<!--\s*unslop:ignore-start\s*-->", re.IGNORECASE)
IGNORE_END_HTML_RE = re.compile(r"<!--\s*unslop:ignore-end\s*-->", re.IGNORECASE)
IGNORE_START_TEX_RE = re.compile(r"(?:^|\s)%\s*unslop:ignore-start\b", re.IGNORECASE)
IGNORE_END_TEX_RE = re.compile(r"(?:^|\s)%\s*unslop:ignore-end\b", re.IGNORECASE)

FENCE_OPEN_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
MD_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$")
MD_HR_RE = re.compile(r"^\s{0,3}(?:[-*_]\s*){3,}$")
MD_PIPE_TABLE_RE = re.compile(r"^\s*\|.*\|\s*$")
MD_LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
TEX_SECTION_RE = re.compile(
    r"^\s*\\(?:part|chapter|section|subsection|subsubsection|paragraph|subparagraph|title|author|date|maketitle)\*?(?:\[[^\]]*\])?\{.*\}\s*$"
)
TEX_PREAMBLE_RE = re.compile(
    r"^\s*\\(?:documentclass|usepackage|bibliography|bibliographystyle|label|ref|input|include)\b"
)

SKIP_TEX_ENVS = {
    "equation",
    "equation*",
    "align",
    "align*",
    "gather",
    "gather*",
    "multline",
    "multline*",
    "eqnarray",
    "eqnarray*",
    "displaymath",
    "math",
    "table",
    "table*",
    "tabular",
    "tabular*",
    "longtable",
    "verbatim",
    "verbatim*",
    "lstlisting",
    "minted",
    "tikzpicture",
    "thebibliography",
    "algorithm",
    "algorithmic",
    "algorithm2e",
    "listing",
    "tikzfigure",
    "tabularx",
    "tabulary",
    "filecontents",
    "filecontents*",
}

ABBREVIATIONS = (
    "Sec.",
    "p.",
    "pp.",
    "Ch.",
    "Fig.",
    "Figs.",
    "Eq.",
    "Eqs.",
    "Tab.",
    "No.",
    "et al.",
    "e.g.",
    "i.e.",
    "cf.",
    "vs.",
    "U.S.",
    "Dr.",
    "Prof.",
    "approx.",
    "resp.",
    "ca.",
    "Vol.",
    "vol.",
    "Mr.",
    "Mrs.",
    "Ms.",
    "Jr.",
    "Sr.",
    "Inc.",
    "Ltd.",
)

ABBREV_PATTERNS = [
    re.compile(
        r"(?<!\w)" + re.escape(abbr),
        re.IGNORECASE if abbr.lower() in {"et al.", "e.g.", "i.e.", "cf.", "vs.", "approx.", "resp.", "ca.", "p.", "pp.", "vol."} else 0,
    )
    for abbr in sorted(ABBREVIATIONS, key=len, reverse=True)
]

STAT_CONTEXT_RE = re.compile(
    r"(?:"
    r"\bp\s*[<>=≤≥]\s*0?\.\d+"
    r"|\bp-value\b"
    r"|\balpha\s*[<>=]"
    r"|(?-i:\b(?:CI|SD|IQR|ANOVA|OR|HR|RR|aOR)\b)"
    r"|\b(?:odds\s+ratio|hazard\s+ratio|relative\s+risk|confidence\s+interval|effect\s+size|regression|statistical(?:ly)?)\b"
    r"|\b[tF]\s*\("
    r"|\b[tF]\s*=\s*[-+]?\d"
    r"|\b[rz]\s*=\s*[-+]?\d"
    r"|\bR\^2\b|\bR²\b"
    r"|\bMann-Whitney\b"
    r"|\bWilcoxon\b"
    r"|\bchi-square\b"
    r"|\u03c7"
    r"|\u00b1"
    r"|\d+(?:\.\d+)?\s*\\?%"
    r"|\bTable\s+\d+"
    r"|\bTab\.\s*\d+"
    r"|\bFigs?\.\s*\d+"
    r"|\bFigure\s+\d+"
    r")",
    re.IGNORECASE,
)

SIGNIFICANT_RE = re.compile(r"\bsignificant(?:ly)?\b", re.IGNORECASE)

BOLD_BULLET_RE = re.compile(r"^\s*[-*+]\s+\*\*[^*\n]{1,60}(?::\*\*|\*\*:)")
EMOJI_CHAR_CLASS = r"[\U0001F300-\U0001FAFF\u2600-\u27BF\u2700-\u27BF]"
EMOJI_BULLET_RE = re.compile(rf"^\s*(?:[-*+]\s+)?{EMOJI_CHAR_CLASS}")

INLINE_CODE_RE = re.compile(r"(`+)([^`]+?)\1")
INLINE_MATH_DOLLAR_RE = re.compile(r"(?<!\\)\$\$(.+?)(?<!\\)\$\$|(?<!\\)\$(?!\s)([^$\n]+?)(?<!\s)(?<!\\)\$")
INLINE_MATH_PAREN_RE = re.compile(r"\\\((.+?)\\\)|\\\[(.+?)\\\]")
CLI_FLAG_RE = re.compile(r"(?<![A-Za-z0-9_\-])--[A-Za-z0-9][A-Za-z0-9_-]*")
URL_RE = re.compile(r"https?://[^\s)>\]\"']+")
TEX_CITE_INLINE_RE = re.compile(
    r"\\(?:[Cc]ite|[Cc]itep|[Cc]itet|[Cc]iteauthor|[Cc]iteyear|[Cc]iteyearpar|[Cc]iteposs|[Cc]itenum"
    r"|[Aa]utocite|[Tt]extcite|[Pp]arencite|[Cc]itealp|[Cc]itealt|[Ff]ootcite|[Ff]ullcite|[Cc]ites"
    r"|[Ss]martcite|[Ss]upercite|yrcite|nocite)\*?(?:\[[^\]]*\])*(?:\{[^}]+\})+"
)
PROVENANCE_TAG_RE = re.compile(
    r"\[(?:claim:[A-Za-z0-9_-]+|evidence:[A-Za-z0-9_,\s-]+)\]",
    re.IGNORECASE,
)
PANDOC_CITE_BLOCK_RE = re.compile(
    r"(?<!\!)\[(?!\^)(?:[^\[\]\n]*?(?<![A-Za-z0-9._%+-])-?@[A-Za-z][A-Za-z0-9_:.#$%&\-+?<>~/]*[^\[\]\n]*)\](?![\(\[:])"
)

RULE_OF_THREE_RE = re.compile(
    r"\b([A-Za-z][A-Za-z0-9-]{2,}),\s+([A-Za-z][A-Za-z0-9-]{2,}),\s+and\s+([A-Za-z][A-Za-z0-9-]{2,})\b"
)
SIGNPOST_RE = re.compile(r"(?:^|[.!?]\s+)(Moreover|Furthermore|Additionally),")
NOVEL_RE = re.compile(r"\bnovel\b", re.IGNORECASE)
COLON_TEASER_RE = re.compile(
    r"^\s*(?:The\s+)?(?:result|takeaway|catch|key|truth|verdict|upshot|bottom\s+line|reality|punchline|lesson|answer|problem)\s*:",
    re.IGNORECASE,
)
TRANSITION_OPENER_RE = re.compile(
    r"^\s*[\"“'(\[]*(?:moreover|furthermore|additionally|in\s+addition|consequently|thus|hence|therefore|notably|importantly|interestingly|crucially|ultimately|overall|indeed)\b",
    re.IGNORECASE,
)

IGNORED_SINGLE_OPENERS = {"the", "a", "an", "i", "he", "she", "it", "we", "they", "this", "in", "for"}
ARTICLE_WORDS = {"the", "a", "an"}
CORPORATE_CONTEXT_RE = re.compile(
    r"\b(?:business|enterprise|market|stakeholder|revenue|brand|customer|company|corporate|sales|workflow)\b",
    re.IGNORECASE,
)
THE_OF_CHAIN_EXCLUSIONS = ("field of view of", "state of the art")

RESEARCH_STRONG_CUES_RE = re.compile(
    r"(\\cite[a-z]*\*?(?:\[[^\]]*\])*\{|\\begin\{|\bp\s*[<>=]\s*0?\.\d+|\bet\s+al\."
    r"|\b(?:meta-analysis|randomized|spectroscopy|ablation|biomarker|placebo|statistically)\b"
    r"|\b(?:Fig|Tab)\.\s*\d|\bTable\s+\d|\bn\s*=\s*\d+)",
    re.IGNORECASE,
)
RESEARCH_DOMAIN_CUES_RE = re.compile(
    r"\b(?:cohort|participants|patients|regression|hypothesis|baseline|methods|results|conclusions"
    r"|objective|background|clinical|dataset|outperforms|algorithm|p-value|confidence\s+interval"
    r"|study|paper|article|empirical|theoretical|parameters|variance|estimation|estimators"
    r"|validation|validity|reliability|correlation|simulation|monte\s+carlo|inference|bayesian"
    r"|phylogenetic|genom(?:e|ic)|molecular|cellular|proteome|cancer|disease|biophysical"
    r"|sampling|population|observations|measurements|findings|literature|constructs|researchers"
    r"|crystal|crystallographic|sequence\s+alignment|structural\s+equation|characteri[sz]ation"
    r"|hypothesized|analyzed|proposed|framework|we\s+show|we\s+present|we\s+report|we\s+propose"
    r"|we\s+examine|we\s+investigate|we\s+evaluate|we\s+demonstrate|we\s+introduce|we\s+develop"
    r"|this\s+paper|this\s+study|this\s+article|here,\s+we)\b"
    r"|(?-i:\bCI\b)",
    re.IGNORECASE,
)
TECH_CUES_RE = re.compile(
    r"(```|`[^`]+`|--[a-z][a-z0-9-]+|\b(?:CLI|API|RFC|PEP|ADR|SDK|endpoint|latency|stdout|stdin|pytest|pip|npm)\b)"
)
NARRATIVE_CUES_RE = re.compile(
    r"(“[^”]+”|\"[^\"]+\"\s+(?:she|he|they)\s+said|\b(?:walked|stared|whispered|remembered|kitchen|hallway)\b)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class PatternRule:
    rule_id: str
    layer: int
    category: str
    weight: float
    regex: Pattern[str]
    message: str
    modes: Optional[Tuple[str, ...]] = None


def _compile_rules() -> List[PatternRule]:
    raw: List[Tuple[str, int, str, float, str, str, Optional[Tuple[str, ...]]]] = [
        # Layer 1: Lexical stock AI vocabulary
        ("delve", 1, "lexical", 2.5, r"\bdelv(?:e|es|ed|ing)\b", "Stock AI verb 'delve'", None),
        ("tapestry", 1, "lexical", 2.5, r"\btapestr(?:y|ies)\b", "Stock AI metaphor 'tapestry'", None),
        ("pivotal", 1, "lexical", 2.0, r"\bpivotal\b", "Overused AI adjective 'pivotal'", None),
        ("paramount", 1, "lexical", 2.0, r"\bparamount\b", "Overused AI adjective 'paramount'", None),
        ("testament-to", 1, "lexical", 2.5, r"\btestament\s+to\b", "Stock AI phrase 'testament to'", None),
        ("realm", 1, "lexical", 1.8, r"\brealms?\b", "Vague AI noun 'realm'", None),
        ("plethora", 1, "lexical", 2.0, r"\bplethora\b", "Stock AI quantifier 'plethora'", None),
        ("beacon", 1, "lexical", 2.0, r"\bbeacons?\b", "Stock AI metaphor 'beacon'", None),
        ("intricate", 1, "lexical", 1.5, r"\bintricate(?:ly)?\b", "Overused AI modifier 'intricate'", None),
        ("meticulous", 1, "lexical", 1.8, r"\bmeticulous(?:ly)?\b", "Overused AI modifier 'meticulous'", None),
        ("underscore", 1, "lexical", 1.8, r"\bunderscor(?:e|es|ed|ing)\b", "Overused AI verb 'underscore'", None),
        ("foster", 1, "lexical", 1.5, r"\bfoster(?:s|ed|ing)?\b", "Overused AI verb 'foster'", None),
        (
            "harness",
            1,
            "lexical",
            1.8,
            r"(?<!\btest\s)(?<!\bwiring\s)(?<!\bbenchmark\s)(?<!\bagent\s)(?<!\bevaluation\s)(?<!\bsafety\s)(?<!\bskill\s)"
            r"(?<!\bin\s)(?<!\binto\s)(?<!\bwith\s)(?<!\bhorse\s)(?<!\bdog\s)(?<!\bleather\s)\bharness(?:es|ed|ing)?\b",
            "Overused AI verb 'harness'",
            None,
        ),
        ("bolster", 1, "lexical", 1.8, r"\bbolster(?:s|ed|ing)?\b", "Overused AI verb 'bolster'", None),
        ("groundbreaking", 1, "lexical", 2.5, r"\bground[-\s]?breaking\b", "Hype adjective 'groundbreaking'", None),
        ("game-changing", 1, "lexical", 2.5, r"\bgame[-\s]?chang(?:er|ers|ing)\b", "Hype phrase 'game-changing'", None),
        ("cutting-edge", 1, "lexical", 2.0, r"\bcutting[-\s]?edge\b", "Cliche modifier 'cutting-edge'", None),
        ("seamless", 1, "lexical", 1.8, r"\bseamless(?:ly)?\b", "Hype modifier 'seamless(ly)'", None),
        ("comprehensive-overview", 1, "lexical", 2.0, r"\bcomprehensive\s+overview\b", "Stock AI phrase 'comprehensive overview'", None),
        ("rapidly-evolving-landscape", 1, "lexical", 2.8, r"\brapidly\s+(?:evolving|changing)\s+landscape\b", "Stock AI cliche 'rapidly evolving landscape'", None),
        ("ever-evolving", 1, "lexical", 2.2, r"\bever[-\s]?evolving\b", "Stock AI cliche 'ever-evolving'", None),
        ("paradigm-shift", 1, "lexical", 2.2, r"\bparadigm\s+shifts?\b", "Stock AI cliche 'paradigm shift'", None),
        ("embark-on-journey", 1, "lexical", 2.8, r"\bembark(?:s|ed|ing)?\s+on\s+(?:a|this|the)\s+journey\b", "Stock AI cliche 'embark on a journey'", None),
        ("unlock-potential", 1, "lexical", 2.5, r"\bunlock(?:s|ed|ing)?\s+(?:the\s+)?(?:full\s+)?potential\b", "Stock AI cliche 'unlock the potential'", None),
        ("robust-framework", 1, "lexical", 2.0, r"\brobust\s+framework\b", "Unqualified 'robust framework'", None),
        ("myriad", 1, "lexical", 1.8, r"\bmyriad\b", "Overused AI quantifier 'myriad'", None),
        ("multifaceted", 1, "lexical", 2.0, r"\bmultifaceted\b", "Stock AI adjective 'multifaceted'", None),
        ("synergy", 1, "lexical", 2.0, r"\bsynerg(?:y|ies|istic)\b", "Buzzword 'synergy'", None),
        ("transformative", 1, "lexical", 1.8, r"\btransformative\b", "Hype adjective 'transformative'", None),
        ("streamline", 1, "lexical", 1.5, r"\bstreamlin(?:e|es|ed|ing)\b", "Corporate buzzword 'streamline'", None),
        (
            "elevate",
            1,
            "lexical",
            1.5,
            r"\belevat(?:e|es|ing)\b|\belevated\b(?!\s+(?:[a-z]+\s+)?(?:levels?|pressure|risk|temperature|expression|glucose|cortisol|rates?)\b)",
            "Promotional verb 'elevate'",
            None,
        ),
        ("unprecedented", 1, "lexical", 1.8, r"\bunprecedented\b", "Unqualified hype 'unprecedented'", None),
        ("spearhead", 1, "lexical", 1.8, r"\bspearhead(?:s|ed|ing)?\b", "Resume cliche 'spearhead'", None),
        ("holistic", 1, "lexical", 1.8, r"\bholistic(?:ally)?\b", "Buzzword 'holistic'", None),
        ("cornerstone", 1, "lexical", 1.8, r"\bcornerstones?\b", "Stock metaphor 'cornerstone'", None),
        ("linchpin", 1, "lexical", 1.8, r"\blinchpins?\b", "Stock metaphor 'linchpin'", None),
        ("navigate-complexities", 1, "lexical", 2.2, r"\bnavigat(?:e|es|ed|ing)\s+(?:the\s+)?complexit(?:y|ies)\b", "Stock phrase 'navigate complexities'", None),
        ("wordy-in-order-to", 1, "lexical", 0.45, r"\bin\s+order\s+to\b", "Replace 'in order to' with 'to'.", None),
        ("wordy-due-to-fact", 1, "lexical", 1.5, r"\b(?:due\s+to\s+the\s+fact\s+that|in\s+light\s+of\s+the\s+fact\s+that|owing\s+to\s+the\s+fact\s+that)\b", "Replace with 'because'.", None),
        ("sheds-light-on", 1, "lexical", 1.5, r"\bshed(?:s|ding)?\s+(?:new\s+)?light\s+on\b", "State what was learned: 'shows that', 'explains why'.", None),
        ("paves-the-way", 1, "lexical", 1.5, r"\bpav(?:e|es|ed|ing)\s+the\s+way\s+(?:for|to)\b", "State concretely what becomes possible.", None),
        ("promotional-verbs", 1, "lexical", 1.5, r"\b(?:showcas(?:e|es|ed|ing)|boast(?:s|ed|ing)?|garner(?:s|ed|ing)?)\b", "Prefer 'show', 'have', or 'receive'.", None),
        ("wide-range-of", 1, "lexical", 0.50, r"\b(?:a\s+)?(?:wide|broad|diverse)\s+(?:range|variety|array)\s+of\b", "Name the items or state the count.", None),
        ("empty-intensifiers", 1, "lexical", 0.65, r"\b(?:remarkabl[ey]|incredibl[ey]|trul[ey]|undeniabl[ey])\b", "Empty intensifier; replace with measurable evidence.", ("research", "technical", "everyday")),
        # Layer 2: Syntactic frames
        (
            "llm-chat-residue",
            2,
            "syntactic",
            10.0,
            r"\bAs\s+an\s+AI(?:\s+language\s+model)?\b"
            r"|\bHere(?:['’]s|\s+is)\s+(?:a|an|the)\s+(?:revised|improved|rewritten)\s+(?:version|draft)\b"
            r"|^\s*Certainly[!.,]"
            r"|\bgreat\s+question\b"
            r"|\bi\s+apologi[sz]e\b"
            r"|\bas\s+of\s+my\s+(?:last\s+)?knowledge\s+(?:cutoff|update)\b",
            "LLM conversational assistant residue (zero-tolerance)",
            None,
        ),
        ("polite-closing", 2, "syntactic", 1.8, r"\b(?:let\s+me\s+know\s+if\s+you|i\s+hope\s+this\s+helps|feel\s+free\s+to\s+reach\s+out)\b", "Assistant polite closing filler", ("research", "technical", "narrative")),
        ("throat-clearing-noting", 2, "syntactic", 2.5, r"\bIt\s+is\s+(?:important|crucial|worth|essential|vital|imperative)\s+(?:to\s+note|noting)\s+that\b", "Throat-clearing opener 'It is important/crucial/worth noting that'", None),
        ("in-todays-opener", 2, "syntactic", 2.5, r"\bIn\s+today['’]s\s+(?:fast[-\s]?paced|digital|modern|rapidly|ever[-\s]?changing|competitive|complex|interconnected|[a-z]+\s+(?:world|landscape|era|age|society))\b", "Cliche 'In today's ...' opener", None),
        ("in-conclusion-clear", 2, "syntactic", 2.5, r"\bIn\s+conclusion,\s+it\s+is\s+(?:clear|evident|apparent)\s+that\b", "Formulaic closer 'In conclusion, it is clear that'", None),
        ("not-only-but-also", 2, "syntactic", 2.0, r"\bnot\s+only\b[^.!?]{1,120}\bbut\s+also\b", "Formulaic 'not only ... but also' parallelism", None),
        ("not-just-but", 2, "syntactic", 2.0, r"\bnot\s+just\b[^.!?]{1,80},\s*but\s+(?!also\b)(?!it['’]?s\s+about\b)", "Formulaic 'not just X, but Y' contrast", None),
        ("not-about-its-about", 2, "syntactic", 2.5, r"\bIt['’]?s\s+not\s+(?:just\s+)?about\b[^.!?]{1,80}[—\-,;:]\s*it['’]?s\s+about\b", "Stock contrast 'It's not about X—it's about Y'", None),
        ("stacked-hedges", 2, "syntactic", 2.5, r"\b(?:may\s+potentially|might\s+possibly|could\s+arguably|appears\s+to\s+possibly|tends\s+to\s+somewhat|potentially\s+might|possibly\s+could)\b", "Stacked hedge phrase", None),
        ("staged-runups", 2, "syntactic", 2.5, r"(?:Here['’]s\s+the\s+thing:|The\s+reality\s+is\b|Let['’]s\s+break\s+this\s+down\b|Here\s+is\s+the\s+truth:)", "Staged conversational run-up", None),
        ("mic-drop-closers", 2, "syntactic", 2.5, r"(?:Let\s+that\s+sink\s+in\.|Full\s+stop\.|And\s+that\s+changes\s+everything\.|Read\s+that\s+again\.)", "Dramatic mic-drop closer", None),
        ("nominalization-analysis", 2, "syntactic", 2.0, r"\bperform\s+an\s+analysis\s+of\b", "Nominalization 'perform an analysis of' (use 'analyze')", None),
        ("nominalization-investigation", 2, "syntactic", 2.0, r"\bconduct\s+an\s+investigation\s+into\b", "Nominalization 'conduct an investigation into' (use 'investigate')", None),
        ("nominalization-description", 2, "syntactic", 2.0, r"\bprovide\s+a\s+description\s+of\b", "Nominalization 'provide a description of' (use 'describe')", None),
        ("nominalization-determination", 2, "syntactic", 2.0, r"\bmake\s+a\s+determination\s+of\b", "Nominalization 'make a determination of' (use 'determine')", None),
        ("nominalization-role", 2, "syntactic", 2.2, r"\bplays?\s+a\s+(?:pivotal|crucial|key|vital|central|significant)\s+role\s+in\b", "Padded frame 'plays a ... role in'", None),
        ("the-of-chain", 2, "syntactic", 1.5, r"\bthe\s+[a-z]{3,}\s+of\s+(?:the\s+)?[a-z]{3,}\s+of\b", "Prepositional 'the <noun> of <noun> of' chain", None),
        ("worth-mentioning", 2, "syntactic", 1.8, r"\b(?:It\s+bears\s+mentioning\s+that|Needless\s+to\s+say,)\b", "Empty filler phrase", None),
    ]
    return [
        PatternRule(
            rule_id=rid,
            layer=layer,
            category=cat,
            weight=w,
            regex=re.compile(pat, re.IGNORECASE),
            message=msg,
            modes=modes,
        )
        for rid, layer, cat, w, pat, msg, modes in raw
    ]


PATTERN_RULES = _compile_rules()


def _strip_tex_comment(line: str) -> str:
    """Remove unescaped LaTeX % comments from a line."""
    i = 0
    while i < len(line):
        if line[i] == "%":
            bs = 0
            j = i - 1
            while j >= 0 and line[j] == "\\":
                bs += 1
                j -= 1
            if bs % 2 == 0:
                return line[:i]
        i += 1
    return line


def _mask_inline_non_prose(text: str, is_tex: bool) -> str:
    """Mask inline code, URLs, CLI flags, and inline math with spaces to preserve offsets."""
    chars = list(text)

    def blank(start: int, end: int) -> None:
        for idx in range(start, end):
            if chars[idx] != "\n":
                chars[idx] = " "

    for m in INLINE_CODE_RE.finditer(text):
        blank(m.start(), m.end())
    for m in URL_RE.finditer(text):
        blank(m.start(), m.end())
    for m in CLI_FLAG_RE.finditer(text):
        blank(m.start(), m.end())
    for m in PROVENANCE_TAG_RE.finditer(text):
        blank(m.start(), m.end())
    for m in TEX_CITE_INLINE_RE.finditer(text):
        blank(m.start(), m.end())
    for m in PANDOC_CITE_BLOCK_RE.finditer(text):
        blank(m.start(), m.end())
    for m in INLINE_MATH_DOLLAR_RE.finditer(text):
        blank(m.start(), m.end())
    if is_tex:
        for m in INLINE_MATH_PAREN_RE.finditer(text):
            blank(m.start(), m.end())
    return "".join(chars)


def _count_em_dashes(masked_text: str, is_tex: bool) -> int:
    """Count Unicode em-dashes and prose LaTeX/triple-hyphen em-dashes."""
    count = masked_text.count(EM_DASH_CHAR)
    count += len(PROSE_TRIPLE_HYPHEN_RE.findall(masked_text))
    if is_tex or "\\textemdash" in masked_text:
        count += len(TEX_TEXTEMDASH_RE.findall(masked_text))
    return count


def _neutralize_inline_for_words(text: str, is_tex: bool) -> str:
    """Replace inline code/math/URLs with single neutral word tokens for word counting."""
    out = PROVENANCE_TAG_RE.sub(" ", text)
    out = INLINE_CODE_RE.sub(" codetoken ", out)
    out = URL_RE.sub(" urltoken ", out)
    out = INLINE_MATH_DOLLAR_RE.sub(" mathtoken ", out)
    if is_tex:
        out = INLINE_MATH_PAREN_RE.sub(" mathtoken ", out)
    return out


def read_input_file(path: str) -> Tuple[str, str]:
    """Read .md, .tex, .docx, or .txt file and return (text, ext)."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docx":
        with zipfile.ZipFile(path, "r") as zf:
            if "word/document.xml" not in zf.namelist():
                raise ValueError(f"Invalid .docx file (missing word/document.xml): {path}")
            xml_bytes = zf.read("word/document.xml")
        root = ET.fromstring(xml_bytes)
        paragraphs: List[str] = []
        for elem in root.iter():
            tag = elem.tag.split("}")[-1]
            if tag == "p":
                chunks: List[str] = []
                for child in elem.iter():
                    ctag = child.tag.split("}")[-1]
                    if ctag == "t" and child.text:
                        chunks.append(child.text)
                    elif ctag == "tab":
                        chunks.append("\t")
                    elif ctag in ("br", "cr"):
                        chunks.append("\n")
                p_text = html.unescape("".join(chunks)).strip()
                if p_text:
                    paragraphs.append(p_text)
        return "\n\n".join(paragraphs), ".docx"
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read(), ext or ".txt"


def detect_mode(text: str, ext: str = "") -> str:
    """Heuristically classify text into research, technical, everyday, or narrative."""
    if ext == ".tex":
        return "research"
    sample = text[:8000]
    strong_research = len(RESEARCH_STRONG_CUES_RE.findall(sample))
    domain_research = len(RESEARCH_DOMAIN_CUES_RE.findall(sample))
    research_score = strong_research * 2 + domain_research
    tech_hits = len(TECH_CUES_RE.findall(sample))
    narrative_hits = len(NARRATIVE_CUES_RE.findall(sample))

    if tech_hits >= 3 and tech_hits > research_score:
        return "technical"
    if research_score >= 2 and research_score >= tech_hits:
        return "research"
    if research_score >= 1 and tech_hits == 0 and narrative_hits < 2:
        return "research"
    if tech_hits >= 3:
        return "technical"
    if narrative_hits >= 3:
        return "narrative"
    return "everyday"


@dataclass
class ParagraphBlock:
    lines: List[Tuple[int, str]]
    is_heading: bool = False
    is_list_item: bool = False

    def unwrap(self, is_tex: bool) -> Tuple[str, str, List[Tuple[int, int, int]]]:
        """Return (unwrapped_raw, unwrapped_masked, [(start, end, line_no), ...])."""
        raw_parts: List[str] = []
        masked_parts: List[str] = []
        spans: List[Tuple[int, int, int]] = []
        offset = 0
        for idx, (line_no, line_text) in enumerate(self.lines):
            stripped = line_text.strip()
            if stripped.startswith(">"):
                stripped = stripped.lstrip(">").lstrip()
            masked = _mask_inline_non_prose(stripped, is_tex)
            if idx > 0:
                raw_parts.append(" ")
                masked_parts.append(" ")
                offset += 1
            start = offset
            raw_parts.append(stripped)
            masked_parts.append(masked)
            offset += len(stripped)
            spans.append((start, offset, line_no))
        return "".join(raw_parts), "".join(masked_parts), spans


def offset_to_line(offset: int, spans: Sequence[Tuple[int, int, int]]) -> int:
    """Map character offset in unwrapped paragraph back to exact 1-based line number."""
    for start, end, line_no in spans:
        if start <= offset <= end:
            return line_no
    return spans[-1][2] if spans else 1


def extract_prose_blocks(text: str, ext: str) -> Tuple[List[ParagraphBlock], List[Tuple[int, str]]]:
    """Extract paragraph blocks and active non-ignored lines while skipping code/math/comments."""
    is_tex = ext == ".tex"
    lines = text.splitlines()
    blocks: List[ParagraphBlock] = []
    active_lines: List[Tuple[int, str]] = []
    current_lines: List[Tuple[int, str]] = []

    in_ignore = False
    in_fence = False
    fence_char = ""
    fence_len = 0
    in_html_comment = False
    in_tex_display_math = False
    tex_env_stack: List[str] = []

    def flush_paragraph() -> None:
        nonlocal current_lines
        if current_lines:
            blocks.append(ParagraphBlock(lines=current_lines, is_heading=False, is_list_item=False))
            current_lines = []

    start_idx = 0
    if lines and lines[0].strip() == "---" and not is_tex:
        for j in range(1, min(len(lines), 80)):
            if lines[j].strip() in ("---", "..."):
                start_idx = j + 1
                break

    for idx in range(start_idx, len(lines)):
        line_no = idx + 1
        raw_line = lines[idx]
        stripped = raw_line.strip()

        if IGNORE_START_HTML_RE.search(raw_line) or IGNORE_START_TEX_RE.search(raw_line):
            flush_paragraph()
            in_ignore = True
            continue
        if IGNORE_END_HTML_RE.search(raw_line) or IGNORE_END_TEX_RE.search(raw_line):
            flush_paragraph()
            in_ignore = False
            continue
        if in_ignore:
            continue

        if not in_fence:
            fm = FENCE_OPEN_RE.match(raw_line)
            if fm:
                flush_paragraph()
                in_fence = True
                fence_char = fm.group(1)[0]
                fence_len = len(fm.group(1))
                continue
        else:
            if re.match(rf"^\s*{re.escape(fence_char)}{{{fence_len},}}\s*$", raw_line):
                in_fence = False
            continue

        if in_html_comment:
            if "-->" in raw_line:
                in_html_comment = False
            continue
        if "<!--" in raw_line:
            if "-->" not in raw_line:
                flush_paragraph()
                in_html_comment = True
                continue
            raw_line = re.sub(r"<!--.*?-->", "", raw_line)
            stripped = raw_line.strip()
            if not stripped:
                continue

        if in_tex_display_math:
            if "$$" in raw_line or "\\]" in raw_line:
                in_tex_display_math = False
            continue
        if stripped.startswith("$$") or stripped.startswith("\\["):
            flush_paragraph()
            if not (stripped.endswith("$$") and len(stripped) > 2) and not stripped.endswith("\\]"):
                in_tex_display_math = True
            continue

        if is_tex or "\\" in raw_line:
            begin_m = re.findall(r"\\begin\{([^}]+)\}", raw_line)
            end_m = re.findall(r"\\end\{([^}]+)\}", raw_line)
            for env in begin_m:
                if env in SKIP_TEX_ENVS:
                    flush_paragraph()
                    tex_env_stack.append(env)
            if tex_env_stack:
                for env in end_m:
                    if tex_env_stack and tex_env_stack[-1] == env:
                        tex_env_stack.pop()
                continue

        if is_tex or stripped.startswith("%"):
            cleaned = _strip_tex_comment(raw_line)
            if not cleaned.strip():
                continue
            raw_line = cleaned
            stripped = raw_line.strip()

        if not stripped:
            flush_paragraph()
            continue

        if MD_HR_RE.match(raw_line):
            flush_paragraph()
            continue

        if not is_tex and MD_PIPE_TABLE_RE.match(raw_line):
            flush_paragraph()
            continue

        if is_tex and TEX_PREAMBLE_RE.match(raw_line):
            flush_paragraph()
            continue

        active_lines.append((line_no, raw_line))

        if MD_HEADING_RE.match(raw_line) or (is_tex and TEX_SECTION_RE.match(raw_line)):
            flush_paragraph()
            blocks.append(ParagraphBlock(lines=[(line_no, raw_line)], is_heading=True))
            continue

        if MD_LIST_ITEM_RE.match(raw_line):
            flush_paragraph()
            blocks.append(ParagraphBlock(lines=[(line_no, raw_line)], is_heading=False, is_list_item=True))
            continue

        current_lines.append((line_no, raw_line))

    flush_paragraph()
    return blocks, active_lines


def split_sentences(text: str) -> List[str]:
    """Split text into sentences while protecting academic abbreviations and decimals."""
    if not text.strip():
        return []
    sentinel = "\ue000"
    masked = re.sub(r"(?<=\d)\.(?=\d)", sentinel, text)
    masked = masked.replace("...", sentinel * 3)
    for pat in ABBREV_PATTERNS:
        masked = pat.sub(lambda m: m.group(0).replace(".", sentinel), masked)
    masked = re.sub(r"\b([A-Z])\.(?=\s+[A-Z])", lambda m: m.group(1) + sentinel, masked)

    parts = re.split(r"(?<=[.!?])(?:[\"”’)\]]*)\s+", masked.strip())
    sentences: List[str] = []
    for part in parts:
        restored = part.replace(sentinel, ".").strip()
        if restored and WORD_RE.search(restored):
            sentences.append(restored)
    return sentences


def count_words(text: str, is_tex: bool = False) -> int:
    neutral = _neutralize_inline_for_words(text, is_tex)
    if is_tex:
        neutral = re.sub(r"\\cite[a-z]*\*?(?:\[[^\]]*\])*\{[^}]*\}", " citetoken ", neutral)
        neutral = re.sub(r"\\[A-Za-z]+\*?", " ", neutral)
    return len(WORD_RE.findall(neutral))


def _pstdev_cv(values: Sequence[float]) -> float:
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    if mean <= 0:
        return 0.0
    return statistics.pstdev(values) / mean


def _select_non_overlapping(candidates: List[Tuple[int, int, Dict[str, Any]]]) -> List[Dict[str, Any]]:
    """Keep highest-weight match across overlapping character spans."""
    candidates.sort(key=lambda item: (-float(item[2]["weight"]), item[0], -(item[1] - item[0])))
    accepted: List[Tuple[int, int, Dict[str, Any]]] = []
    for start, end, finding in candidates:
        overlaps = any(not (end <= a_start or start >= a_end) for a_start, a_end, _ in accepted)
        if not overlaps:
            accepted.append((start, end, finding))
    return [item[2] for item in accepted]


def audit_text(text: str, mode: str = "auto", source: str = "<text>", ext: str = "") -> Dict[str, Any]:
    """Audit text and return structured slop metrics and findings."""
    if mode not in VALID_MODES:
        raise ValueError(f"Invalid mode '{mode}'. Expected one of {VALID_MODES}.")

    if not ext:
        ext = os.path.splitext(source)[1].lower()
    resolved_mode = detect_mode(text, ext) if mode == "auto" else mode
    is_tex = ext == ".tex"

    blocks, active_lines = extract_prose_blocks(text, ext)
    findings: List[Dict[str, Any]] = []

    total_words = 0
    prose_paragraphs_words: List[int] = []
    prose_sentences: List[Tuple[str, int]] = []
    em_dash_count = 0

    for block in blocks:
        unwrapped_raw, unwrapped_masked, spans = block.unwrap(is_tex)
        if not unwrapped_raw.strip():
            continue

        block_words = count_words(unwrapped_raw, is_tex)
        total_words += block_words

        if not block.is_heading:
            em_dash_count += _count_em_dashes(unwrapped_masked, is_tex)
            if not block.is_list_item:
                prose_paragraphs_words.append(block_words)

        block_candidates: List[Tuple[int, int, Dict[str, Any]]] = []
        for rule in PATTERN_RULES:
            if rule.modes and resolved_mode not in rule.modes:
                continue
            for m in rule.regex.finditer(unwrapped_masked):
                matched_text = unwrapped_raw[m.start() : m.end()]
                matched_lower = matched_text.lower()

                if rule.rule_id == "the-of-chain" and any(ex in matched_lower for ex in THE_OF_CHAIN_EXCLUSIONS):
                    continue
                if rule.rule_id == "synergy" and resolved_mode == "research":
                    if not CORPORATE_CONTEXT_RE.search(unwrapped_masked):
                        continue

                weight = rule.weight
                if rule.rule_id == "unprecedented" and resolved_mode == "research":
                    weight = 0.6

                line_no = offset_to_line(m.start(), spans)
                block_candidates.append(
                    (
                        m.start(),
                        m.end(),
                        {
                            "rule_id": rule.rule_id,
                            "layer": rule.layer,
                            "category": rule.category,
                            "line": line_no,
                            "match": matched_text,
                            "message": rule.message,
                            "weight": weight,
                        },
                    )
                )

        findings.extend(_select_non_overlapping(block_candidates))

        if not block.is_heading:
            block_sents = split_sentences(unwrapped_raw)
            search_pos = 0
            pileup_limit = 2 if resolved_mode == "technical" else 3
            for sent in block_sents:
                pos = unwrapped_raw.find(sent[:24], search_pos)
                if pos == -1:
                    pos = search_pos
                else:
                    search_pos = pos + len(sent)
                line_no = offset_to_line(pos, spans)
                prose_sentences.append((sent, line_no))

                sent_masked = _mask_inline_non_prose(sent, is_tex)
                if _count_em_dashes(sent_masked, is_tex) >= pileup_limit:
                    findings.append(
                        {
                            "rule_id": "em-dash-pileup",
                            "layer": 3,
                            "category": "formatting",
                            "line": line_no,
                            "match": sent[:80],
                            "message": f"Multiple em-dashes (>={pileup_limit}) in a single sentence",
                            "weight": 2.5,
                        }
                    )

    if resolved_mode == "research":
        for idx, (sent, line_no) in enumerate(prose_sentences):
            sent_masked = _mask_inline_non_prose(sent, is_tex)
            if SIGNIFICANT_RE.search(sent_masked):
                window_parts = [sent]
                if idx > 0:
                    window_parts.append(prose_sentences[idx - 1][0])
                if idx + 1 < len(prose_sentences):
                    window_parts.append(prose_sentences[idx + 1][0])
                if not STAT_CONTEXT_RE.search(" ".join(window_parts)):
                    for m in SIGNIFICANT_RE.finditer(sent_masked):
                        findings.append(
                            {
                                "rule_id": "unsupported-significance",
                                "layer": 1,
                                "category": "lexical",
                                "line": line_no,
                                "match": sent[m.start() : m.end()],
                                "message": "Unqualified 'significant(ly)' without nearby statistical evidence",
                                "weight": 0.45,
                            }
                        )

    signpost_hits: List[Tuple[int, str]] = []
    for block in blocks:
        _, unwrapped_masked, spans = block.unwrap(is_tex)
        for m in SIGNPOST_RE.finditer(unwrapped_masked):
            signpost_hits.append((offset_to_line(m.start(), spans), m.group(1)))
    signpost_threshold = 2 if total_words < 250 else 3
    if len(signpost_hits) >= signpost_threshold:
        findings.append(
            {
                "rule_id": "formulaic-signposts",
                "layer": 2,
                "category": "syntactic",
                "line": signpost_hits[0][0],
                "match": ", ".join(h[1] for h in signpost_hits[:4]),
                "message": f"Overuse of formulaic sentence signposts ({len(signpost_hits)} occurrences)",
                "weight": 3.0,
            }
        )

    consec_bold = 0
    bold_start_line = 0
    reported_bold_runs: Set[int] = set()
    prev_line_no = -10
    for line_no, line_text in active_lines:
        if BOLD_BULLET_RE.match(line_text) and (consec_bold == 0 or line_no - prev_line_no <= 2):
            if consec_bold == 0:
                bold_start_line = line_no
            consec_bold += 1
        else:
            if consec_bold >= 3 and bold_start_line not in reported_bold_runs:
                reported_bold_runs.add(bold_start_line)
                findings.append(
                    {
                        "rule_id": "bold-lead-bullet-wall",
                        "layer": 3,
                        "category": "formatting",
                        "line": bold_start_line,
                        "match": f"{consec_bold} consecutive bold-lead bullets",
                        "message": f"Bold-lead bullet wall ({consec_bold} consecutive '- **Label:**' items)",
                        "weight": 3.5,
                    }
                )
            consec_bold = 1 if BOLD_BULLET_RE.match(line_text) else 0
            bold_start_line = line_no if consec_bold else 0
        prev_line_no = line_no
    if consec_bold >= 3 and bold_start_line not in reported_bold_runs:
        findings.append(
            {
                "rule_id": "bold-lead-bullet-wall",
                "layer": 3,
                "category": "formatting",
                "line": bold_start_line,
                "match": f"{consec_bold} consecutive bold-lead bullets",
                "message": f"Bold-lead bullet wall ({consec_bold} consecutive '- **Label:**' items)",
                "weight": 3.5,
            }
        )

    emoji_lines = [ln for ln, lt in active_lines if EMOJI_BULLET_RE.match(lt)]
    emoji_threshold = 1 if resolved_mode == "research" else 2
    if len(emoji_lines) >= emoji_threshold:
        findings.append(
            {
                "rule_id": "emoji-bullet-list",
                "layer": 3,
                "category": "formatting",
                "line": emoji_lines[0],
                "match": f"{len(emoji_lines)} emoji-prefixed lines",
                "message": f"Emoji-bullet list formatting ({len(emoji_lines)} lines)",
                "weight": 3.0,
            }
        )

    triple_hits: List[Tuple[int, str]] = []
    for block in blocks:
        if block.is_heading:
            continue
        _, unwrapped_masked, spans = block.unwrap(is_tex)
        for m in RULE_OF_THREE_RE.finditer(unwrapped_masked):
            triple_hits.append((offset_to_line(m.start(), spans), m.group(0)))
    triple_rate = (len(triple_hits) / total_words) * 1000.0 if total_words > 0 else 0.0
    if len(triple_hits) >= 4 and triple_rate > 8.0:
        findings.append(
            {
                "rule_id": "rule-of-three-spam",
                "layer": 3,
                "category": "formatting",
                "line": triple_hits[0][0],
                "match": triple_hits[0][1],
                "message": f"Rule-of-three triple-item spam ({len(triple_hits)} instances, {triple_rate:.1f}/1k)",
                "weight": 2.5,
            }
        )

    em_dash_per_1k = round((em_dash_count / total_words) * 1000.0, 2) if total_words > 0 else 0.0
    if resolved_mode == "narrative":
        em_dash_limit = 22.0
        em_dash_min_count = 6
    elif resolved_mode == "research":
        em_dash_limit = 4.0
        em_dash_min_count = 3
    elif resolved_mode == "technical":
        em_dash_limit = 4.0
        em_dash_min_count = 2
    else:
        em_dash_limit = 6.0
        em_dash_min_count = 3
    if em_dash_count >= em_dash_min_count and total_words >= 20 and em_dash_per_1k > em_dash_limit:
        findings.append(
            {
                "rule_id": "em-dash-spike",
                "layer": 3,
                "category": "formatting",
                "line": 1,
                "match": f"{em_dash_per_1k}/1k",
                "message": f"Em-dash density {em_dash_per_1k}/1k exceeds {em_dash_limit}/1k limit for {resolved_mode} mode",
                "weight": 4.0,
            }
        )

    sentence_word_counts = [float(count_words(s, is_tex)) for s, _ in prose_sentences]
    sentence_length_cv = round(_pstdev_cv(sentence_word_counts), 3)
    if len(prose_sentences) >= 10 and total_words >= 250 and sentence_length_cv < 0.25:
        findings.append(
            {
                "rule_id": "monotone-sentences",
                "layer": 4,
                "category": "discourse",
                "line": prose_sentences[0][1],
                "match": f"CV={sentence_length_cv}",
                "message": f"Monotone sentence cadence ({len(prose_sentences)} sentences, {total_words} words, CV={sentence_length_cv} < 0.25)",
                "weight": 3.5,
            }
        )

    paragraph_length_cv = round(_pstdev_cv([float(w) for w in prose_paragraphs_words]), 3)
    long_paragraphs = [float(w) for w in prose_paragraphs_words if w >= 20]
    if len(long_paragraphs) >= 5:
        long_para_cv = _pstdev_cv(long_paragraphs)
        if long_para_cv < 0.18:
            findings.append(
                {
                    "rule_id": "uniform-paragraphs",
                    "layer": 4,
                    "category": "discourse",
                    "line": 1,
                    "match": f"{len(long_paragraphs)} paras, CV={round(long_para_cv, 3)}",
                    "message": f"Uniform paragraph lengths ({len(long_paragraphs)} >=20w paragraphs with CV={round(long_para_cv, 3)} < 0.18)",
                    "weight": 3.5,
                }
            )

    # Layer 4: 2-word sentence openers (>=10 sentences and >=250 words), ignoring article bigrams
    if len(prose_sentences) >= 10 and total_words >= 250:
        sent_bigrams: List[Tuple[Optional[str], int]] = []
        for sent, line_no in prose_sentences:
            words_2 = re.findall(r"[A-Za-z]+", sent[:80])
            if len(words_2) >= 2:
                w1, w2 = words_2[0].lower(), words_2[1].lower()
                if w1 in ARTICLE_WORDS:
                    sent_bigrams.append((None, line_no))
                else:
                    sent_bigrams.append((f"{w1} {w2}", line_no))
            else:
                sent_bigrams.append((None, line_no))

        flagged_opener = False
        prev_bg: Optional[str] = None
        run_len = 0
        run_line = 1
        for bg, ln in sent_bigrams:
            if bg is not None and bg == prev_bg:
                run_len += 1
                if run_len == 3:
                    findings.append(
                        {
                            "rule_id": "repeated-openers",
                            "layer": 4,
                            "category": "discourse",
                            "line": run_line,
                            "match": bg,
                            "message": f"Repeated 2-word sentence opener '{bg}' (>=3 consecutive sentences)",
                            "weight": 3.0,
                        }
                    )
                    flagged_opener = True
                    break
            elif bg is not None:
                prev_bg = bg
                run_len = 1
                run_line = ln
            else:
                prev_bg = None
                run_len = 0

        if not flagged_opener:
            non_article_bgs = [(bg, ln) for bg, ln in sent_bigrams if bg is not None]
            if non_article_bgs:
                counts = Counter(bg for bg, _ in non_article_bgs)
                max_count = max(counts.values())
                if max_count / len(prose_sentences) >= 0.30:
                    top_bg = sorted(bg for bg, c in counts.items() if c == max_count)[0]
                    first_line = next(ln for bg, ln in non_article_bgs if bg == top_bg)
                    pct = round((max_count / len(prose_sentences)) * 100.0, 1)
                    findings.append(
                        {
                            "rule_id": "repeated-openers",
                            "layer": 4,
                            "category": "discourse",
                            "line": first_line,
                            "match": top_bg,
                            "message": f"Repeated 2-word sentence opener '{top_bg}' ({max_count}/{len(prose_sentences)} sentences, {pct}%)",
                            "weight": 3.0,
                        }
                    )

    # Layer 1 (research): novel-overuse (>1 occurrence of "novel" in prose)
    if resolved_mode == "research":
        novel_hits: List[Tuple[int, str]] = []
        for block in blocks:
            if block.is_heading:
                continue
            _, unwrapped_masked, spans = block.unwrap(is_tex)
            for m in NOVEL_RE.finditer(unwrapped_masked):
                novel_hits.append((offset_to_line(m.start(), spans), m.group(0)))
        if len(novel_hits) > 1:
            novel_penalty = round(2.0 * min(len(novel_hits) - 1, 3), 2)
            findings.append(
                {
                    "rule_id": "novel-overuse",
                    "layer": 1,
                    "category": "lexical",
                    "line": novel_hits[1][0],
                    "match": f"novel ({len(novel_hits)} occurrences)",
                    "message": "Use 'novel' at most once; state what changed instead.",
                    "weight": novel_penalty,
                }
            )

    # Layer 2: colon-teaser-overuse (>=2 sentences starting with "The result:", etc.)
    colon_teasers: List[Tuple[int, str]] = []
    for sent, line_no in prose_sentences:
        m = COLON_TEASER_RE.match(sent)
        if m:
            colon_teasers.append((line_no, m.group(0).strip()))
    if len(colon_teasers) >= 2:
        findings.append(
            {
                "rule_id": "colon-teaser-overuse",
                "layer": 2,
                "category": "syntactic",
                "line": colon_teasers[0][0],
                "match": "; ".join(t[1] for t in colon_teasers[:3]),
                "message": "Replace repeated colon teasers ('The result: ...') with direct declarative sentences.",
                "weight": 3.0,
            }
        )

    # Layer 4: transition-overuse (>=10 sentences & >=250 words & >20% opening with transition adverbs)
    if len(prose_sentences) >= 10 and total_words >= 250:
        trans_hits: List[Tuple[int, str]] = []
        for sent, line_no in prose_sentences:
            m = TRANSITION_OPENER_RE.match(sent)
            if m:
                trans_hits.append((line_no, m.group(0).strip()))
        if len(trans_hits) / len(prose_sentences) > 0.20:
            findings.append(
                {
                    "rule_id": "transition-overuse",
                    "layer": 4,
                    "category": "discourse",
                    "line": trans_hits[0][0],
                    "match": f"{len(trans_hits)}/{len(prose_sentences)} sentences",
                    "message": "Over 20% of sentences open with transition adverbs; let shared concepts link sentences.",
                    "weight": 4.0,
                }
            )

    findings.sort(key=lambda f: (f["line"], f["layer"], f["rule_id"]))

    flat_rule_ids = {
        "llm-chat-residue",
        "novel-overuse",
        "colon-teaser-overuse",
        "transition-overuse",
    }
    category_counts = {"lexical": 0, "syntactic": 0, "formatting": 0, "discourse": 0}
    density_weight = 0.0
    rhythm_penalty = 0.0
    flat_penalty = 0.0
    for f in findings:
        category_counts[f["category"]] = category_counts.get(f["category"], 0) + 1
        if f["rule_id"] in flat_rule_ids:
            flat_penalty += float(f["weight"])
        elif f["layer"] == 4:
            rhythm_penalty += float(f["weight"])
        else:
            density_weight += float(f["weight"])

    bounded_rhythm = min(rhythm_penalty, 9.0)
    per_1k_score = (density_weight / max(total_words, 100)) * 1000.0 if total_words > 0 else 0.0
    slop_index = round(per_1k_score + bounded_rhythm + flat_penalty, 2) if total_words > 0 else 0.0
    if slop_index < 5.0:
        band = "clean"
    elif slop_index < 15.0:
        band = "mild"
    elif slop_index < 30.0:
        band = "heavy"
    else:
        band = "severe"

    return {
        "source": source,
        "mode": resolved_mode,
        "words": total_words,
        "sentences": len(prose_sentences),
        "paragraphs": len(prose_paragraphs_words),
        "slop_index": slop_index,
        "band": band,
        "em_dash_count": em_dash_count,
        "em_dash_per_1k": em_dash_per_1k,
        "sentence_length_cv": sentence_length_cv,
        "paragraph_length_cv": paragraph_length_cv,
        "category_counts": category_counts,
        "findings": findings,
    }


def format_human_report(result: Dict[str, Any]) -> str:
    lines = [
        f"File: {result['source']} (mode={result['mode']})",
        f"Slop Index: {result['slop_index']:.2f} [{result['band']}] | "
        f"Words: {result['words']} | Sentences: {result['sentences']} | Paragraphs: {result['paragraphs']}",
        f"Em-dashes/1k: {result['em_dash_per_1k']:.2f} | "
        f"Sentence CV: {result['sentence_length_cv']:.3f} | Paragraph CV: {result['paragraph_length_cv']:.3f}",
        f"Categories: lexical={result['category_counts']['lexical']}, "
        f"syntactic={result['category_counts']['syntactic']}, "
        f"formatting={result['category_counts']['formatting']}, "
        f"discourse={result['category_counts']['discourse']}",
    ]
    if result["findings"]:
        lines.append("Findings:")
        for f in result["findings"]:
            lines.append(f"  L{f['line']} [{f['category']}/{f['rule_id']}] {f['message']} (\"{f['match']}\")")
    else:
        lines.append("Findings: none")
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="audit.py",
        description="Audit prose for AI-slop patterns offline (Python 3.9+ stdlib).",
    )
    parser.add_argument("paths", nargs="*", help="Input file path(s) (.md, .tex, .docx, .txt)")
    parser.add_argument("--stdin", action="store_true", help="Read text from standard input")
    parser.add_argument("--mode", choices=VALID_MODES, default="auto", help="Writing mode (default: auto)")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--max", dest="max_slop", type=float, default=None, help="Fail (exit 1) if slop_index > FLOAT")
    parser.add_argument("--quiet", action="store_true", help="Suppress stdout report")

    args = parser.parse_args(argv)
    if not args.paths and not args.stdin:
        parser.error("Provide at least one file path or --stdin.")

    results: List[Dict[str, Any]] = []
    if args.stdin:
        stdin_text = sys.stdin.read()
        results.append(audit_text(stdin_text, mode=args.mode, source="<stdin>", ext=".txt"))

    for path in args.paths:
        if not os.path.isfile(path):
            print(f"Error: file not found: {path}", file=sys.stderr)
            return 2
        try:
            content, ext = read_input_file(path)
        except Exception as exc:
            print(f"Error reading {path}: {exc}", file=sys.stderr)
            return 2
        results.append(audit_text(content, mode=args.mode, source=path, ext=ext))

    exceeded = args.max_slop is not None and any(r["slop_index"] > args.max_slop for r in results)

    if not args.quiet:
        if args.json:
            payload: Any = results[0] if len(results) == 1 else {
                "files": results,
                "max_slop_index": max(r["slop_index"] for r in results),
                "exceeded": exceeded,
            }
            print(json.dumps(payload, indent=2))
        else:
            print("\n\n".join(format_human_report(r) for r in results))

    return 1 if exceeded else 0


if __name__ == "__main__":
    sys.exit(main())
