from __future__ import annotations

import json
import subprocess
import sys
import zipfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "skills" / "unslop-write" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import calibrate  # noqa: E402


def _make_docx(path: Path, text: str) -> None:
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>"
    )
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("word/document.xml", doc_xml)


def test_calibrate_dedupes_excludes_outliers_and_skips_pdf_gracefully(tmp_path: Path) -> None:
    samples = tmp_path / "samples"
    samples.mkdir()

    clean_1 = (
        "We measured parser throughput across 120 log files on a four-core laptop. "
        "Median latency stayed under 14 ms. Memory stayed below 32 MB throughout our test run."
    )
    (samples / "doc1.md").write_text(clean_1, encoding="utf-8")
    (samples / "doc1_copy.txt").write_text(clean_1 + " Extra trailing note.", encoding="utf-8")

    (samples / "doc2.tex").write_text(
        "Our solver converges in 18 iterations on sparse graphs. "
        "We compared runtime against three baseline queues. "
        "Variance across seeds remained below 2.1 percent.",
        encoding="utf-8",
    )

    _make_docx(
        samples / "doc3.docx",
        "I tested the calibration pipeline on local notes. Short sentences kept rhythm varied and direct.",
    )

    (samples / "slop_outlier.md").write_text(
        "In today's rapidly evolving landscape, we delve into a groundbreaking tapestry "
        "of pivotal synergy. It is crucial to note that this unlocks the full potential.",
        encoding="utf-8",
    )

    (samples / "emdash_outlier.md").write_text(
        "The server\u2014which runs offline\u2014handles traffic\u2014fast and cleanly\u2014across all nodes "
        "without dropping packets in normal operation.",
        encoding="utf-8",
    )

    (samples / "dummy.pdf").write_bytes(b"%PDF-1.4\nnot-a-real-pdf-stream")

    profile = calibrate.calibrate_paths(
        [str(samples)],
        mode="auto",
        max_slop=5.0,
        max_em_dash=4.0,
        dedupe_threshold=0.75,
    )
    assert profile["docs_scanned"] == 6
    assert profile["docs_deduped"] == 1
    assert profile["docs_excluded_outliers"] == 2
    assert profile["docs_used"] == 3
    assert profile["median_sentence_words"] > 0
    assert len(profile["sentence_cv_range"]) == 2
    assert len(profile["paragraph_cv_range"]) == 2
    assert profile["median_em_dash_per_1k"] == 0.0
    assert profile["first_person_rate"] > 0.0
    assert isinstance(profile["top_domain_terms"], list)


def test_calibrate_outlier_never_dedupes_subsequent_clean_doc(tmp_path: Path) -> None:
    samples = tmp_path / "samples"
    samples.mkdir()
    # Alphabetically first doc is an excluded outlier (high em-dash rate)
    shared = (
        "The telemetry parser reads incoming packets from local ring buffers and validates checksums "
        "across multiple worker threads during peak queue saturation."
    )
    (samples / "a_outlier.md").write_text(
        shared.replace(" ", "\u2014", 4),
        encoding="utf-8",
    )
    # Alphabetically second doc shares high shingle overlap with a_outlier, but is clean
    (samples / "b_clean.md").write_text(shared, encoding="utf-8")

    profile = calibrate.calibrate_paths([str(samples)], max_slop=5.0, max_em_dash=4.0, dedupe_threshold=0.50)
    assert profile["docs_excluded_outliers"] == 1
    assert profile["docs_deduped"] == 0
    assert profile["docs_used"] == 1


def test_calibrate_mode_aware_max_em_dash_defaults(tmp_path: Path) -> None:
    samples = tmp_path / "s"
    samples.mkdir()
    # ~5.0 em-dashes per 1k words (2 dashes in 40 words = 50/1k? Wait: need ~400 words for 5.0/1k)
    words_400 = " ".join(["story"] * 398)
    (samples / "story.txt").write_text(f"She paused\u2014briefly\u2014and kept walking. {words_400}.", encoding="utf-8")

    prof_tech = calibrate.calibrate_paths([str(samples)], mode="technical")
    assert prof_tech["max_em_dash"] == 4.0
    assert prof_tech["docs_used"] == 0

    prof_narr = calibrate.calibrate_paths([str(samples)], mode="narrative")
    assert prof_narr["max_em_dash"] == 6.0
    assert prof_narr["docs_used"] == 1


def test_calibrate_exit_code_1_when_zero_docs_used(tmp_path: Path) -> None:
    samples = tmp_path / "empty_slop"
    samples.mkdir()
    (samples / "bad.md").write_text(
        "We delve into a groundbreaking tapestry of pivotal synergy.",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "calibrate.py"), str(samples), "--json"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 1
    data = json.loads(proc.stdout)
    assert data["docs_used"] == 0


def test_calibrate_exit_code_2_on_missing_path() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "calibrate.py"), "nonexistent_dir_xyz"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 2


def test_calibrate_cli_out_and_json(tmp_path: Path) -> None:
    samples = tmp_path / "s"
    samples.mkdir()
    (samples / "a.txt").write_text(
        "We built a small parser. It reads plain text in 3 ms and checks line counts.",
        encoding="utf-8",
    )
    out_file = tmp_path / "out" / "voice-profile.json"
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "calibrate.py"),
            str(samples),
            "--out",
            str(out_file),
            "--json",
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 0
    assert out_file.is_file()
    cli_data = json.loads(proc.stdout)
    file_data = json.loads(out_file.read_text(encoding="utf-8"))
    assert cli_data == file_data
    assert cli_data["docs_used"] == 1


def test_calibrate_first_person_and_top_domain_terms(tmp_path: Path) -> None:
    samples = tmp_path / "fp"
    samples.mkdir()
    (samples / "doc.md").write_text(
        "We trained spectroscopy pipelines on baseline spectra. Our spectroscopy sensor calibrated spectra cleanly.",
        encoding="utf-8",
    )
    profile = calibrate.calibrate_paths([str(samples)], mode="research")
    assert profile["docs_used"] == 1
    assert profile["first_person_rate"] > 0.05
    terms = [t["term"] for t in profile["top_domain_terms"]]
    assert "spectroscopy" in terms
