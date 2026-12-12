from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "skills" / "unslop-write" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import verify_edit  # noqa: E402


def test_verify_preserves_citations_stats_math_urls_acronyms() -> None:
    before = (
        "In today's rapidly evolving landscape, it is crucial to note that "
        "Total Productive Maintenance (TPM) plays a pivotal role in reducing downtime "
        "\\cite{smith2024, lee2025} and [1-3] (Creswell & Creswell, 2018). "
        "Entropy $H(X) = -\\sum p(x)\\log_2 p(x)$ fell by 9.4\\% (p < 0.01, 95\\% CI 7.1--11.7, n = 24) "
        "using `--max 5` on https://example.org/docs with twelve trials."
    )
    after = (
        "Total Productive Maintenance (TPM) reduced downtime across twelve trials "
        "\\cite{smith2024} \\citep{lee2025} [1, 2, 3] (Creswell & Creswell, 2018). "
        "Entropy $H(X) = -\\sum p(x)\\log_2 p(x)$ dropped 9.4\\% (p < 0.01, 95\\% CI 7.1--11.7, n = 24) "
        "with `--max 5` (see https://example.org/docs)."
    )
    res = verify_edit.verify_texts(before, after, mode="research", ext=".tex", max_after=5.0)
    assert res["status"] == "PASS"
    assert res["before_index"] > res["after_index"]
    assert res["after_index"] <= 5.0
    assert res["dropped_citations"] == []
    assert res["invented_citations"] == []
    assert res["dropped_numbers"] == []
    assert res["invented_numbers"] == []
    assert res["dropped_code_or_math"] == []
    assert res["dropped_urls"] == []
    assert res["dropped_acronyms"] == []


def test_verify_strips_tex_comments_frontmatter_and_ignore_blocks() -> None:
    before_md = (
        "---\ntitle: Sample\nversion: 99\n---\n"
        "<!-- unslop:ignore-start -->\nIgnored 777 \\cite{fake2020}\n<!-- unslop:ignore-end -->\n"
        "Measured 14 ms latency."
    )
    after_md = "Measured 14 ms latency."
    res_md = verify_edit.verify_texts(before_md, after_md, mode="technical", ext=".md")
    assert res_md["status"] == "PASS"

    before_tex = "% comment with 88% and \\cite{ignored2020}\nMeasured 12\\% gain \\% literal."
    after_tex = "Measured 12\\% gain."
    res_tex = verify_edit.verify_texts(before_tex, after_tex, mode="research", ext=".tex")
    assert res_tex["status"] == "PASS"


def test_verify_latex_escaped_percent_and_ci() -> None:
    before = "Recall rose 38\\% (95\\% CI 31.0--45.0)."
    after_ok = "Recall increased by 38\\% (95\\% CI 31.0--45.0)."
    assert verify_edit.verify_texts(before, after_ok, mode="research", ext=".tex")["status"] == "PASS"
    assert verify_edit.verify_texts(before, "Recall increased by 38% (95% CI 31.0--45.0).", mode="research", ext=".md")["status"] == "PASS"

    after_drop_pct = "Recall rose 38 (95\\% CI 31.0--45.0)."
    res_bad = verify_edit.verify_texts(before, after_drop_pct, mode="research", ext=".tex")
    assert res_bad["status"] == "FAIL"
    assert "38%" in res_bad["dropped_numbers"]
    assert "38" in res_bad["invented_numbers"]


def test_verify_signed_numbers_and_scientific_notation() -> None:
    before = "Bias was -3.4 and learning rate was 1.2e-4."
    after_sign_flip = "Bias was +3.4 and learning rate was 1.2e-4."
    res_flip = verify_edit.verify_texts(before, after_sign_flip, mode="research")
    assert res_flip["status"] == "FAIL"
    assert "-3.4" in res_flip["dropped_numbers"]

    after_sci_flip = "Bias was -3.4 and learning rate was 1.2e-5."
    res_sci = verify_edit.verify_texts(before, after_sci_flip, mode="research")
    assert res_sci["status"] == "FAIL"
    assert "1.2e-4" in res_sci["dropped_numbers"]
    assert "1.2e-5" in res_sci["invented_numbers"]


