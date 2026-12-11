#!/usr/bin/env python3
"""Pure Python stdlib SVG chart generator with Okabe-Ito colorblind-safe palettes."""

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

FONT_STACK = "ui-sans-serif, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO_STACK = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

THEMES: Dict[str, Dict[str, str]] = {
    "light": {
        "bg": "#FFFFFF",
        "panel": "#F8FAFC",
        "border": "#CBD5E1",
        "grid": "#E2E8F0",
        "text": "#0F172A",
        "muted": "#475569",
        "blue": "#0072B2",
        "sky": "#56B4E9",
        "green": "#009E73",
        "amber": "#E69F00",
        "vermilion": "#D55E00",
        "purple": "#CC79A7",
        "bar_bg": "#E2E8F0",
    },
    "dark": {
        "bg": "#0D1117",
        "panel": "#161B22",
        "border": "#30363D",
        "grid": "#21262D",
        "text": "#F0F6FC",
        "muted": "#8B949E",
        "blue": "#56B4E9",
        "sky": "#7CC7F2",
        "green": "#1ABC9C",
        "amber": "#E69F00",
        "vermilion": "#E66C37",
        "purple": "#CC79A7",
        "bar_bg": "#21262D",
    },
}


def _esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def _svg_header(width: int, height: int, title: str, desc: str, theme: Dict[str, str]) -> List[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{_esc(title)}">',
        f"  <title>{_esc(title)}</title>",
        f"  <desc>{_esc(desc)}</desc>",
        f'  <rect x="0" y="0" width="{width}" height="{height}" rx="12" fill="{theme["bg"]}" stroke="{theme["border"]}" stroke-width="1"/>',
    ]


