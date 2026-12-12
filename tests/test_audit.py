from __future__ import annotations

import json
import subprocess
import sys
import zipfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "skills" / "unslop-write" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit  # noqa: E402


def _create_docx(path: Path, paragraphs: list[str]) -> None:
    p_xml = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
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
    clean = (
        "Run `--max 5` and `--mode research` across 7.1--11.7 intervals for 50 samples. "
        "All measurements stayed within expected bounds across every cohort and test run. "
        "No regressions occurred during the three validation rounds on the cluster."
    )
    res_clean = audit.audit_text(clean, mode="technical", source="tech.md")
    assert res_clean["em_dash_count"] == 0
    assert res_clean["em_dash_per_1k"] == 0.0

    sloppy = (
        "The system\u2014built in two days\u2014runs fast. "
        "Another clause\u2014with extra punctuation\u2014adds clutter across forty words total here today now."
    )
    res_sloppy = audit.audit_text(sloppy, mode="technical", source="tech.md")
    rule_ids = {f["rule_id"] for f in res_sloppy["findings"]}
    assert "em-dash-pileup" in rule_ids
    assert "em-dash-spike" in rule_ids


def test_latex_textemdash_and_prose_triple_hyphen() -> None:
    tex = (
        "First clause\\textemdash{}second clause\\textemdash third\\textemdash fourth in a single sentence. "
        "Another clause---with triple hyphen---adds em-dashes across a short sample paragraph."
    )
    res_tex = audit.audit_text(tex, mode="research", source="p.tex")
    assert res_tex["em_dash_count"] == 5
    rids = {f["rule_id"] for f in res_tex["findings"]}
    assert "em-dash-pileup" in rids
    assert "em-dash-spike" in rids


def test_markdown_pipe_table_skipped_and_list_items_excluded_from_uniform_paragraphs() -> None:
    md = (
        "| Metric | Value |\n"
        "| --- | --- |\n"
        "| delve | pivotal |\n\n"
        "- " + " ".join(["item"] * 22) + ".\n"
        "- " + " ".join(["item"] * 22) + ".\n"
        "- " + " ".join(["item"] * 22) + ".\n"
        "- " + " ".join(["item"] * 22) + ".\n"
        "- " + " ".join(["item"] * 22) + ".\n"
    )
    res = audit.audit_text(md, mode="technical", source="t.md")
    rids = {f["rule_id"] for f in res["findings"]}
    assert "delve" not in rids
    assert "pivotal" not in rids
    assert "uniform-paragraphs" not in rids


def test_em_dash_pileup_mode_thresholds() -> None:
    paired_sentence = (
        "The watchmaker\u2014who worked alone in winter\u2014checked every gear twice before closing. "
        "He walked home through quiet streets as snow settled along the cobblestones and fences. "
        "By midnight the lantern in the workshop window went dark."
    )
    res_narr = audit.audit_text(paired_sentence, mode="narrative", source="story.md")
    assert not any(f["rule_id"] == "em-dash-pileup" for f in res_narr["findings"])

    res_tech = audit.audit_text(paired_sentence, mode="technical", source="tech.md")
    assert any(f["rule_id"] == "em-dash-pileup" for f in res_tech["findings"])

    triple_sentence = (
        "She paused\u2014listening\u2014waiting\u2014before opening the gate."
    )
    res_narr_3 = audit.audit_text(triple_sentence, mode="narrative", source="story.md")
    assert any(f["rule_id"] == "em-dash-pileup" for f in res_narr_3["findings"])


def test_context_aware_unsupported_significance() -> None:
    unsupported = "The intervention produced a significant improvement in recall across trials or tests."
    res_unsup = audit.audit_text(unsupported, mode="research", source="paper.tex")
    # Lowercase "or" must NOT suppress unsupported-significance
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

    for ctx in (
        "adjusted odds ratio 1.82 (aOR = 1.82).",
        "hazard ratio (HR = 0.74, confidence interval 0.61--0.90).",
        "relative risk (RR = 1.35) from logistic regression.",
        "statistical effect size with z = 2.41 and alpha < 0.05.",
        "p-value = 0.003 with F = 9.12 and t = 3.04 (12\\% change).",
    ):
        txt = f"The difference was significant. Results showed {ctx}"
        res = audit.audit_text(txt, mode="research", source="paper.tex")
        assert not any(f["rule_id"] == "unsupported-significance" for f in res["findings"]), ctx


