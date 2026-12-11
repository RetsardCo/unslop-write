#!/usr/bin/env python3
"""Pure Python stdlib editorial SVG chart generator (light & dark themes)."""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

BENCH_DIR = Path(__file__).resolve().parent
REPO_ROOT = BENCH_DIR.parent
RESULTS_DIR = BENCH_DIR / "results"
OUT_DIR = REPO_ROOT / "docs" / "charts"

SERIF_STACK = "'Iowan Old Style', 'Palatino Linotype', Palatino, 'Book Antiqua', Georgia, 'Times New Roman', serif"
SANS_STACK = "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO_STACK = "'SF Mono', ui-monospace, 'Cascadia Mono', Menlo, Consolas, monospace"

THEMES: Dict[str, Dict[str, str]] = {
    "light": {
        "bg": "#FFFFFF",
        "surface": "#F7F6F2",
        "rule": "#E2E0D8",
        "grid": "#EEEDE8",
        "ink": "#141413",
        "ink_muted": "#55544F",
        "accent_verify": "#1E3A5F",
        "accent_secondary": "#4E5B6B",
        "accent_redline": "#B91C1C",
        "redline_tint": "#FEF2F2",
        "bar_bg": "#E7E5DC",
    },
    "dark": {
        "bg": "#0D1117",
        "surface": "#141921",
        "rule": "#272D36",
        "grid": "#1C222B",
        "ink": "#F0EFEA",
        "ink_muted": "#9CA0A6",
        "accent_verify": "#7AA2D4",
        "accent_secondary": "#8C94A0",
        "accent_redline": "#EF7D74",
        "redline_tint": "#291619",
        "bar_bg": "#212730",
    },
}

LEGACY_FILES = (
    "hero-light.svg",
    "hero-dark.svg",
    "calibration-light.svg",
    "calibration-dark.svg",
    "verify-gate-light.svg",
    "verify-gate-dark.svg",
)


def _esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def _svg_header(width: int, height: int, title: str, desc: str, theme: Dict[str, str]) -> List[str]:
    return [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'width="{width}" height="{height}" role="img" aria-label="{_esc(title)}">'
        ),
        f"  <title>{_esc(title)}</title>",
        f"  <desc>{_esc(desc)}</desc>",
        (
            f'  <rect x="0" y="0" width="{width}" height="{height}" rx="10" '
            f'fill="{theme["bg"]}" stroke="{theme["rule"]}" stroke-width="1"/>'
        ),
    ]


