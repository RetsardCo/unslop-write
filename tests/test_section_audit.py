from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "skills" / "unslop-write" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import section_audit  # noqa: E402


def test_classify_section_all_10_roles_and_subskills() -> None:
    cases = [
        ("Abstract", "unslop-abstract-title", "abstract"),
        ("1. Introduction", "unslop-introduction", "introduction"),
        ("Background and Motivation", "unslop-introduction", "introduction"),
        ("2. Related Work", "unslop-literature-review", "literature_review"),
        ("Chapter 2: Literature Review", "unslop-literature-review", "literature_review"),
        ("3. Methodology and Experimental Setup", "unslop-methods-results", "methods"),
        ("4. Experimental Results and Benchmark", "unslop-methods-results", "results"),
        ("5. Discussion and Limitations", "unslop-discussion-limitations", "discussion"),
        ("Response to Reviewers", "unslop-peer-review-rebuttal", "rebuttal"),
        ("References", "unslop-citation-integrity", "references"),
        ("CLI Usage and API Configuration", "unslop-technical-docs", "technical_doc"),
        ("Appendix Notes", "unslop-write", "general"),
    ]
    for title, expected_skill, expected_role in cases:
        role, skill = section_audit.classify_section(title, "")
        assert role == expected_role, title
        assert skill == expected_skill, title


def test_parse_tex_and_md_sections_respects_fences_and_abstract() -> None:
    tex = (
        "\\documentclass{article}\n"
        "\\begin{document}\n"
        "\\begin{abstract}\n"
        "Short abstract with 12 ms latency.\n"
        "\\end{abstract}\n"
        "\\section{Introduction}\n"
        "We propose a faster parser. However, prior parsers stalled.\n"
        "\\subsection{Experimental Setup}\n"
        "We evaluated 20 files.\n"
        "\\end{document}\n"
    )
    tex_secs = section_audit.parse_sections(tex, ".tex")
    assert [s.role for s in tex_secs] == ["abstract", "introduction", "methods"]

    md = (
        "# Quickstart\n\n"
        "```bash\n"
        "# Not a heading\n"
        "python audit.py README.md\n"
        "```\n\n"
        "## Discussion\n\n"
        "Errors stayed below 1% across 40 runs.\n"
    )
    md_secs = section_audit.parse_sections(md, ".md")
    assert [s.role for s in md_secs] == ["technical_doc", "discussion"]


def test_section_checks_abstract_intro_lit_methods() -> None:
    long_abstract = "In recent years, models improved. " + " ".join(["token"] * 255) + "."
    md = (
        f"# Abstract\n\n{long_abstract}\n\n"
        "# Introduction\n\n"
        "Since the advent of digital sensing, networks scaled rapidly across cities and factories. "
        "Sensors collect continuous telemetry from turbines, valves, pipelines, relays, switches, "
        "breakers, meters, transformers, generators, substations, cooling towers, compressors, pumps, "
        "heaters, chillers, dampers, louvers, fans, ducts, and exhaust vents every morning without pause. "
        "Operators store those measurements in local archives across regional facilities throughout the entire calendar year for reporting.\n\n"
        "# Related Work\n\n"
        "Smith (2020) measured queue latency. "
        "Lee et al. (2021) tested batching. "
        "Patel [3] tuned buffers.\n\n"
        "# Methods\n\n"
        "Random Forest is a widely used algorithm for classification. We ran 5-fold CV.\n"
    )
    res = section_audit.audit_sections(md, source="paper.md", ext=".md", strict_sections=True)
    assert res["passed"] is False
    all_sec_rules = {f["rule_id"] for s in res["sections"] for f in s["section_findings"]}
    assert "abstract-word-budget" in all_sec_rules
    assert "abstract-framing-opener" in all_sec_rules
    assert "intro-historical-warmup" in all_sec_rules
    assert "intro-missing-gap" in all_sec_rules
    assert "lit-serial-recitation" in all_sec_rules
    assert "methods-textbook-padding" in all_sec_rules


def test_section_checks_discussion_rebuttal_and_terminology_drift() -> None:
    md = (
        "# Introduction\n\n"
        "However, previous studies tracked participants across three clinics.\n\n"
        "# Methods\n\n"
        "We enrolled 40 subjects from two hospitals.\n\n"
        "# Discussion\n\n"
        "In this observational cross-sectional cohort, sleep was associated with score. "
        "This proves that sleep causes higher recall. "
        "Future studies should explore larger datasets.\n\n"
        "# Response to Reviewers\n\n"
        "Thank you for this insightful comment. We added Table 2.\n\n"
        "Thank you for your thoughtful-provoking suggestion. Wait.\n\n"
        "Thank you for your excellent suggestion. We updated Figure 1.\n"
    )
    res = section_audit.audit_sections(md, source="paper.md", ext=".md", strict_sections=True, check_terminology=True)
    sec_rules = {f["rule_id"] for s in res["sections"] for f in s["section_findings"]}
    cross_rules = {f["rule_id"] for f in res["cross_section_findings"]}
    assert "discussion-causal-overclaim" in sec_rules
    assert "discussion-generic-future-work" in sec_rules
    assert "rebuttal-sycophancy" in sec_rules
    assert "terminology-drift" not in cross_rules  # only 2 terms (participants, subjects)

    # Now add a 3rd distinct construct label ('respondents') in Results
    md_drift = md + "\n# Results\n\nRespondents completed 95% of trials.\n"
    res_drift = section_audit.audit_sections(md_drift, source="paper.md", ext=".md", strict_sections=True)
    assert any(f["rule_id"] == "terminology-drift" for f in res_drift["cross_section_findings"])


