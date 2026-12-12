from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "skills" / "unslop-write" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import bib_check  # noqa: E402


def test_parse_bib_brace_balanced_macros_comments_and_parens() -> None:
    bib = (
        "% leading comment\n"
        "@string{jname = \"Journal of {Testing}\"}\n"
        "@preamble{\"\\newcommand{\\noop}[1]{}\"}\n"
        "@comment{ignored entry @article{fake, title={Nope}}}\n\n"
        "@article{smith2024,\n"
        "  author = {Smith, Jane and {van der Berg}, Jan},\n"
        "  title = {{Entropy} {Bounds} in \"Edge\" Codecs},\n"
        "  journal = jname # { Quarterly},\n"
        "  year = 2024,\n"
        "  doi = {https://doi.org/10.1126/sciadv.adt3813}\n"
        "}\n\n"
        "@misc(webtool2025,\n"
        "  title = {Offline Tool},\n"
        "  year = {2025},\n"
        "  url = {https://example.org/tool}\n"
        ")\n"
    )
    entries, macros = bib_check.parse_bib_text(bib, source="refs.bib")
    assert macros["jname"] == "Journal of {Testing}"
    assert len(entries) == 2
    assert entries[0]["key"] == "smith2024"
    assert entries[0]["fields"]["journal"] == "Journal of {Testing} Quarterly"
    assert entries[1]["key"] == "webtool2025"


def test_bib_check_undefined_duplicate_missing_and_malformed_doi(tmp_path: Path) -> None:
    bib_p = tmp_path / "refs.bib"
    bib_p.write_text(
        "@article{a2024,\n"
        "  author = {Ada Lovelace},\n"
        "  title = {Analytical Engine},\n"
        "  year = {2024},\n"
        "  doi = {10.1016/j.patter.2023.100779}\n"
        "}\n\n"
        "@article{a2024,\n"
        "  title = {Missing Author and Bad DOI},\n"
        "  doi = {not-a-doi}\n"
        "}\n\n"
        "@misc{validmisc,\n"
        "  title = {Dataset Release},\n"
        "  date = {2025},\n"
        "  howpublished = {GitHub}\n"
        "}\n\n"
        "@book{orphan2020,\n"
        "  editor = {Grace Hopper},\n"
        "  title = {Compilers},\n"
        "  year = {2020}\n"
        "}\n",
        encoding="utf-8",
    )

    tex_p = tmp_path / "paper.tex"
    tex_p.write_text(
        "We cite \\cite{a2024, missing2026} and \\parencite{validmisc}.\n"
        "% \\cite{commented_out_key}\n",
        encoding="utf-8",
    )

    res = bib_check.check_bibliography([str(bib_p)], [str(tex_p)], strict_orphans=False)
    assert res["status"] == "FAIL"
    assert res["undefined_keys"] == ["missing2026"]
    assert len(res["duplicate_keys"]) == 1
    assert res["duplicate_keys"][0]["key"] == "a2024"
    assert len(res["missing_required_fields"]) == 1
    assert res["missing_required_fields"][0]["key"] == "a2024"
    assert set(res["missing_required_fields"][0]["missing"]) == {"year/date", "author/editor"}
    assert len(res["malformed_dois"]) == 1
    assert res["malformed_dois"][0]["key"] == "a2024"
    assert res["uncited_keys"] == ["orphan2020"]