def _render_hero(
    theme_name: str,
    cal: Dict[str, Any],
    gate: Dict[str, Any],
    perf: Dict[str, Any],
    trig: Dict[str, Any],
) -> str:
    t = THEMES[theme_name]
    w, h = 880, 340
    lines = _svg_header(
        w,
        h,
        "unslop-write Offline Pipeline and Verified Metrics",
        "Three-stage offline prose auditing, mode-aware rewriting, and factual verification metrics.",
        t,
    )

    lines.append(
        f'  <text x="28" y="38" font-family="{FONT_STACK}" font-size="19" font-weight="700" fill="{t["text"]}">'
        f"unslop-write — Offline Audit, Register Rewrite &amp; Verification Gate</text>"
    )
    lines.append(
        f'  <text x="28" y="60" font-family="{FONT_STACK}" font-size="12.5" fill="{t["muted"]}">'
        f"100% Python 3.9+ stdlib | Zero network calls | Preserves citations, stats, LaTeX math, code &amp; dates</text>"
    )

    # 3 pipeline boxes across top
    stages = [
        ("1. audit.py", "4-layer ~55+ pattern score", "Slop Index, CV &amp; em-dash density", t["blue"]),
        ("2. Mode Rules", "research | technical | everyday | narrative", "Top-down edit, ESL-safe register", t["amber"]),
        ("3. verify_edit.py", "Anti-fabrication &amp; citation gate", "Exits 1 on dropped or invented facts", t["green"]),
    ]
    box_w, box_h = 256, 92
    for i, (st_title, st_sub, st_desc, accent) in enumerate(stages):
        bx = 28 + i * 284
        by = 80
        lines.append(
            f'  <rect x="{bx}" y="{by}" width="{box_w}" height="{box_h}" rx="8" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="1"/>'
        )
        lines.append(
            f'  <rect x="{bx}" y="{by}" width="6" height="{box_h}" rx="3" fill="{accent}"/>'
        )
        lines.append(
            f'  <text x="{bx + 18}" y="{by + 27}" font-family="{MONO_STACK}" font-size="14" font-weight="700" fill="{t["text"]}">{_esc(st_title)}</text>'
        )
        lines.append(
            f'  <text x="{bx + 18}" y="{by + 50}" font-family="{FONT_STACK}" font-size="12" font-weight="600" fill="{accent}">{st_sub}</text>'
        )
        lines.append(
            f'  <text x="{bx + 18}" y="{by + 72}" font-family="{FONT_STACK}" font-size="11.5" fill="{t["muted"]}">{st_desc}</text>'
        )
        if i < 2:
            ax1 = bx + box_w + 5
            ax2 = bx + box_w + 23
            ay = by + box_h // 2
            lines.append(
                f'  <line x1="{ax1}" y1="{ay}" x2="{ax2 - 4}" y2="{ay}" stroke="{t["muted"]}" stroke-width="2"/>'
            )
            lines.append(
                f'  <polygon points="{ax2 - 6},{ay - 4} {ax2},{ay} {ax2 - 6},{ay + 4}" fill="{t["muted"]}"/>'
            )

    # Bottom 4 KPI cards directly from JSON
    held = cal["held_out_clean_rates"]
    clean_rates = [held[m]["clean_rate"] for m in ("research", "technical", "everyday", "narrative")]
    min_clean = min(clean_rates) * 100.0
    max_clean = max(clean_rates) * 100.0
    sens = cal["sensitivity_2024_2025_vs_2012_2018"]
    overall_gate = gate["overall"]

    md_2k = next((c for c in perf["cells"] if c["format"] == ".md" and c["target_words"] == 2000), perf["cells"][0])

    kpis = [
        (
            "Pre-LLM Clean Rate",
            f"{min_clean:.0f}%–{max_clean:.0f}%",
            f"4 held-out modes | AUROC {sens['auroc']:.4f}",
            t["blue"],
        ),
        (
            "Verify Gate (n=140)",
            f"R={overall_gate['recall']*100:.1f}% / P={overall_gate['precision']*100:.1f}%",
            f"F1={overall_gate['f1']:.4f} | FAR={overall_gate['far']*100:.1f}%",
            t["green"],
        ),
        (
            "Trigger Routing",
            f"{trig['passed']}/{trig['total']} ({trig['accuracy']*100:.0f}%)",
            f"20 positive + 20 near-miss negatives",
            t["amber"],
        ),
        (
            "Offline Throughput",
            f"{md_2k['median_ms']:.1f} ms / 2k w",
            f"{md_2k['words_per_sec']:.0f} words/sec (.md stdlib)",
            t["purple"],
        ),
    ]

    card_w, card_h = 194, 118
    for i, (label, big_val, sub, accent) in enumerate(kpis):
        cx = 28 + i * 210
        cy = 196
        lines.append(
            f'  <rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" rx="8" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="1"/>'
        )
        lines.append(
            f'  <text x="{cx + 14}" y="{cy + 26}" font-family="{FONT_STACK}" font-size="12" font-weight="600" fill="{t["muted"]}">{_esc(label)}</text>'
        )
        lines.append(
            f'  <text x="{cx + 14}" y="{cy + 62}" font-family="{FONT_STACK}" font-size="18.5" font-weight="700" fill="{accent}">{_esc(big_val)}</text>'
        )
        lines.append(
            f'  <text x="{cx + 14}" y="{cy + 94}" font-family="{FONT_STACK}" font-size="11" fill="{t["muted"]}">{_esc(sub)}</text>'
        )

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def _render_calibration(theme_name: str, cal: Dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 880, 410
    lines = _svg_header(
        w,
        h,
        "Tier 1 Pre-LLM Corpus Calibration and ESL Parity",
        "Clean pass rates (< 5.0 slop index) across held-out research, technical, everyday, narrative, and ESL splits.",
        t,
    )

    lines.append(
        f'  <text x="28" y="36" font-family="{FONT_STACK}" font-size="18" font-weight="700" fill="{t["text"]}">'
        f"Tier 1 Calibration: Pre-LLM Held-Out Clean Rates (&lt; 5.0 Slop Index)</text>"
    )
    lines.append(
        f'  <text x="28" y="56" font-family="{FONT_STACK}" font-size="12" fill="{t["muted"]}">'
        f"Percentage of human pre-LLM texts passing under --max 5 with Wilson 95% CIs (dashed line = 85% target)</text>"
    )

    held = cal["held_out_clean_rates"]
    esl = cal["esl_parity"]
    rows: List[Tuple[str, Dict[str, Any], str]] = [
        (f"Research (n={held['research']['n']})", held["research"], t["blue"]),
        (f"Technical (n={held['technical']['n']})", held["technical"], t["sky"]),
        (f"Everyday (n={held['everyday']['n']})", held["everyday"], t["green"]),
        (f"Narrative (n={held['narrative']['n']})", held["narrative"], t["amber"]),
        (f"ESL Anglo Proxy (n={esl['anglophone']['n']})", esl["anglophone"], t["purple"]),
        (f"ESL Non-Anglo Proxy (n={esl['non_anglophone']['n']})", esl["non_anglophone"], t["purple"]),
    ]

    chart_x = 225
    chart_w = 430
    chart_y = 84
    row_h = 44

    # Grid lines 0..100%
    for pct in (0, 25, 50, 75, 85, 100):
        gx = chart_x + (pct / 100.0) * chart_w
        is_target = pct == 85
        stroke = t["vermilion"] if is_target else t["grid"]
        dash = ' stroke-dasharray="5,4"' if is_target else ""
        lines.append(
            f'  <line x1="{gx:.1f}" y1="{chart_y - 6}" x2="{gx:.1f}" y2="{chart_y + len(rows) * row_h}" stroke="{stroke}" stroke-width="1.2"{dash}/>'
        )
        lbl_fill = t["vermilion"] if is_target else t["muted"]
        lines.append(
            f'  <text x="{gx:.1f}" y="{chart_y + len(rows) * row_h + 18}" text-anchor="middle" font-family="{FONT_STACK}" font-size="11" fill="{lbl_fill}">{pct}%</text>'
        )

    for idx, (label, st, color) in enumerate(rows):
        ry = chart_y + idx * row_h
        rate = float(st["clean_rate"])
        ci_lo, ci_hi = st["clean_rate_ci_95"]
        bar_w = rate * chart_w
        lines.append(
            f'  <text x="{chart_x - 12}" y="{ry + 21}" text-anchor="end" font-family="{FONT_STACK}" font-size="12.5" font-weight="600" fill="{t["text"]}">{_esc(label)}</text>'
        )
        lines.append(
            f'  <rect x="{chart_x}" y="{ry + 6}" width="{chart_w}" height="22" rx="4" fill="{t["bar_bg"]}"/>'
        )
        lines.append(
            f'  <rect x="{chart_x}" y="{ry + 6}" width="{bar_w:.1f}" height="22" rx="4" fill="{color}"/>'
        )
        # Wilson CI whisker
        x_lo = chart_x + ci_lo * chart_w
        x_hi = chart_x + ci_hi * chart_w
        ym = ry + 17
        lines.append(
            f'  <line x1="{x_lo:.1f}" y1="{ym}" x2="{x_hi:.1f}" y2="{ym}" stroke="{t["text"]}" stroke-width="1.8"/>'
        )
        lines.append(
            f'  <line x1="{x_lo:.1f}" y1="{ym - 4}" x2="{x_lo:.1f}" y2="{ym + 4}" stroke="{t["text"]}" stroke-width="1.8"/>'
        )
        lines.append(
            f'  <line x1="{x_hi:.1f}" y1="{ym - 4}" x2="{x_hi:.1f}" y2="{ym + 4}" stroke="{t["text"]}" stroke-width="1.8"/>'
        )
        lines.append(
            f'  <text x="{chart_x + chart_w + 10}" y="{ry + 21}" font-family="{MONO_STACK}" font-size="11.5" font-weight="600" fill="{t["text"]}">'
            f"{rate*100:.1f}% ({st['clean_count']}/{st['n']})</text>"
        )

    # Bottom summary strip
    dm = cal["detect_mode_research"]
    sens = cal["sensitivity_2024_2025_vs_2012_2018"]
    summary_y = 382
    lines.append(
        f'  <text x="28" y="{summary_y}" font-family="{FONT_STACK}" font-size="12" fill="{t["muted"]}">'
        f"ESL parity gap: {esl['clean_rate_gap_pp']:.2f} pp (&lt;= 5 pp target)  |  "
        f"detect_mode(research): {dm['accuracy']*100:.1f}% ({dm['correct']}/{dm['total']})  |  "
        f"2024-25 Excess vs 2012-18 Controls: Sens {sens['sensitivity']*100:.1f}%, Spec {sens['specificity']*100:.1f}%, AUROC {sens['auroc']:.4f}</text>"
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def _render_verify_gate(theme_name: str, gate: Dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 880, 520
    lines = _svg_header(
        w,
        h,
        "Tier 2 Verify Gate Catch Rates Across 150 Labeled Pairs",
        "Per-class catch rate across 14 adversarial mutation classes, 4 clean rewrite modes, and 10 out-of-scope semantic probes.",
        t,
    )

    overall = gate["overall"]
    cm = gate["confusion_matrix"]
    oos = gate["out_of_scope_probe"]

    lines.append(
        f'  <text x="28" y="34" font-family="{FONT_STACK}" font-size="18" font-weight="700" fill="{t["text"]}">'
        f"Tier 2 Verification Gate: 14 Adversarial Classes, Clean Rewrites &amp; Boundary Probes</text>"
    )
    lines.append(
        f'  <text x="28" y="54" font-family="{FONT_STACK}" font-size="12" fill="{t["muted"]}">'
        f"In-scope n={gate['in_scope_pairs']} (TP={cm['tp']}, FP={cm['fp']}, TN={cm['tn']}, FN={cm['fn']}) | "
        f"Recall={overall['recall']*100:.1f}%, Precision={overall['precision']*100:.1f}%, F1={overall['f1']:.4f}, FAR={overall['far']*100:.1f}%</text>"
    )

    per_class = gate["per_class"]
    adv_keys = [
        "bibtex_cite",
        "biblatex_natbib",
        "numeric_range",
        "author_year",
        "footnote_bracket",
        "latex_percent",
        "stat_pvalue_ci",
        "signed_sci_unit",
        "duplicate_drop",
        "protected_span_drop",
        "temporal_fabrication",
        "entity_acronym_fabrication",
        "emotion_fabrication",
        "placeholder_or_ratio",
    ]
    clean_keys = ["clean_research", "clean_technical", "clean_everyday", "clean_narrative"]

    chart_x = 225
    chart_w = 460
    chart_y = 76
    row_h = 21

    for pct in (0, 25, 50, 75, 100):
        gx = chart_x + (pct / 100.0) * chart_w
        lines.append(
            f'  <line x1="{gx:.1f}" y1="{chart_y - 4}" x2="{gx:.1f}" y2="{chart_y + 19 * row_h}" stroke="{t["grid"]}" stroke-width="1"/>'
        )
        lines.append(
            f'  <text x="{gx:.1f}" y="{chart_y + 19 * row_h + 16}" text-anchor="middle" font-family="{FONT_STACK}" font-size="10.5" fill="{t["muted"]}">{pct}%</text>'
        )

    display_rows: List[Tuple[str, float, str, str]] = []
    for k in adv_keys:
        st = per_class[k]
        display_rows.append((k, float(st["rate"]), f"{st['rate']*100:.0f}% catch ({st['matched_expected']}/{st['total']})", t["green"]))
    for k in clean_keys:
        st = per_class[k]
        display_rows.append((k, float(st["rate"]), f"{st['rate']*100:.0f}% pass ({st['matched_expected']}/{st['total']})", t["blue"]))
    oos_rate = oos["caught_by_lexical_gate"] / oos["total"] if oos["total"] else 0.0
    display_rows.append(
        ("out_of_scope_semantic", oos_rate, f"{oos_rate*100:.0f}% ({oos['caught_by_lexical_gate']}/{oos['total']} boundary)", t["vermilion"])
    )

    for idx, (label, rate, right_lbl, color) in enumerate(display_rows):
        ry = chart_y + idx * row_h
        lines.append(
            f'  <text x="{chart_x - 10}" y="{ry + 14}" text-anchor="end" font-family="{MONO_STACK}" font-size="11" fill="{t["text"]}">{_esc(label)}</text>'
        )
        lines.append(
            f'  <rect x="{chart_x}" y="{ry + 4}" width="{chart_w}" height="12" rx="3" fill="{t["bar_bg"]}"/>'
        )
        bw = max(2.0 if rate > 0 else 0.0, rate * chart_w)
        lines.append(
            f'  <rect x="{chart_x}" y="{ry + 4}" width="{bw:.1f}" height="12" rx="3" fill="{color}"/>'
        )
        lines.append(
            f'  <text x="{chart_x + chart_w + 10}" y="{ry + 14}" font-family="{MONO_STACK}" font-size="10.5" fill="{t["text"]}">{_esc(right_lbl)}</text>'
        )

    lines.append(
        f'  <text x="28" y="502" font-family="{FONT_STACK}" font-size="11.5" fill="{t["muted"]}">'
        f"Green = adversarial catch rate (n=100) | Blue = clean rewrite pass rate (n=40) | Orange = out-of-scope pure semantic inversion probes (n=10)</text>"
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
        expected_files[f"hero-{theme_name}.svg"] = _render_hero(theme_name, cal, gate, perf, trig)
        expected_files[f"calibration-{theme_name}.svg"] = _render_calibration(theme_name, cal)
        expected_files[f"verify-gate-{theme_name}.svg"] = _render_verify_gate(theme_name, gate)

    if check_only:
        drift: List[str] = []
        for fname, content in expected_files.items():
            fpath = out_dir / fname
            if not fpath.is_file():
                drift.append(f"missing: {fpath}")
            elif fpath.read_text(encoding="utf-8") != content:
                drift.append(f"out of sync: {fpath}")
        if drift:
            for d in drift:
                print(f"CHART CHECK FAIL: {d}", file=sys.stderr)
            return 1
        print(f"CHART CHECK PASS: {len(expected_files)} SVGs in sync with benchmarks/results/*.json")
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    for fname, content in expected_files.items():
        (out_dir / fname).write_text(content, encoding="utf-8")
    print(f"Generated {len(expected_files)} SVG charts in {out_dir}")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="benchmarks/charts.py",
        description="Generate or verify pure-stdlib SVG charts from benchmark JSON results.",
    )
    parser.add_argument("--check", action="store_true", help="Exit 1 if SVGs are missing or out of sync with JSON")
    args = parser.parse_args(argv)
    return generate_all(check_only=args.check)


if __name__ == "__main__":
    sys.exit(main())