def test_domain_exclusions_elevated_harness_synergy_unprecedented_and_the_of() -> None:
    clean_research = (
        "Patients showed elevated cortisol levels and elevated blood pressure at baseline. "
        "Our evaluation harness measured safety harness compliance and agent harness throughput. "
        "Drug synergy improved survival in the field of view of the detector and state of the art benchmarks."
    )
    res = audit.audit_text(clean_research, mode="research", source="paper.txt")
    assert res["findings"] == []

    # Unprecedented in research is down-weighted to 0.6
    res_unp = audit.audit_text(
        "The telescope achieved unprecedented angular resolution across forty calibration frames in orbit.",
        mode="research",
        source="astro.txt",
    )
    unp = [f for f in res_unp["findings"] if f["rule_id"] == "unprecedented"]
    assert len(unp) == 1
    assert unp[0]["weight"] == 0.6


def test_rule_of_three_gated_by_count_and_rate() -> None:
    # 3 triples -> not flagged (requires >=4 AND >8.0/1k)
    three_triples = (
        "We tested speed, accuracy, and latency. "
        "Teams checked logs, alerts, and traces. "
        "Users read docs, notes, and guides."
    )
    res_3 = audit.audit_text(three_triples, mode="technical", source="a.md")
    assert not any(f["rule_id"] == "rule-of-three-spam" for f in res_3["findings"])

    # 4 triples in short text -> >8.0/1k -> flagged
    four_triples = three_triples + " Tools track reads, writes, and locks."
    res_4 = audit.audit_text(four_triples, mode="technical", source="a.md")
    assert any(f["rule_id"] == "rule-of-three-spam" for f in res_4["findings"])


def test_overlap_dedupe_keeps_higher_weight_across_layers() -> None:
    text = "The scheduler plays a pivotal role in balancing queue latency."
    res = audit.audit_text(text, mode="technical", source="q.md")
    rids = [f["rule_id"] for f in res["findings"]]
    assert "nominalization-role" in rids
    assert "pivotal" not in rids


def test_mode_scoping_llm_residue_and_polite_closings() -> None:
    email = "Hi team, I fixed the invoice parser today. Let me know if you need the updated CSV. I hope this helps."
    res_everyday = audit.audit_text(email, mode="everyday", source="email.txt")
    assert res_everyday["slop_index"] == 0.0

    res_tech = audit.audit_text(email, mode="technical", source="doc.md")
    assert any(f["rule_id"] == "polite-closing" for f in res_tech["findings"])

    residue = "Certainly! Here is a revised version. As an AI language model, I updated your draft."
    res_res = audit.audit_text(residue, mode="everyday", source="out.txt")
    assert sum(1 for f in res_res["findings"] if f["rule_id"] == "llm-chat-residue") >= 2


def test_repeated_openers_2word_bigrams_ignore_articles_and_short_docs() -> None:
    # PEP/RFC-style "The client ..." / "The server ..." or fiction "He ..." must NOT fire
    pep_lines = [
        f"The client sends packet {i} with a twenty-byte header and waits for confirmation from the relay node today."
        for i in range(12)
    ]
    res_pep = audit.audit_text(" ".join(pep_lines), mode="technical", source="pep.txt")
    assert not any(f["rule_id"] == "repeated-openers" for f in res_pep["findings"])

    # Non-article 2-word bigram repeating >=3 consecutive in >=10 sentences and >=250 words DOES fire
    filler = " ".join(["detail"] * 22)
    slop_sents = [f"In addition, {filler} {i}." for i in range(4)] + [
        f"Benchmarks confirm {filler} {i}." for i in range(7)
    ]
    res_slop = audit.audit_text(" ".join(slop_sents), mode="research", source="p.txt")
    opener_hits = [f for f in res_slop["findings"] if f["rule_id"] == "repeated-openers"]
    assert len(opener_hits) == 1
    assert opener_hits[0]["match"] == "in addition"