def test_verify_unit_pairs_and_aliases() -> None:
    before = "Median latency stayed at 10 ms."
    after_alias = "Median latency stayed at 10 milliseconds."
    assert verify_edit.verify_texts(before, after_alias, mode="technical")["status"] == "PASS"

    after_wrong_unit = "Median latency stayed at 10 s."
    res_bad = verify_edit.verify_texts(before, after_wrong_unit, mode="technical")
    assert res_bad["status"] == "FAIL"
    assert "10 ms" in res_bad["dropped_numbers"]
    assert "10 s" in res_bad["invented_numbers"]


def test_verify_multiset_counter_catches_duplicate_drop() -> None:
    before = "Group A gained 12% and Group B gained 12%."
    after = "Group A gained 12% and Group B improved."
    res = verify_edit.verify_texts(before, after, mode="research")
    assert res["status"] == "FAIL"
    assert res["dropped_numbers"] == ["12%"]


def test_verify_small_spelled_numbers_two_to_ten() -> None:
    before = "We tested 5 queues across 12 nodes."
    after = "We tested five queues across twelve nodes."
    res = verify_edit.verify_texts(before, after, mode="technical")
    assert res["status"] == "PASS"


def test_verify_mode_aware_trailing_zero_sigfigs() -> None:
    before = "Score reached 0.50 on held-out sets."
    after = "Score reached 0.5 on held-out sets."
    res_res = verify_edit.verify_texts(before, after, mode="research")
    assert res_res["status"] == "FAIL"
    assert "0.50" in res_res["dropped_numbers"]

    res_ev = verify_edit.verify_texts(before, after, mode="everyday")
    assert res_ev["status"] == "PASS"


def test_verify_allow_placeholders_default_forbids_and_flag_permits() -> None:
    before = "We fixed 12 bugs in 45 min."
    after = "We fixed twelve bugs in 45 min [VERIFY] [N = ?] [X%] [CITATION NEEDED]."
    res_strict = verify_edit.verify_texts(before, after, mode="everyday", allow_placeholders=False)
    assert res_strict["status"] == "FAIL"
    assert len(res_strict["disallowed_placeholders"]) == 4

    res_allowed = verify_edit.verify_texts(before, after, mode="everyday", allow_placeholders=True)
    assert res_allowed["status"] == "PASS"
    assert res_allowed["disallowed_placeholders"] == []

    # --allow-placeholders must NOT excuse dropped existing numbers
    after_dropped = "We fixed bugs in 45 min [N = ?]."
    res_still_fail = verify_edit.verify_texts(before, after_dropped, mode="everyday", allow_placeholders=True)
    assert res_still_fail["status"] == "FAIL"
    assert "12" in res_still_fail["dropped_numbers"]


def test_verify_word_ratio_violation_and_ignore_flag() -> None:
    before = " ".join(["word"] * 35) + " with 128 MB."
    after = "Runs with 128 MB."
    res_fail = verify_edit.verify_texts(before, after, mode="technical")
    assert res_fail["status"] == "FAIL"
    assert res_fail["word_ratio_violation"] is True

    res_ok = verify_edit.verify_texts(before, after, mode="technical", ignore_word_ratio=True)
    assert res_ok["status"] == "PASS"
    assert res_ok["word_ratio_violation"] is False


def test_verify_biblatex_natbib_and_multi_cites() -> None:
    before = "Prior work \\parencite{a2021} \\citealp{b2022} \\citealt{c2023} \\footcite{d2024} \\fullcite{e2025} \\cites{f2021}{g2022}."
    after = "Prior work \\cite{a2021, b2022, c2023, d2024, e2025, f2021, g2022}."
    assert verify_edit.verify_texts(before, after, mode="research", ext=".tex")["status"] == "PASS"

    after_drop = "Prior work \\cite{a2021, b2022}."
    res_fail = verify_edit.verify_texts(before, after_drop, mode="research", ext=".tex")
    assert res_fail["status"] == "FAIL"
    assert "\\cite{g2022}" in res_fail["dropped_citations"]