def test_section_audit_clean_manuscript_and_cli_exit_codes(tmp_path: Path) -> None:
    clean_tex = tmp_path / "clean.tex"
    clean_tex.write_text(
        "\\begin{abstract}\n"
        "Our parser checks 120 log streams in 14 ms without network access.\n"
        "\\end{abstract}\n"
        "\\section{Introduction}\n"
        "Existing linters skip LaTeX blocks or break on wrapped lines. "
        "However, reliable manuscript checks require exact line mapping and zero false positives across sections. "
        "In this study, we propose a deterministic parser that preserves paragraph offsets and section roles.\n"
        "\\section{Methods}\n"
        "We evaluated 48 paired sections across four writing modes using Python 3.9 standard library modules.\n",
        encoding="utf-8",
    )

    proc_ok = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "section_audit.py"),
            str(clean_tex),
            "--max",
            "5",
            "--strict-sections",
            "--json",
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc_ok.returncode == 0
    data = json.loads(proc_ok.stdout)
    assert data["passed"] is True
    assert data["section_count"] == 3

    # Exceed abstract word budget via --abstract-max-words 5 + --strict-sections -> exit 1
    proc_fail = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "section_audit.py"),
            str(clean_tex),
            "--abstract-max-words",
            "5",
            "--strict-sections",
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc_fail.returncode == 1

    # Missing file -> exit 2
    proc_err = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "section_audit.py"), str(tmp_path / "missing.tex")],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc_err.returncode == 2


def test_v210_hierarchy_subsection_routing_and_h1_title_guard() -> None:
    tex = (
        "\\documentclass{article}\n"
        "\\begin{document}\n"
        "\\section{Introduction}\n"
        "We evaluate queue latency.\n"
        "\\subsection{Experimental Setup}\n"
        "Twenty trials ran cleanly.\n"
        "\\section{Methods}\n"
        "We instrumented four nodes.\n"
        "\\subsection{Data analysis}\n"
        "Welch tests compared groups.\n"
        "\\section{Results}\n"
        "Tail latency fell 18\\%.\n"
        "\\subsection{Ablation Study}\n"
        "Removing batching raised jitter.\n"
        "\\section{Discussion}\n"
        "Bounds hold on fixed clocks.\n"
        "\\subsection{Main findings and interpretation}\n"
        "Measurements agree across runs.\n"
        "\\section{Supplementary Materials}\n"
        "Extra logs sit in archive.\n"
        "\\end{document}\n"
    )
    tex_secs = section_audit.parse_sections(tex, ".tex")
    roles_by_title = {s.title: s.role for s in tex_secs}
    assert roles_by_title["Experimental Setup"] == "methods"  # strong override preserved
    assert roles_by_title["Data analysis"] == "methods"  # weak 'analysis' inherits 'methods'
    assert roles_by_title["Ablation Study"] == "results"  # unmatched subsection inherits 'results'
    assert roles_by_title["Main findings and interpretation"] == "discussion"  # weak 'findings' inherits 'discussion'
    assert roles_by_title["Supplementary Materials"] == "general"  # explicit back-matter guard

    # Single Markdown H1 document title must not poison Declarations/Appendices
    md = (
        "# [Literature Review Title]\n\n"
        "## 3. Results\n\n"
        "### 3.2 Bibliometric Overview\n\n"
        "Annual counts rose from 12 to 48.\n\n"
        "## 4. Discussion\n\n"
        "### 4.1 Main Findings\n\n"
        "Theme convergence was stable.\n\n"
        "#### 4.5 Future Research\n\n"
        "Replication across cohorts.\n\n"
        "## 6. Declarations\n\n"
        "No competing interests.\n\n"
        "## 9. Supplementary Materials\n\n"
        "Protocol checklist attached.\n"
    )
    md_secs = section_audit.parse_sections(md, ".md")
    md_roles = {s.title: s.role for s in md_secs}
    assert md_roles["3.2 Bibliometric Overview"] == "results"
    assert md_roles["4.1 Main Findings"] == "discussion"
    assert md_roles["4.5 Future Research"] == "discussion"
    assert md_roles["6. Declarations"] == "general"
    assert md_roles["9. Supplementary Materials"] == "general"

    # Single-chapter Markdown H1 should inherit into unmatched H2 subsections
    chapter_md = "# Chapter 3: Methodology\n\n## Sample Preparation\n\nCleaned 20 samples.\n"
    ch_secs = section_audit.parse_sections(chapter_md, ".md")
    assert [s.role for s in ch_secs] == ["methods", "methods"]