def test_monotone_sentences_and_uniform_paragraphs_thresholds() -> None:
    para = " ".join(["sample"] * 25) + "."
    uniform_doc = "\n\n".join([para] * 5)
    res_uni = audit.audit_text(uniform_doc, mode="everyday", source="u.md")
    assert any(f["rule_id"] == "uniform-paragraphs" for f in res_uni["findings"])
    assert res_uni["paragraph_length_cv"] < 0.18

    # 10 sentences >= 250 words with uniform length (26 words each) -> monotone-sentences
    sent = " ".join(["token"] * 26) + "."
    mono_doc = " ".join([sent] * 10)
    res_mono = audit.audit_text(mono_doc, mode="technical", source="m.md")
    assert any(f["rule_id"] == "monotone-sentences" for f in res_mono["findings"])


def test_detect_mode_plain_text_scientific_abstracts() -> None:
    abstract = (
        "Background: Randomized clinical trials evaluate biomarker stability in elderly cohorts. "
        "Methods: We enrolled 140 patients and used logistic regression against placebo baseline. "
        "Results: Mean response improved without adverse effects across all participants. "
        "Conclusions: Spectroscopy confirms consistent signal recovery."
    )
    assert audit.detect_mode(abstract, ".txt") == "research"

    ml_abstract = (
        "We propose a sparse attention algorithm that outperforms baseline transformers on the standard dataset. "
        "Ablation experiments confirm lower perplexity across three benchmarks."
    )
    assert audit.detect_mode(ml_abstract, ".txt") == "research"

    sem_genomics = (
        "This study analyzes variance across phylogenetic parameters using Monte Carlo simulation and "
        "empirical validation of genomic observations and molecular measurements."
    )
    assert audit.detect_mode(sem_genomics, ".txt") == "research"

    paired_research = (
        "Individual differences\u2014namely, age, gender, and experience\u2014explain part of the variance "
        "observed across empirical measurements in this longitudinal study of classroom practices and "
        "teacher feedback loops over three academic terms with independent raters and pre-registered protocols."
    )
    res_paired = audit.audit_text(paired_research, mode="research", source="oa.txt")
    assert res_paired["slop_index"] < 5.0

    literary_excerpt = (
        "The horse in harness pulled steadily\u2014up the muddy lane\u2014while the driver watched the ridge. "
        "By dusk the wind shifted\u2014cold and sharp\u2014across the valley floor. "
        + " ".join(["walking"] * 180)
        + "."
    )
    res_lit = audit.audit_text(literary_excerpt, mode="narrative", source="novel.txt")
    assert res_lit["slop_index"] < 5.0


def test_detect_mode_technical_everyday_narrative() -> None:
    tech = "Install the CLI via `pip` and pass `--max 5` or `--json` to inspect API endpoint latency on stdout."
    assert audit.detect_mode(tech, ".md") == "technical"

    narrative = (
        "“Wait by the door,” she said softly. He walked down the quiet hallway and stared into the dark kitchen."
    )
    assert audit.detect_mode(narrative, ".txt") == "narrative"

    everyday = "Hi Sam, please send the invoice by noon tomorrow. Thanks for checking the schedule."
    assert audit.detect_mode(everyday, ".txt") == "everyday"


def test_formatting_bullet_wall_and_emoji_lists() -> None:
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

    numbered_steps = (
        "1. **Content**: Remove throat-clearing openers.\n"
        "2. **Evidence**: Keep exact measurements.\n"
        "3. **Structure**: Link ideas cleanly.\n"
    )
    res_num = audit.audit_text(numbered_steps, mode="technical", source="steps.md")
    assert not any(f["rule_id"] == "bold-lead-bullet-wall" for f in res_num["findings"])


