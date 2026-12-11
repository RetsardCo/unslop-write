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
        "Entropy $H(X) = -\\sum p(x)\\log_2 p(x)$ fell by 9.4% (p < 0.01, 95% CI 7.1--11.7, n = 24) "
        "using `--max 5` on https://example.org/docs with twelve trials."
    )
    after = (
        "Total Productive Maintenance (TPM) reduced downtime across twelve trials "
        "\\cite{smith2024} \\citep{lee2025} [1, 2, 3] (Creswell & Creswell, 2018). "
        "Entropy $H(X) = -\\sum p(x)\\log_2 p(x)$ dropped 9.4% (p < 0.01, 95% CI 7.1--11.7, n = 24) "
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


def test_verify_catches_dropped_and_invented_citations_and_ignores_markdown_links() -> None:
    before = "See [1-3] and [docs](https://example.org/a) and (Smith et al., 2024) with \\autocite{doe2023}."
    after = "See [1, 3] and [docs](https://example.org/a) and (Jones et al., 2025)."
    res = verify_edit.verify_texts(before, after, mode="research", ext=".md")
    assert res["status"] == "FAIL"
    assert "[2]" in res["dropped_citations"]
    assert "\\cite{doe2023}" in res["dropped_citations"]
    assert any("Smith" in c for c in res["dropped_citations"])
    assert any("Jones" in c for c in res["invented_citations"])


def test_verify_spelled_integers_and_placeholders() -> None:
    before = "We fixed 12 bugs in 45 min."
    after = "We fixed twelve bugs in 45 min [VERIFY] [N = ?] [X%] [CITATION NEEDED]."
    res = verify_edit.verify_texts(before, after, mode="everyday", allow_placeholders=True)
    assert res["status"] == "PASS"
    assert res["dropped_numbers"] == []
    assert res["invented_numbers"] == []
    assert len(res["placeholders_found"]) == 4


def test_verify_anti_fabrication_guard_and_word_ratio() -> None:
    before = "Our model ran on 128 MB of RAM in 2026 and lowered error to 4.2%."
    after = (
        "Yesterday, engineers at Mount Sinai Hospital felt excited and passionately "
        "cut error to 38% on 128 MB of RAM in 2026."
    )
    res = verify_edit.verify_texts(before, after, mode="technical")
    assert res["status"] == "FAIL"
    assert "Yesterday" in res["fabricated_temporal"]
    assert "Mount Sinai Hospital" in res["fabricated_entities"]
    assert any("felt excited" in e.lower() for e in res["fabricated_emotions"])
    assert "passionately" in [e.lower() for e in res["fabricated_emotions"]]
    assert "38%" in res["invented_numbers"]
    assert "4.2%" in res["dropped_numbers"]

    # Word ratio warning when drastically truncated
    short_before = " ".join(["word"] * 40) + " with 128 MB."
    short_after = "128 MB."
    res_ratio = verify_edit.verify_texts(short_before, short_after, mode="technical")
    assert res_ratio["word_ratio"] < 0.35
    assert res_ratio["warnings"]


def test_verify_dropped_protected_spans_and_cli_exit_codes(tmp_path: Path) -> None:
    before_p = tmp_path / "before.md"
    after_p = tmp_path / "after.md"
    before_p.write_text(
        "Use `--max 5` with Total Productive Maintenance (TPM) at https://example.com/tpm and $x^2$.\n",
        encoding="utf-8",
    )
    after_p.write_text(
        "Use the tool at the website.\n",
        encoding="utf-8",
    )
    proc_fail = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "verify_edit.py"), str(before_p), str(after_p), "--json"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc_fail.returncode == 1
    data = json.loads(proc_fail.stdout)
    assert data["status"] == "FAIL"
    assert data["dropped_code_or_math"]
    assert data["dropped_urls"] == ["https://example.com/tpm"]
    assert data["dropped_acronyms"] == ["TPM"]

    after_p.write_text(
        "Run `--max 5` for Total Productive Maintenance (TPM) via https://example.com/tpm with $x^2$.\n",
        encoding="utf-8",
    )
    proc_pass = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "verify_edit.py"), str(before_p), str(after_p)],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc_pass.returncode == 0
    assert "VERIFICATION: PASS" in proc_pass.stdout


def test_verify_allows_inline_code_promoted_to_fenced_block() -> None:
    before = "In today's landscape, run `python audit.py README.md --max 5` cleanly."
    after = "Run the threshold check:\n\n```bash\npython audit.py README.md --max 5\n```\n"
    res = verify_edit.verify_texts(before, after, mode="technical", ext=".md")
    assert res["status"] == "PASS"
    assert res["dropped_code_or_math"] == []
