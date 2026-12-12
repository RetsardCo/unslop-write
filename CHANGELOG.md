# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.1.0] - 2026-12-12

### Added

- **Research partner integration (`skills/unslop-write/references/research-workflow.md` and `integrations/research-agent-skills/AGENTS.md`):** Documented the non-overlapping two-layer coordination protocol pairing `KalarisLabs/research-agent-skills` (literature discovery, provenance drafting, venue templates, online DOI verification, epistemic review) with `unslop-write` (prose auditing, section routing, offline bibliography checks, invariant verification).
- **Pre-existing placeholder submission gate (`verify_edit.py --fail-on-placeholders`):** Added an explicit submission gate (mutually exclusive with `--allow-placeholders`) that fails if any `[VERIFY]`, `[N = ?]`, `[X%]`, `[CITATION NEEDED]`, `[[TODO]]`, or `[PLACEHOLDER]` marker remains from before the edit.
- **Provenance and Pandoc protection (`verify_edit.py`, `bib_check.py`, `audit.py`):** Guarded `[claim:C###]` and `[evidence:E###]` tags plus bracketed Pandoc/Quarto citations (`[@key]`, `[-@key]`, colon-containing keys such as `[@smith:2024]`) against silent deletion, slop false positives, word-count inflation, and numeric year leakage.
- **Recursive LaTeX include resolution (`bib_check.py --follow-inputs`):** Added opt-in recursive `\input{}` and `\include{}` expansion with cycle protection and missing-include reporting, plus ICML (`\yrcite`) and ACL (`\citeyearpar`, `\citeposs`) macro coverage across `bib_check.py`, `verify_edit.py`, and `audit.py`.

### Changed

- **Hierarchy-aware manuscript section routing (`section_audit.py`):** Expanded Markdown heading parsing to `#{1,4}`, added `future research` / `future directions` under `discussion`, and added parent-role inheritance for nested unmatched or contextual subsections (`Overview`, `Findings`, `Analysis`, `Materials`) while skipping single Markdown H1 document titles and keeping back-matter sections (`Declarations`, `Appendices`, `Supplementary Materials`) isolated.
- **Expanded LaTeX non-prose skip list (`audit.py`):** Added `thebibliography`, `algorithm`, `algorithmic`, `algorithm2e`, `listing`, `tikzfigure`, `tabularx`, `tabulary`, `filecontents`, and `filecontents*` to `SKIP_TEX_ENVS`.

## [2.0.0] - 2026-12-12

### Added

- **Section-aware 11-skill suite (`skills/unslop-*/SKILL.md`):** Kept `unslop-write` as the canonical hub and added ten targeted sub-skills (`unslop-abstract-title`, `unslop-introduction`, `unslop-literature-review`, `unslop-methods-results`, `unslop-discussion-limitations`, `unslop-peer-review-rebuttal`, `unslop-thesis-capstone`, `unslop-citation-integrity`, `unslop-technical-docs`, `unslop-everyday-narrative`).
- **Section auditor (`skills/unslop-write/scripts/section_audit.py`):** Parses `.tex` and `.md` headings into ordered sections, classifies section roles to sub-skills, and enforces 10 structural and cross-section terminology checks (`abstract-word-budget`, `abstract-framing-opener`, `intro-historical-warmup`, `intro-missing-gap`, `lit-serial-recitation`, `methods-textbook-padding`, `discussion-generic-future-work`, `discussion-causal-overclaim`, `rebuttal-sycophancy`, `terminology-drift`).
- **Offline BibTeX checker (`skills/unslop-write/scripts/bib_check.py`):** Brace-balanced `.bib` parser and `\cite*` validator reporting undefined keys, duplicate keys, missing required fields, malformed DOIs, and uncited orphan entries (`--strict-orphans`).
- **Tier 4 section-router benchmark (`benchmarks/section_router/`):** Added 60 deterministic section routing, structural check, and `.tex`/`.bib` validation cases (`benchmarks/results/section-router.json`) and expanded `evals/trigger_evals.json` to 62 routing prompts across all 11 skills.

### Changed

- Updated `skills/unslop-write/SKILL.md`, `AGENTS.md`, plugin manifests, `CITATION.cff`, `tools/claim_audit.py`, `install/install.{ps1,sh}` (`-Suite` / `--suite`), and `.github/workflows/ci.yml` for the 11-skill v2.0.0 release.

## [1.2.0] - 2026-12-11

### Added