def test_bib_check_strict_orphans_nocite_and_cli_exit_codes(tmp_path: Path) -> None:
    bib_p = tmp_path / "clean.bib"
    bib_p.write_text(
        "@article{k1,\n"
        "  author = {Alan Turing},\n"
        "  title = {Computable Numbers},\n"
        "  year = {1936},\n"
        "  doi = {10.1112/plms/s2-42.1.230}\n"
        "}\n"
        "@article{k2,\n"
        "  author = {Claude Shannon},\n"
        "  title = {Communication Theory},\n"
        "  year = {1948}\n"
        "}\n",
        encoding="utf-8",
    )
    tex_p = tmp_path / "paper.tex"
    tex_p.write_text("See \\citet{k1}.\n", encoding="utf-8")

    # Without --strict-orphans: uncited k2 warns but exits 0
    proc_warn = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "bib_check.py"), str(tex_p), "--bib", str(bib_p), "--json"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc_warn.returncode == 0
    data_warn = json.loads(proc_warn.stdout)
    assert data_warn["status"] == "PASS"
    assert data_warn["uncited_keys"] == ["k2"]

    # With --strict-orphans: uncited k2 fails (exit 1)
    proc_strict = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "bib_check.py"), str(tex_p), "--bib", str(bib_p), "--strict-orphans"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc_strict.returncode == 1

    # Bib-only validation (no .tex passed) -> exit 0
    proc_bib_only = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "bib_check.py"), "--bib", str(bib_p)],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc_bib_only.returncode == 0

    # \nocite{*} clears uncited_keys
    tex_nocite = tmp_path / "nocite.tex"
    tex_nocite.write_text("See \\cite{k1} and \\nocite{*}.\n", encoding="utf-8")
    res_nocite = bib_check.check_bibliography([str(bib_p)], [str(tex_nocite)], strict_orphans=True)
    assert res_nocite["status"] == "PASS"
    assert res_nocite["uncited_keys"] == []

    # Missing file -> exit 2
    proc_missing = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "bib_check.py"), "--bib", str(tmp_path / "missing.bib")],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc_missing.returncode == 2


def test_v210_pandoc_icml_acl_macros_and_recursive_follow_inputs(tmp_path: Path) -> None:
    bib_p = tmp_path / "refs.bib"
    bib_p.write_text(
        "@article{smith2024,\n  author = {Ada Smith},\n  title = {Entropy Bounds},\n  year = {2024}\n}\n"
        "@inproceedings{lee2025,\n  author = {Bo Lee},\n  title = {Fast Codecs},\n  year = {2025}\n}\n"
        "@article{patel2023,\n  author = {Dev Patel},\n  title = {Buffer Limits},\n  year = {2023}\n}\n",
        encoding="utf-8",
    )

    # Markdown with Pandoc citations, ICML/ACL cite macros, code blocks, and provenance tags
    md_p = tmp_path / "paper.md"
    md_p.write_text(
        "Prior results [@smith2024; -@lee2025] and \\yrcite{patel2023} [claim:C001].\n"
        "`[@ignored_in_code]` [user@example.com]\n",
        encoding="utf-8",
    )
    res_md = bib_check.check_bibliography([str(bib_p)], [str(md_p)], strict_orphans=True)
    assert res_md["status"] == "PASS"
    assert res_md["cited_keys_count"] == 3
    assert res_md["undefined_keys"] == []
    assert res_md["uncited_keys"] == []

    # Recursive LaTeX \input and \include with cycle + % comment guard
    ch_dir = tmp_path / "chapters"
    ch_dir.mkdir()
    main_tex = tmp_path / "main.tex"
    intro_tex = ch_dir / "intro.tex"
    methods_tex = ch_dir / "methods.tex"
    intro_tex.write_text(
        "Smith \\yrcite{smith2024} and Lee \\citeyearpar{lee2025}.\n"
        "\\input{methods}\n"
        "\\input{intro}\n",  # cycle test
        encoding="utf-8",
    )
    methods_tex.write_text("Patel \\citeposs{patel2023}.\n", encoding="utf-8")
    main_tex.write_text(
        "% \\input{chapters/commented_out}\n"
        "\\input{chapters/intro}\n"
        "\\include{chapters/missing_opt}\n",
        encoding="utf-8",
    )

    proc_inputs = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "bib_check.py"),
            str(main_tex),
            "--bib",
            str(bib_p),
            "--follow-inputs",
            "--strict-orphans",
            "--json",
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc_inputs.returncode == 0
    data_inputs = json.loads(proc_inputs.stdout)
    assert data_inputs["status"] == "PASS"
    assert data_inputs["cited_keys_count"] == 3
    assert len(data_inputs["expanded_files"]) == 2
    assert len(data_inputs["missing_inputs"]) == 1
    assert data_inputs["missing_inputs"][0]["target"] == "chapters/missing_opt"
