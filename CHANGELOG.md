# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-11

### Added

- **Canonical `unslop-write` skill (`skills/unslop-write/SKILL.md`)** with a five-step edit-and-verify workflow, explicit prompt-injection security boundary, academic integrity policy, and four register modes (`research`, `technical`, `everyday`, `narrative`).
- **Four-layer pattern & voice references (`skills/unslop-write/references/`):** lexical stock tells, syntactic frame templates, formatting tells, discourse/rhythm metrics, discipline conventions, and non-native English (ESL) voice preservation guidance.
- **Offline Python 3.9+ standard-library CLI suite (`skills/unslop-write/scripts/`):**
  - `audit.py`: multi-format auditor (`.md`, `.tex`, `.docx`, `.txt`, `--stdin`) with paragraph/sentence CV calculation, em-dash rate tracking, context-aware significance checks, and `unslop:ignore` block support.
  - `verify_edit.py`: anti-fabrication and preservation gate checking LaTeX/numeric/parenthetical citations, statistical expressions and numbers, protected code/math/URL spans, new temporal/entity/emotion fabrications, and post-edit slop threshold.
  - `calibrate.py`: local human-sample voice profiler with 5-word shingle Jaccard deduplication and slop/em-dash outlier filtering.
- **Cross-agent packaging & installers:** manifests for Claude Code, OpenAI Codex, Cursor, Antigravity, and `.agents`, plus PowerShell 5.1 (`install/install.ps1`) and POSIX/Bash (`install/install.sh`) installers with optional `-Alias` / `--alias` frontmatter rewriting.
- **Tests, eval harness, and CI:** `pytest` unit/offline-safety suite (`tests/`), 6-case strict evaluation suite (`evals/run_eval.py`), and GitHub Actions workflow (`.github/workflows/ci.yml`).