def _render_hero(
    theme_name: str,
    cal: Dict[str, Any],
    gate: Dict[str, Any],
    perf: Dict[str, Any],
    trig: Dict[str, Any],
) -> str:
    t = THEMES[theme_name]
    w, h = 880, 336
    lines = _svg_header(
        w,
        h,
        "unslop-write Editorial Proofreading Specimen and Verified Benchmarks",
        "Editorial redline proof showing citation and statistical preservation alongside offline benchmark figures.",
        t,
    )

    # Top eyebrow bar
    lines.append(
        f'  <text x="36" y="34" font-family="{SANS_STACK}" font-size="10" font-weight="600" '
        f'letter-spacing="1.1" fill="{t["ink_muted"]}">'
        f"UNSLOP-WRITE SUITE (11 SKILLS)  &#xB7;  OFFLINE AUDIT &amp; VERIFICATION</text>"
    )
    lines.append(
        f'  <text x="844" y="34" text-anchor="end" font-family="{SANS_STACK}" font-size="10.5" '
        f'fill="{t["ink_muted"]}">Python 3.9+ stdlib  &#xB7;  Zero network</text>'
    )
    lines.append(f'  <line x1="36" y1="48" x2="844" y2="48" stroke="{t["rule"]}" stroke-width="1"/>')

    # Editorial Proofreader's Redline Specimen sheet
    lines.append(
        f'  <rect x="36" y="64" width="808" height="150" rx="6" '
        f'fill="{t["surface"]}" stroke="{t["rule"]}" stroke-width="1"/>'
    )
    lines.append(
        f'  <text x="56" y="88" font-family="{SANS_STACK}" font-size="9.5" font-weight="600" '
        f'letter-spacing="1.1" fill="{t["accent_redline"]}">REDLINE SPECIMEN</text>'
    )
    lines.append(
        f'  <text x="824" y="88" text-anchor="end" font-family="{MONO_STACK}" font-size="10.5" '
        f'fill="{t["accent_verify"]}">Slop Index 53.0 &#x2192; 0.0  &#xB7;  0 citations dropped  &#xB7;  0 facts invented</text>'
    )
    lines.append(f'  <line x1="56" y1="100" x2="824" y2="100" stroke="{t["grid"]}" stroke-width="1"/>')

    # Three flowing editorial serif lines using <tspan> so browser typography never collides
    lines.append(
        f'  <text x="56" y="128" font-family="{SERIF_STACK}" font-size="15.5" fill="{t["ink"]}">'
        f'<tspan fill="{t["accent_redline"]}" text-decoration="line-through">In today&#x27;s rapidly evolving landscape,</tspan>'
        f" Adaptive quantization encoders bound</text>"
    )
    lines.append(
        f'  <text x="56" y="158" font-family="{SERIF_STACK}" font-size="15.5" fill="{t["ink"]}">'
        f"symbol-rate variance across 48 nodes "
        f'<tspan font-family="{MONO_STACK}" font-size="13" font-weight="600" fill="{t["accent_verify"]}">\\cite{{smith2024, lee2025}}</tspan>'
        f", cutting</text>"
    )
    lines.append(
        f'  <text x="56" y="188" font-family="{SERIF_STACK}" font-size="15.5" fill="{t["ink"]}">'
        f"overhead and raising stability ("
        f'<tspan font-family="{MONO_STACK}" font-size="13" font-weight="600" fill="{t["accent_verify"]}">p &lt; 0.01, 95% CI 7.1&#x2013;11.7 kbps</tspan>'
        f").</text>"
    )

    lines.append(f'  <line x1="36" y1="234" x2="844" y2="234" stroke="{t["rule"]}" stroke-width="1"/>')

    # Bottom 4-column typographic stat strip (plain whitespace + fine vertical hairlines)
    held = cal["held_out_clean_rates"]
    clean_rates = [held[m]["clean_rate"] for m in ("research", "technical", "everyday", "narrative")]
    min_clean = min(clean_rates) * 100.0
    max_clean = max(clean_rates) * 100.0
    sens = cal["sensitivity_2024_2025_vs_2012_2018"]
    overall_gate = gate["overall"]
    md_2k = next((c for c in perf["cells"] if c["format"] == ".md" and c["target_words"] == 2000), perf["cells"][0])

    cols = [
        (
            36,
            f"{min_clean:.0f}%&#x2013;{max_clean:.0f}%",
            "Pre-LLM clean rate",
            f"4 held-out modes \u00b7 AUROC {sens['auroc']:.2f}",
            t["ink"],
        ),
        (
            256,
            f"{overall_gate['f1']:.4f}",
            f"Verify Gate F1 (n = {gate['in_scope_pairs']})",
            f"{overall_gate['recall']*100:.0f}% recall \u00b7 {overall_gate['far']*100:.0f}% false alarms",
            t["accent_verify"],
        ),
        (
            458,
            f"{trig['passed']} / {trig['total']}",
            "Suite trigger routing",
            f"11 skills \u00b7 {trig['positive_count']} pos \u00b7 {trig['negative_count']} neg",
            t["ink"],
        ),
        (
            660,
            f"{md_2k['median_ms']:.1f} ms",
            "Median per 2k words",
            f"{md_2k['words_per_sec']:,.0f} words/s (.md stdlib)",
            t["ink"],
        ),
    ]

    for div_x in (238, 440, 642):
        lines.append(f'  <line x1="{div_x}" y1="252" x2="{div_x}" y2="314" stroke="{t["rule"]}" stroke-width="1"/>')

    for cx, big_val, label, sub, val_color in cols:
        lines.append(
            f'  <text x="{cx}" y="274" font-family="{SERIF_STACK}" font-size="24" font-weight="600" '
            f'letter-spacing="-0.3" fill="{val_color}">{big_val}</text>'
        )
        lines.append(
            f'  <text x="{cx}" y="294" font-family="{SANS_STACK}" font-size="11.5" font-weight="600" '
            f'fill="{t["ink"]}">{_esc(label)}</text>'
        )
        lines.append(
            f'  <text x="{cx}" y="311" font-family="{SANS_STACK}" font-size="10.5" '
            f'fill="{t["ink_muted"]}">{_esc(sub)}</text>'
        )

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def _render_calibration(theme_name: str, cal: Dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 880, 436
    lines = _svg_header(
        w,
        h,
        "Pre-LLM Human Clean Rates and ESL Proxy Parity",
        "Tufte dot-and-whisker chart of clean rates (< 5.0 slop index) on a 50% to 100% scale with Wilson 95% confidence intervals.",
        t,
    )

    lines.append(
        f'  <text x="36" y="38" font-family="{SERIF_STACK}" font-size="20" font-weight="600" '
        f'letter-spacing="-0.2" fill="{t["ink"]}">Pre-LLM Human Clean Rates &amp; International Parity</text>'
    )
    lines.append(
        f'  <text x="36" y="60" font-family="{SANS_STACK}" font-size="12" fill="{t["ink_muted"]}">'
        f"Share of pre-LLM texts passing under --max 5 (dots show clean rate; whiskers show Wilson 95% CIs)</text>"
    )

    held = cal["held_out_clean_rates"]
    esl = cal["esl_parity"]
    group1: List[Tuple[str, Dict[str, Any], str]] = [
        (f"Research abstracts (n = {held['research']['n']})", held["research"], t["accent_verify"]),
        (f"Technical PEPs & RFCs (n = {held['technical']['n']})", held["technical"], t["accent_verify"]),
        (f"Everyday release notes (n = {held['everyday']['n']})", held["everyday"], t["accent_verify"]),
        (f"Narrative literature (n = {held['narrative']['n']})", held["narrative"], t["accent_verify"]),
    ]
    group2: List[Tuple[str, Dict[str, Any], str]] = [
        (f"Anglophone proxy (n = {esl['anglophone']['n']})", esl["anglophone"], t["accent_secondary"]),
        (f"Non-Anglophone proxy (n = {esl['non_anglophone']['n']})", esl["non_anglophone"], t["accent_secondary"]),
    ]

    chart_x = 240
    chart_w = 460
    axis_min = 0.50
    axis_span = 0.50
    g1_y = 98
    row_h = 38
    g2_y = 286
    axis_bottom = g2_y + len(group2) * row_h

    def x_pos(frac: float) -> float:
        clamped = max(axis_min, min(1.0, frac))
        return chart_x + ((clamped - axis_min) / axis_span) * chart_w

    # Grid lines 50..100% evenly spaced (92px apart)
    for pct in (50, 60, 70, 80, 90, 100):
        gx = x_pos(pct / 100.0)
        lines.append(
            f'  <line x1="{gx:.1f}" y1="{g1_y - 6}" x2="{gx:.1f}" y2="{axis_bottom}" '
            f'stroke="{t["grid"]}" stroke-width="1"/>'
        )
        lines.append(
            f'  <text x="{gx:.1f}" y="{axis_bottom + 18}" text-anchor="middle" '
            f'font-family="{SANS_STACK}" font-size="11" fill="{t["ink_muted"]}">{pct}%</text>'
        )

    # 85% floor dashed rule labeled cleanly at TOP
    tx = x_pos(0.85)
    lines.append(
        f'  <line x1="{tx:.1f}" y1="{g1_y - 6}" x2="{tx:.1f}" y2="{axis_bottom}" '
        f'stroke="{t["accent_redline"]}" stroke-width="1.2" stroke-dasharray="4,4"/>'
    )
    lines.append(
        f'  <text x="{tx:.1f}" y="{g1_y - 12}" text-anchor="middle" '
        f'font-family="{SANS_STACK}" font-size="10.5" font-weight="600" fill="{t["accent_redline"]}">85% floor</text>'
    )

    def draw_rows(rows: Sequence[Tuple[str, Dict[str, Any], str]], start_y: int) -> None:
        for idx, (label, st, color) in enumerate(rows):
            ry = start_y + idx * row_h
            ym = ry + 18
            rate = float(st["clean_rate"])
            ci_lo, ci_hi = st["clean_rate_ci_95"]
            lines.append(
                f'  <text x="{chart_x - 16}" y="{ym + 4}" text-anchor="end" '
                f'font-family="{SANS_STACK}" font-size="12" fill="{t["ink"]}">{_esc(label)}</text>'
            )
            # Subtle baseline track from 50% to 100%
            lines.append(
                f'  <line x1="{chart_x}" y1="{ym}" x2="{chart_x + chart_w}" y2="{ym}" '
                f'stroke="{t["grid"]}" stroke-width="1"/>'
            )
            x_lo = x_pos(float(ci_lo))
            x_hi = x_pos(float(ci_hi))
            x_dot = x_pos(rate)
            lines.append(
                f'  <line x1="{x_lo:.1f}" y1="{ym}" x2="{x_hi:.1f}" y2="{ym}" '
                f'stroke="{color}" stroke-width="2"/>'
            )
            lines.append(
                f'  <line x1="{x_lo:.1f}" y1="{ym - 4}" x2="{x_lo:.1f}" y2="{ym + 4}" '
                f'stroke="{color}" stroke-width="1.6"/>'
            )
            lines.append(
                f'  <line x1="{x_hi:.1f}" y1="{ym - 4}" x2="{x_hi:.1f}" y2="{ym + 4}" '
                f'stroke="{color}" stroke-width="1.6"/>'
            )
            lines.append(
                f'  <circle cx="{x_dot:.1f}" cy="{ym}" r="5" fill="{color}" '
                f'stroke="{t["bg"]}" stroke-width="1.5"/>'
            )
            lines.append(
                f'  <text x="{chart_x + chart_w + 18}" y="{ym + 4}" font-family="{MONO_STACK}" '
                f'font-size="11.5" font-weight="600" fill="{t["ink"]}">'
                f"{rate * 100:.1f}% ({st['clean_count']}/{st['n']})</text>"
            )

    draw_rows(group1, g1_y)

    # Separator & ESL group eyebrow
    lines.append(f'  <line x1="36" y1="258" x2="844" y2="258" stroke="{t["rule"]}" stroke-width="1"/>')
    lines.append(
        f'  <text x="36" y="276" font-family="{SANS_STACK}" font-size="9.5" font-weight="600" '
        f'letter-spacing="1.1" fill="{t["ink_muted"]}">ESL INSTITUTIONAL PROXY</text>'
    )
    draw_rows(group2, g2_y)

    # Bottom footer well below axis ticks (40px below y=380)
    lines.append(f'  <line x1="36" y1="398" x2="844" y2="398" stroke="{t["rule"]}" stroke-width="1"/>')
    dm = cal["detect_mode_research"]
    sens = cal["sensitivity_2024_2025_vs_2012_2018"]
    lines.append(
        f'  <text x="36" y="420" font-family="{SANS_STACK}" font-size="11" fill="{t["ink_muted"]}">'
        f"ESL parity gap {esl['clean_rate_gap_pp']:.2f} pp (&lt;= 5 pp target)  &#xB7;  "
        f"Research mode detection {dm['accuracy'] * 100:.1f}% ({dm['correct']}/{dm['total']})  &#xB7;  "
        f"2024&#x2013;25 AUROC {sens['auroc']:.4f}  &#xB7;  Scale starts at 50%</text>"
    )

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def _render_verify_gate(theme_name: str, gate: Dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 880, 482
    lines = _svg_header(
        w,
        h,
        "Deterministic Verification Gate Across 150 Labeled Pairs",
        "Two-column verification ledger showing catch rates across 14 adversarial classes, 40 clean rewrites, and 10 out-of-scope semantic probes.",
        t,
    )

    overall = gate["overall"]
    cm = gate["confusion_matrix"]
    oos = gate["out_of_scope_probe"]
    per_class = gate["per_class"]

    lines.append(
        f'  <text x="36" y="38" font-family="{SERIF_STACK}" font-size="20" font-weight="600" '
        f'letter-spacing="-0.2" fill="{t["ink"]}">Deterministic Verification Gate Across 150 Labeled Pairs</text>'
    )
    lines.append(
        f'  <text x="36" y="60" font-family="{SANS_STACK}" font-size="12" fill="{t["ink_muted"]}">'
        f"Offline adversarial mutations (n = {gate['adversarial_pairs']}), clean rewrites (n = {gate['clean_pairs']}), "
        f"and explicit semantic boundary probes (n = {oos['total']})</text>"
    )
    lines.append(f'  <line x1="36" y1="76" x2="844" y2="76" stroke="{t["rule"]}" stroke-width="1"/>')

    # Left column header
    adv_total = gate["adversarial_pairs"]
    adv_caught = cm["tp"]
    adv_pct = (adv_caught / adv_total * 100.0) if adv_total else 0.0
    lines.append(
        f'  <text x="36" y="98" font-family="{SANS_STACK}" font-size="10" font-weight="600" '
        f'letter-spacing="1.0" fill="{t["ink_muted"]}">ADVERSARIAL MUTATIONS CAUGHT</text>'
    )
    lines.append(
        f'  <text x="478" y="98" text-anchor="end" font-family="{MONO_STACK}" font-size="11" font-weight="600" '
        f'fill="{t["accent_verify"]}">{adv_caught} / {adv_total} ({adv_pct:.0f}%)</text>'
    )

    groups: List[Tuple[str, int, List[Tuple[str, str]]]] = [
        (
            "CITATIONS",
            118,
            [
                ("bibtex_cite", "BibTeX \\cite keys"),
                ("biblatex_natbib", "BibLaTeX & natbib"),
                ("numeric_range", "Numeric citation ranges"),
                ("author_year", "Author-year & prefixes"),
                ("footnote_bracket", "Footnotes & brackets"),
            ],
        ),
        (
            "QUANTITATIVE & TECHNICAL",
            234,
            [
                ("latex_percent", "LaTeX escaped percent"),
                ("stat_pvalue_ci", "Statistical tests & CIs"),
                ("signed_sci_unit", "Signed, sci & unit values"),
                ("duplicate_drop", "Duplicate number drops"),
                ("protected_span_drop", "Code, math & URLs"),
            ],
        ),
        (
            "FABRICATION & BOUNDS",
            350,
            [
                ("temporal_fabrication", "Temporal & date claims"),
                ("entity_acronym_fabrication", "Entities & acronyms"),
                ("emotion_fabrication", "Ungrounded emotions"),
                ("placeholder_or_ratio", "Placeholders & length"),
            ],
        ),
    ]

    for g_title, gy, items in groups:
        lines.append(
            f'  <text x="36" y="{gy}" font-family="{SANS_STACK}" font-size="9.5" font-weight="600" '
            f'letter-spacing="0.9" fill="{t["ink_muted"]}">{_esc(g_title)}</text>'
        )
        for idx, (key, human_lbl) in enumerate(items):
            ry = gy + 18 + idx * 19
            st = per_class[key]
            rate = float(st["rate"])
            count_txt = f"{st['matched_expected']}/{st['total']}"
            lines.append(
                f'  <text x="36" y="{ry}" font-family="{SANS_STACK}" font-size="11.5" '
                f'fill="{t["ink"]}">{_esc(human_lbl)}</text>'
            )
            lines.append(
                f'  <rect x="330" y="{ry - 7}" width="72" height="5" rx="2.5" fill="{t["bar_bg"]}"/>'
            )
            fw = max(2.0 if rate > 0 else 0.0, rate * 72.0)
            lines.append(
                f'  <rect x="330" y="{ry - 7}" width="{fw:.1f}" height="5" rx="2.5" fill="{t["accent_verify"]}"/>'
            )
            lines.append(
                f'  <text x="478" y="{ry}" text-anchor="end" font-family="{MONO_STACK}" font-size="11" '
                f'fill="{t["ink_muted"]}">{_esc(count_txt)}</text>'
            )

    # Vertical hairline divider
    lines.append(f'  <line x1="502" y1="90" x2="502" y2="428" stroke="{t["rule"]}" stroke-width="1"/>')

    # Right column top: Clean rewrites passed
    clean_total = gate["clean_pairs"]
    clean_passed = cm["tn"]
    lines.append(
        f'  <text x="526" y="98" font-family="{SANS_STACK}" font-size="10" font-weight="600" '
        f'letter-spacing="1.0" fill="{t["ink_muted"]}">CLEAN REWRITES PASSED</text>'
    )
    lines.append(
        f'  <text x="844" y="98" text-anchor="end" font-family="{MONO_STACK}" font-size="11" font-weight="600" '
        f'fill="{t["accent_verify"]}">{clean_passed} / {clean_total} ({overall["far"] * 100:.0f}% FAR)</text>'
    )

    clean_items = [
        ("clean_research", "Research mode"),
        ("clean_technical", "Technical mode"),
        ("clean_everyday", "Everyday mode"),
        ("clean_narrative", "Narrative mode"),
    ]
    for idx, (key, human_lbl) in enumerate(clean_items):
        ry = 124 + idx * 22
        st = per_class[key]
        rate = float(st["rate"])
        lines.append(
            f'  <text x="526" y="{ry}" font-family="{SANS_STACK}" font-size="11.5" '
            f'fill="{t["ink"]}">{_esc(human_lbl)}</text>'
        )
        lines.append(
            f'  <rect x="708" y="{ry - 7}" width="72" height="5" rx="2.5" fill="{t["bar_bg"]}"/>'
        )
        fw = max(2.0 if rate > 0 else 0.0, rate * 72.0)
        lines.append(
            f'  <rect x="708" y="{ry - 7}" width="{fw:.1f}" height="5" rx="2.5" fill="{t["accent_verify"]}"/>'
        )
        lines.append(
            f'  <text x="844" y="{ry}" text-anchor="end" font-family="{MONO_STACK}" font-size="11" '
            f'fill="{t["ink_muted"]}">{st["matched_expected"]}/{st["total"]}</text>'
        )

    lines.append(f'  <line x1="526" y1="208" x2="844" y2="208" stroke="{t["grid"]}" stroke-width="1"/>')
    lines.append(
        f'  <text x="526" y="228" font-family="{MONO_STACK}" font-size="11" fill="{t["ink_muted"]}">'
        f"TP = {cm['tp']}  &#xB7;  FP = {cm['fp']}  &#xB7;  TN = {cm['tn']}  &#xB7;  FN = {cm['fn']}</text>"
    )
    lines.append(
        f'  <text x="526" y="246" font-family="{SANS_STACK}" font-size="11.5" font-weight="600" fill="{t["ink"]}">'
        f"Recall {overall['recall'] * 100:.1f}%  &#xB7;  Precision {overall['precision'] * 100:.1f}%  &#xB7;  F1 {overall['f1']:.4f}</text>"
    )

    # Right column bottom: Explicit semantic boundary callout
    lines.append(
        f'  <rect x="526" y="274" width="318" height="148" rx="6" '
        f'fill="{t["redline_tint"]}" stroke="{t["accent_redline"]}" stroke-opacity="0.45" stroke-width="1"/>'
    )
    lines.append(
        f'  <text x="542" y="298" font-family="{SANS_STACK}" font-size="10" font-weight="600" '
        f'letter-spacing="0.9" fill="{t["accent_redline"]}">'
        f"EXPLICIT BOUNDARY  &#xB7;  {oos['caught_by_lexical_gate']} / {oos['total']} CAUGHT</text>"
    )
    boundary_lines = [
        "Pure semantic inversions &#x2014; such as swapping",
        "values between entities or flipping polarity",
        "while preserving every number &#x2014; sit outside",
        "lexical checks and require human review.",
    ]
    for bidx, bline in enumerate(boundary_lines):
        lines.append(
            f'  <text x="542" y="{324 + bidx * 20}" font-family="{SANS_STACK}" font-size="11.5" '
            f'fill="{t["ink"]}">{bline}</text>'
        )

    lines.append(f'  <line x1="36" y1="444" x2="844" y2="444" stroke="{t["rule"]}" stroke-width="1"/>')
    lines.append(
        f'  <text x="36" y="464" font-family="{SANS_STACK}" font-size="11" fill="{t["ink_muted"]}">'
        f"Source: benchmarks/results/verify-gate.json  &#xB7;  Reproduce offline: python benchmarks/verify_gate/run.py --strict</text>"
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def generate_all(results_dir: Path = RESULTS_DIR, out_dir: Path = OUT_DIR, check_only: bool = False) -> int:
    cal = json.loads((results_dir / "calibration.json").read_text(encoding="utf-8"))
    gate = json.loads((results_dir / "verify-gate.json").read_text(encoding="utf-8"))
    perf = json.loads((results_dir / "perf.json").read_text(encoding="utf-8"))
    trig = json.loads((results_dir / "trigger-evals.json").read_text(encoding="utf-8"))

    expected_files: Dict[str, str] = {}
    for theme_name in ("light", "dark"):
        expected_files[f"hero-editorial-{theme_name}.svg"] = _render_hero(theme_name, cal, gate, perf, trig)
        expected_files[f"calibration-editorial-{theme_name}.svg"] = _render_calibration(theme_name, cal)
        expected_files[f"verify-editorial-{theme_name}.svg"] = _render_verify_gate(theme_name, gate)

    if check_only:
        drift: List[str] = []
        for fname, content in expected_files.items():
            fpath = out_dir / fname
            if not fpath.is_file():
                drift.append(f"missing: {fpath}")
            elif fpath.read_text(encoding="utf-8") != content:
                drift.append(f"out of sync: {fpath}")
        for old_name in LEGACY_FILES:
            old_path = out_dir / old_name
            if old_path.exists():
                drift.append(f"legacy chart still present: {old_path}")
        if drift:
            for d in drift:
                print(f"CHART CHECK FAIL: {d}", file=sys.stderr)
            return 1
        print(f"CHART CHECK PASS: {len(expected_files)} editorial SVGs in sync with benchmarks/results/*.json")
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    for old_name in LEGACY_FILES:
        old_path = out_dir / old_name
        if old_path.exists():
            old_path.unlink()
    for fname, content in expected_files.items():
        (out_dir / fname).write_text(content, encoding="utf-8")
    print(f"Generated {len(expected_files)} editorial SVG charts in {out_dir}")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="benchmarks/charts.py",
        description="Generate or verify pure-stdlib editorial SVG charts from benchmark JSON results.",
    )
    parser.add_argument("--check", action="store_true", help="Exit 1 if SVGs are missing or out of sync with JSON")
    args = parser.parse_args(argv)
    return generate_all(check_only=args.check)


if __name__ == "__main__":
    sys.exit(main())
