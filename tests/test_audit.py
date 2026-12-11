from __future__ import annotations

import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "skills" / "unslop-write" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit  # noqa: E402


def _create_docx(path: Path, paragraphs: list[str]) -> None:
    p_xml = "".join(
        f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs
    )
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{p_xml}</w:body></w:document>"
    )
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("word/document.xml", doc_xml)


def test_lexical_and_syntactic_detection_and_line_mapping() -> None:
    text = (
        "Clean opening line.\n"
        "In today's fast-paced digital landscape, this\n"
        "comprehensive\n"
        "overview seeks to delve into a rapidly\n"
        "evolving landscape.\n"
        "It is crucial to note that it plays a pivotal role in\n"
        "the orchestration of the architecture of deployment.\n"
        "Let that sink in.\n"
    )
    res = audit.audit_text(text, mode="technical", source="sample.md")
    rule_ids = {f["rule_id"] for f in res["findings"]}
    assert "in-todays-opener" in rule_ids
    assert "comprehensive-overview" in rule_ids
    assert "delve" in rule_ids
    assert "rapidly-evolving-landscape" in rule_ids
    assert "throat-clearing-noting" in rule_ids
    assert "nominalization-role" in rule_ids
    assert "the-of-chain" in rule_ids
    assert "mic-drop-closers" in rule_ids
    assert res["slop_index"] >= 30.0
    assert res["band"] == "severe"

    # Exact 1-based line check for wrapped match starting on line 3 ("comprehensive overview")
    comp_finding = next(f for f in res["findings"] if f["rule_id"] == "comprehensive-overview")
    assert comp_finding["line"] == 3


def test_ignore_directives_and_code_math_skipping() -> None:
    md_text = (
        "# Heading -- with -- dashes\n\n"
        "<!-- unslop:ignore-start -->\n"
        "Let us delve into this groundbreaking tapestry. It is important to note that.\n"
        "<!-- unslop:ignore-end -->\n\n"
        "```python\n"
        "# delve tapestry pivotal paramount\n"
        "flag = '--max'\n"
        "```\n\n"
        "Run `delve --max 5` on https://example.com/delve to measure latency.\n"
    )
    res = audit.audit_text(md_text, mode="technical", source="doc.md")
    assert res["findings"] == []
    assert res["slop_index"] == 0.0
    assert res["em_dash_count"] == 0

    tex_text = (
        "% unslop:ignore-start\n"
        "We delve into the tapestry of pivotal metrics.\n"
        "% unslop:ignore-end\n"
        "\\begin{equation}\n"
        "x = y \\text{ delve}\n"
        "\\end{equation}\n"
        "\\begin{table}\n"
        "delve & pivotal \\\\\n"
        "\\end{table}\n"
        "\\begin{verbatim}\n"
        "delve --max 5\n"
        "\\end{verbatim}\n"
        "% delve tapestry comment\n"
        "Measured latency was 18 ms across five runs.\n"
    )
    res_tex = audit.audit_text(tex_text, mode="research", source="paper.tex")
    assert res_tex["findings"] == []
    assert res_tex["slop_index"] == 0.0


def test_academic_abbreviations_in_sentence_splitting() -> None:
    text = (
        "Sec. 2 and Fig. 1 (cf. Eq. 3, Eqs. 4--5, and Tab. 2) follow Smith et al. (2024), "
        "p. 12 and pp. 14--16, Ch. 3, No. 7, approx. 10 U.S. labs, e.g., Dr. Lee and Prof. Patel, "
        "i.e., Figs. 2--3 vs. ca. 50 resp. units. This is the second sentence."
    )
    sents = audit.split_sentences(text)
    assert len(sents) == 2


def test_em_dash_distinction_and_spikes() -> None:
    # ASCII -- in CLI flags and LaTeX ranges must not count as Unicode em-dashes
    clean = (
        "Run `--max 5` and `--mode research` across 7.1--11.7 intervals for 50 samples. "
        "All measurements stayed within expected bounds across every cohort and test run. "
        "No regressions occurred during the three validation rounds on the cluster."
    )
    res_clean = audit.audit_text(clean, mode="technical", source="tech.md")
    assert res_clean["em_dash_count"] == 0
    assert res_clean["em_dash_per_1k"] == 0.0

    # Unicode em-dash pileup + high rate
    sloppy = (
        "The system\u2014built in two days\u2014runs fast. "
        "Another clause\u2014with extra punctuation\u2014adds clutter across forty words total here today now."
    )
    res_sloppy = audit.audit_text(sloppy, mode="technical", source="tech.md")
    rule_ids = {f["rule_id"] for f in res_sloppy["findings"]}
    assert "em-dash-pileup" in rule_ids
    assert "em-dash-spike" in rule_ids