def test_verify_parenthetical_prefixes_3author_and_multiword_surnames() -> None:
    before = (
        "Evidence (see Smith et al., 2024; e.g., Lee, 2025) aligns with "
        "Smith, Jones, and Lee (2024) and van der Berg (2023)."
    )
    after = (
        "Evidence (Smith et al., 2024; Lee, 2025) aligns with "
        "Smith, Jones, and Lee (2024) and van der Berg (2023)."
    )
    assert verify_edit.verify_texts(before, after, mode="research")["status"] == "PASS"


def test_verify_markdown_footnotes_and_bracket_author_year() -> None:
    before = "Latency dropped[^1] as reported in [Smith, 2024]."
    after_ok = "Latency decreased[^1] per [Smith, 2024]."
    assert verify_edit.verify_texts(before, after_ok, mode="research")["status"] == "PASS"

    after_drop = "Latency decreased."
    res_fail = verify_edit.verify_texts(before, after_drop, mode="research")
    assert res_fail["status"] == "FAIL"
    assert "[^1]" in res_fail["dropped_citations"]
    assert "[Smith, 2024]" in res_fail["dropped_citations"]


def test_verify_catches_dropped_and_invented_citations_and_ignores_markdown_links() -> None:
    before = "See [1-3] and [docs](https://example.org/a) and (Smith et al., 2024) with \\autocite{doe2023}."
    after = "See [1, 3] and [docs](https://example.org/a) and (Jones et al., 2025)."
    res = verify_edit.verify_texts(before, after, mode="research", ext=".md")
    assert res["status"] == "FAIL"
    assert "[2]" in res["dropped_citations"]
    assert "\\cite{doe2023}" in res["dropped_citations"]
    assert any("Smith" in c for c in res["dropped_citations"])
    assert any("Jones" in c for c in res["invented_citations"])


def test_verify_fabrication_months_relative_temporal_and_emotions() -> None:
    before = "Our model ran on 128 MB of RAM in 2026 and lowered error to 4.2%."
    after = (
        "In March, last quarter, and 3 days ago, engineers felt excited and passionately "
        "lowered error to 4.2% on 128 MB of RAM in 2026."
    )
    res = verify_edit.verify_texts(before, after, mode="technical")
    assert res["status"] == "FAIL"
    assert "March" in res["fabricated_temporal"]
    assert "last quarter" in res["fabricated_temporal"]
    assert "3 days ago" in res["fabricated_temporal"]
    assert any("felt excited" in e.lower() for e in res["fabricated_emotions"])
    assert "passionately" in [e.lower() for e in res["fabricated_emotions"]]


def test_verify_fabrication_mid_sentence_proper_noun_and_all_caps_acronym() -> None:
    before = "The pipeline parsed 40 files cleanly."
    after = "The pipeline used Acme to parse 40 files via NASA cleanly."
    res = verify_edit.verify_texts(before, after, mode="technical")
    assert res["status"] == "FAIL"
    assert "Acme" in res["fabricated_entities"]
    assert "NASA" in res["fabricated_entities"]


def test_verify_no_false_positive_on_sentence_initial_verb_plus_known_word() -> None:
    before = "Python parses the config in 4 ms."
    after = "Using Python keeps config parsing at 4 ms."
    res = verify_edit.verify_texts(before, after, mode="technical")
    assert res["status"] == "PASS"
    assert res["fabricated_entities"] == []


def test_verify_profile_drift_warnings_and_cli_exit_codes(tmp_path: Path) -> None:
    before_p = tmp_path / "before.md"
    after_p = tmp_path / "after.md"
    profile_p = tmp_path / "profile.json"
    before_p.write_text("In today's landscape, Python checks 12 files cleanly.", encoding="utf-8")
    after_p.write_text("Python checks 12 files cleanly.", encoding="utf-8")
    profile_p.write_text(
        json.dumps(
            {
                "median_sentence_words": 25.0,
                "sentence_cv_range": [0.3, 0.7],
                "paragraph_cv_range": [0.2, 0.5],
                "median_em_dash_per_1k": 0.0,
            }
        ),
        encoding="utf-8",
    )

    proc_ok = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "verify_edit.py"), str(before_p), str(after_p), "--profile", str(profile_p), "--json"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc_ok.returncode == 0
    data = json.loads(proc_ok.stdout)
    assert data["status"] == "PASS"
    assert any("Profile drift" in w for w in data["warnings"])

    proc_bad = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "verify_edit.py"), str(before_p), str(tmp_path / "missing.md")],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc_bad.returncode == 2