def test_docx_reading_and_entities(tmp_path: Path) -> None:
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


def test_cli_stdin_json_max_quiet_and_exit_codes() -> None:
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


def test_cli_missing_file_returns_exit_2() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "audit.py"), "does_not_exist_12345.md"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 2


def test_zero_tolerance_llm_chat_residue_in_long_manuscript() -> None:
    sent_variants = [
        "Local parsers read input files.",
        "Telemetry pipelines record queue depth, disk throughput, and socket latency across four worker threads.",
        "Every benchmark measures cold startup separately from steady execution over ten iterations.",
        "Disk buffers flush every second.",
        "Short logs simplify failure triage when worker nodes restart under heavy batch traffic.",
        "Memory stays flat across long runs.",
        "Engineers inspect trace histograms before changing buffer sizes or thread pool limits.",
    ]
    para_blocks = [
        " ".join(sent_variants[: 3 + (i % 4)] * (2 + (i % 3)))
        for i in range(18)
    ]
    clean_body = "\n\n".join(para_blocks)
    base_res = audit.audit_text(clean_body, mode="research", source="long.md")
    assert base_res["words"] >= 1500
    assert base_res["slop_index"] == 0.0

    phrases = [
        "As an AI, I cannot verify that number.",
        "Here's an improved draft of your section.",
        "Certainly! Below is the cleaned version.",
        "Great question, let me explain.",
        "I apologise for the earlier mismatch.",
        "As of my last knowledge cutoff, those packages changed.",
    ]
    for phrase in phrases:
        doc = f"{phrase}\n\n{clean_body}"
        res = audit.audit_text(doc, mode="research", source="long.md")
        assert res["words"] >= 1500
        assert any(f["rule_id"] == "llm-chat-residue" for f in res["findings"]), phrase
        assert res["slop_index"] >= 10.0, phrase


def test_v120_academic_filler_promotional_and_intensifier_rules() -> None:
    text = (
        "In order to test throughput, due to the fact that queues stalled, "
        "this trace sheds new light on latency and paves the way for scaling. "
        "The release showcases a wide range of codecs, boasts low jitter, and garnered praise. "
        "It achieved truly remarkable and undeniably incredible results."
    )
    res_res = audit.audit_text(text, mode="research", source="p.md")
    rids = {f["rule_id"] for f in res_res["findings"]}
    assert "wordy-in-order-to" in rids
    assert "wordy-due-to-fact" in rids
    assert "sheds-light-on" in rids
    assert "paves-the-way" in rids
    assert "promotional-verbs" in rids
    assert "wide-range-of" in rids
    assert "empty-intensifiers" in rids

    # empty-intensifiers excluded in narrative mode
    narr = "She gave a truly remarkable, undeniably incredible performance."
    res_narr = audit.audit_text(narr, mode="narrative", source="s.md")
    assert not any(f["rule_id"] == "empty-intensifiers" for f in res_narr["findings"])


def test_v120_novel_overuse_research_vs_narrative_and_cap() -> None:
    one_novel = "We introduce a novel solver for sparse matrices."
    assert not any(
        f["rule_id"] == "novel-overuse"
        for f in audit.audit_text(one_novel, mode="research", source="p.tex")["findings"]
    )

    five_novel = (
        "This novel solver uses a novel kernel, a novel schedule, "
        "a novel buffer, and a novel index."
    )
    res_5 = audit.audit_text(five_novel, mode="research", source="p.tex")
    hit = next(f for f in res_5["findings"] if f["rule_id"] == "novel-overuse")
    assert hit["weight"] == 6.0
    assert res_5["slop_index"] >= 6.0

    # Excluded in narrative mode (e.g. talking about reading a novel)
    narr_novel = "She finished one novel on Monday and started another novel on Friday."
    res_n = audit.audit_text(narr_novel, mode="narrative", source="story.md")
    assert not any(f["rule_id"] == "novel-overuse" for f in res_n["findings"])