def test_context_aware_unsupported_significance() -> None:
    unsupported = "The intervention produced a significant improvement in recall across trials."
    res_unsup = audit.audit_text(unsupported, mode="research", source="paper.tex")
    assert any(f["rule_id"] == "unsupported-significance" for f in res_unsup["findings"])

    supported_same = "The intervention produced a significant improvement in recall (p < 0.01, ANOVA)."
    res_sup1 = audit.audit_text(supported_same, mode="research", source="paper.tex")
    assert not any(f["rule_id"] == "unsupported-significance" for f in res_sup1["findings"])

    supported_adj = (
        "The intervention produced a significant improvement in recall. "
        "See Table 2 for the 95% CI and \u03c72 = 8.4 (mean 4.2 \u00b1 0.5)."
    )
    res_sup2 = audit.audit_text(supported_adj, mode="research", source="paper.tex")
    assert not any(f["rule_id"] == "unsupported-significance" for f in res_sup2["findings"])


def test_formatting_and_discourse_layers_and_tiebreak() -> None:
    para = " ".join(["word"] * 25) + "."
    uniform_doc = "\n\n".join([para] * 5)
    res_uni = audit.audit_text(uniform_doc, mode="everyday", source="u.md")
    assert any(f["rule_id"] == "uniform-paragraphs" for f in res_uni["findings"])
    assert res_uni["paragraph_length_cv"] < 0.20

    # Repeated openers tie-break: "alpha" (2) vs "beta" (2) out of 4 -> sorted picks "alpha"
    tie_doc = "Alpha runs fast. Beta checks logs. Alpha scales well. Beta stays calm."
    res_tie = audit.audit_text(tie_doc, mode="technical", source="tie.md")
    opener_findings = [f for f in res_tie["findings"] if f["rule_id"] == "repeated-openers"]
    assert len(opener_findings) == 1
    assert opener_findings[0]["match"] == "alpha"

    # Bold-lead bullet wall + emoji bullets
    bullet_doc = (
        "- **Speed:** Fast execution.\n"
        "- **Scale:** Handles load.\n"
        "- **Safety:** Zero network.\n\n"
        "- \U0001f680 Launch fast\n"
        "- \u2705 Ship clean\n"
    )
    res_bul = audit.audit_text(bullet_doc, mode="technical", source="b.md")
    rids = {f["rule_id"] for f in res_bul["findings"]}
    assert "bold-lead-bullet-wall" in rids
    assert "emoji-bullet-list" in rids

    # Ordered numbered workflow steps must not false-flag bold-lead-bullet-wall
    numbered_steps = (
        "1. **Content**: Remove throat-clearing openers.\n"
        "2. **Evidence**: Keep exact measurements.\n"
        "3. **Structure**: Link ideas cleanly.\n"
    )
    res_num = audit.audit_text(numbered_steps, mode="technical", source="steps.md")
    assert not any(f["rule_id"] == "bold-lead-bullet-wall" for f in res_num["findings"])


def test_docx_and_cli_stdin_and_exit_codes(tmp_path: Path) -> None:
    docx_path = tmp_path / "sample.docx"
    _create_docx(
        docx_path,
        [
            "We delve into a pivotal &amp; seamless tapestry.",
            "Second clean paragraph with concrete data: 12 bugs fixed in 45 min.",
        ],
    )
    content, ext = audit.read_input_file(str(docx_path))
    assert ext == ".docx"
    assert "pivotal & seamless" in content

    res = audit.audit_text(content, mode="everyday", source=str(docx_path), ext=ext)
    assert res["paragraphs"] == 2
    assert any(f["rule_id"] == "delve" for f in res["findings"])

    # CLI --stdin --json --max
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "audit.py"), "--stdin", "--json", "--max", "5"],
        input="We delve into a groundbreaking tapestry of pivotal synergy.",
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 1
    data = json.loads(proc.stdout)
    assert data["slop_index"] > 5.0
    assert data["band"] in ("mild", "heavy", "severe")

    proc_clean = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "audit.py"), "--stdin", "--quiet", "--max", "5"],
        input="The parser reads 12 records in 4 ms without network calls.",
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc_clean.returncode == 0
    assert proc_clean.stdout == ""