def test_v210_pandoc_colon_keys_icml_acl_macros_and_provenance_tags() -> None:
    before = (
        "Prior codecs reduced jitter by 12% across 48 nodes [claim:C001] [evidence:E001,E002]. "
        "Earlier work [@smith:2024; @lee-2025; -@jones2023] and \\yrcite{patel2022} "
        "plus \\citeyearpar{wu2021} and \\citeposs{kim2020} confirm this bound."
    )
    # Identical citations and provenance kept with cleaner phrasing -> PASS
    after_ok = (
        "Earlier codecs reduced jitter by 12% on 48 nodes [claim:C001] [evidence:E001,E002]. "
        "Work by [@smith:2024; @lee-2025; -@jones2023], \\yrcite{patel2022}, "
        "\\citeyearpar{wu2021}, and \\citeposs{kim2020} supports this bound."
    )
    res_ok = verify_edit.verify_texts(before, after_ok, mode="research", ext=".md")
    assert res_ok["status"] == "PASS"
    assert res_ok["dropped_citations"] == []
    assert res_ok["dropped_provenance_tags"] == []

    # Deleting [@smith:2024], [claim:C001], [evidence:E002], and \yrcite{patel2022} fails cleanly (no 2024 number leak)
    after_drop = (
        "Prior codecs reduced jitter by 12% across 48 nodes [evidence:E001]. "
        "Earlier work [@lee-2025; -@jones2023] "
        "plus \\citeyearpar{wu2021} and \\citeposs{kim2020} confirm this bound."
    )
    res_drop = verify_edit.verify_texts(before, after_drop, mode="research", ext=".md")
    assert res_drop["status"] == "FAIL"
    assert "[@smith:2024]" in res_drop["dropped_citations"]
    assert "\\cite{patel2022}" in res_drop["dropped_citations"]
    assert "[claim:C001]" in res_drop["dropped_provenance_tags"]
    assert "[evidence:E002]" in res_drop["dropped_provenance_tags"]
    assert res_drop["dropped_numbers"] == []

    # Inventing [claim:C999] fails
    after_inv = after_ok + " Extra note [claim:C999]."
    res_inv = verify_edit.verify_texts(before, after_inv, mode="research", ext=".md")
    assert res_inv["status"] == "FAIL"
    assert "[claim:C999]" in res_inv["invented_provenance_tags"]


def test_v210_fail_on_placeholders_and_todo_markers(tmp_path: Path) -> None:
    before = "Latency dropped cleanly in this build [VERIFY]."
    after = "Latency dropped in this build [VERIFY]."

    # Pre-existing placeholder passes default diff check when unchanged
    res_default = verify_edit.verify_texts(before, after, mode="research")
    assert res_default["status"] == "PASS"
    assert res_default["placeholders_found"] == ["[VERIFY]"]
    assert res_default["disallowed_placeholders"] == []

    # --fail-on-placeholders rejects any pre-existing placeholder
    before_p = tmp_path / "b.md"
    after_p = tmp_path / "a.md"
    before_p.write_text(before, encoding="utf-8")
    after_p.write_text(after, encoding="utf-8")
    proc_strict = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "verify_edit.py"), str(before_p), str(after_p), "--fail-on-placeholders", "--json"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc_strict.returncode == 1
    data_strict = json.loads(proc_strict.stdout)
    assert data_strict["disallowed_placeholders"] == ["[VERIFY]"]

    # Combining --allow-placeholders and --fail-on-placeholders exits 2
    proc_conflict = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "verify_edit.py"),
            str(before_p),
            str(after_p),
            "--allow-placeholders",
            "--fail-on-placeholders",
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc_conflict.returncode == 2

    # Newly added [[TODO: insert stat]] or [PLACEHOLDER] fails under disallowed_placeholders
    res_todo = verify_edit.verify_texts(
        "Baseline latency stayed flat at 10 ms.",
        "Baseline latency stayed flat at 10 ms [[TODO: add p-value]].",
        mode="research",
    )
    assert res_todo["status"] == "FAIL"
    assert "[[TODO: add p-value]]" in res_todo["disallowed_placeholders"]