def test_v120_colon_teaser_overuse() -> None:
    one_teaser = "The result: latency stayed below 12 ms. All other paths stayed unchanged."
    res_1 = audit.audit_text(one_teaser, mode="technical", source="t.md")
    assert not any(f["rule_id"] == "colon-teaser-overuse" for f in res_1["findings"])

    two_teasers = (
        "The takeaway: queues drained faster. "
        "The bottom line: memory dropped by 18 MB."
    )
    res_2 = audit.audit_text(two_teasers, mode="technical", source="t.md")
    hit = next(f for f in res_2["findings"] if f["rule_id"] == "colon-teaser-overuse")
    assert hit["weight"] == 3.0
    assert res_2["slop_index"] >= 3.0


def test_v120_transition_overuse_threshold() -> None:
    filler = " ".join(["packet"] * 24)
    # 3/10 = 30% (>20%) -> triggers transition-overuse (+4.0 flat)
    high_sents = (
        [f"Moreover, {filler} {i}." for i in range(1)]
        + [f"Therefore, {filler} {i}." for i in range(1)]
        + [f"Additionally, {filler} {i}." for i in range(1)]
        + [f"Benchmarks measure {filler} {i}." for i in range(7)]
    )
    res_high = audit.audit_text(" ".join(high_sents), mode="research", source="r.md")
    hit = next(f for f in res_high["findings"] if f["rule_id"] == "transition-overuse")
    assert hit["weight"] == 4.0

    # 2/10 = 20% (not >20%) -> must not trigger
    ok_sents = (
        [f"Moreover, {filler} {i}." for i in range(1)]
        + [f"Therefore, {filler} {i}." for i in range(1)]
        + [f"Benchmarks measure {filler} {i}." for i in range(8)]
    )
    res_ok = audit.audit_text(" ".join(ok_sents), mode="research", source="r.md")
    assert not any(f["rule_id"] == "transition-overuse" for f in res_ok["findings"])


def test_v210_skips_tex_bib_algorithm_and_masks_cites_and_provenance() -> None:
    tex = (
        "\\section{Methods}\n"
        "We measured throughput across 12 nodes \\cite{smith-pivotal-2024, jones-seamless-2025}.\n"
        "\\begin{algorithm}\n"
        "Delve into pivotal tapestry seamlessly inside pseudocode comments.\n"
        "\\end{algorithm}\n"
        "\\begin{tabularx}{\\linewidth}{ll}\n"
        "Groundbreaking & Showcase \\\\\n"
        "\\end{tabularx}\n"
        "\\begin{filecontents*}{refs.bib}\n"
        "@article{k1, title={Comprehensive Tapestry of Pivotal Models}}\n"
        "\\end{filecontents*}\n"
        "\\begin{thebibliography}{9}\n"
        "\\bibitem{smith-pivotal-2024} Smith, A groundbreaking tapestry in 2024.\n"
        "\\end{thebibliography}\n"
    )
    res_tex = audit.audit_text(tex, mode="research", source="paper.tex", ext=".tex")
    assert res_tex["slop_index"] == 0.0
    assert res_tex["findings"] == []

    md_with_tags = (
        "Prior benchmarks [@smith-delve-2024; @lee-tapestry-2025] lowered tail latency by 18 ms "
        "[claim:C001] [evidence:E001,E002].\n"
    )
    res_md = audit.audit_text(md_with_tags, mode="research", source="draft.md", ext=".md")
    assert res_md["slop_index"] == 0.0
    assert res_md["findings"] == []
    # Provenance tags are excluded from prose word counting
    plain_md = "Prior benchmarks [@smith-delve-2024; @lee-tapestry-2025] lowered tail latency by 18 ms.\n"
    assert res_md["words"] == audit.audit_text(plain_md, mode="research", source="plain.md", ext=".md")["words"]

    # Bracketed emails must not be masked away as Pandoc citations
    email_slop = "Contact [user@example.com] to delve into pivotal synergy."
    res_email = audit.audit_text(email_slop, mode="everyday", source="mail.md", ext=".md")
    assert any(f["rule_id"] == "delve" for f in res_email["findings"])