- Added zero-tolerance `llm-chat-residue` detection (`+10.0` flat penalty per occurrence) in `skills/unslop-write/scripts/audit.py`, catching leaked assistant disclaimers and knowledge-cutoff phrases even in long manuscripts.
- Added academic filler, verb, intensifier, and overuse rules in `audit.py`: `wordy-in-order-to`, `wordy-due-to-fact`, `sheds-light-on`, `paves-the-way`, `promotional-verbs`, `wide-range-of`, `empty-intensifiers` (non-narrative modes), `novel-overuse` (`research` mode), `colon-teaser-overuse`, and `transition-overuse` (`> 20%` transition openers).
- Added the Evidence-Strength Hedging Ladder and Content-Level Academic Slop Checklist to `skills/unslop-write/references/modes/research.md`, and documented v1.2.0 rules in `skills/unslop-write/references/patterns.md`.
- Acknowledged `KalarisLabs/research-agent-skills` (`unslop-academic-writing`, MIT License) in `THIRD_PARTY_NOTICES.md`.

### Changed

- Bumped skill, plugin manifest, and `CITATION.cff` version metadata to `1.2.0` and refreshed offline benchmark results and SVG charts against the v1.2.0 auditor.

## [1.1.0] - 2026-12-11

### Added

- Expanded `skills/unslop-write/references/discipline-voice.md` from four to eight scholarly fields (Computer Science & ML, Biomedical & Clinical, Life Sciences, Physics & Astronomy, Chemistry & Materials, Social Sciences & Psychology, Economics, Humanities) and grounded ESL preservation in Liang et al. (2023).
- Updated scholarly citations across `THIRD_PARTY_NOTICES.md`, `references/patterns.md`, and `references/modes/research.md` with verified DOIs and arXiv identifiers for Kobak et al. (2025), Liang et al. (2023), Liang et al. (2024), and Russell, Karpinska, & Iyyer (2025).
- Added governance documents (`CITATION.cff`, `SECURITY.md`, `CODE_OF_CONDUCT.md`), mechanical audit tools (`tools/claim_audit.py`, `tools/lint_injection.py`), and tagged release provenance automation (`.github/workflows/release.yml`).
- Added Tier 1-3 calibration, verification-gate, latency, and trigger evaluation suites under `benchmarks/` and `evals/`, paired with pure-stdlib Okabe-Ito light/dark SVG charts in `docs/charts/`.

### Changed

- Hardened `skills/unslop-write/scripts/audit.py` with LaTeX `\textemdash` and `---` em-dash detection, pipe-table skipping, list-item exclusion from paragraph CV, bigram opener checks, mode-aware em-dash pileup limits, expanded `STAT_CONTEXT_RE`, domain false-positive exclusions, span deduplication, everyday email closing exclusions, and upgraded `detect_mode()` abstract classification.
- Hardened `skills/unslop-write/scripts/verify_edit.py` with LaTeX `\\%` normalization, multiset number tracking, mode-split significant-figure checks, explicit `--allow-placeholders` and `--ignore-word-ratio` gates, `--profile` cadence comparison, expanded BibLaTeX/natbib/footnote/multi-author citation extraction, stricter temporal/entity/acronym fabrication checks, and standardized exit codes (`0`/`1`/`2`).
- Updated `skills/unslop-write/scripts/calibrate.py` to register shingles only after outlier filtering, accept `--mode` with mode-aware em-dash thresholds, and exit `1` when zero usable documents remain.
- Synchronized `skills/unslop-write/SKILL.md` to version `1.1.0` with exact CLI flags, exit codes, placeholder rules, word-ratio limits, sig-fig behavior, and semantic-inversion limits.

## [1.0.0] - 2026-12-11

### Added

- Released the canonical `unslop-write` skill (`skills/unslop-write/SKILL.md`) with a five-step edit-and-verify workflow, explicit prompt-injection security boundary, academic integrity policy, and four register modes (`research`, `technical`, `everyday`, `narrative`).
- Added four-layer pattern and voice guides (`skills/unslop-write/references/`) covering lexical stock tells, syntactic frame templates, formatting tells, discourse/rhythm metrics, discipline conventions, and non-native English (ESL) voice preservation.
- Released the offline Python 3.9+ standard-library CLI suite (`audit.py`, `verify_edit.py`, `calibrate.py`) supporting `.md`, `.tex`, `.docx`, `.txt`, and `--stdin`.
- Added cross-agent plugin manifests (Claude Code, OpenAI Codex, Cursor, Antigravity, `.agents`), Windows PowerShell 5.1 and POSIX/Bash installers with optional alias rewriting, `pytest` tests, a 6-case strict evaluation harness, and GitHub Actions CI.
