# AGENTS.md

Repository guidance for AI coding agents working in `unslop-write`.

## Repository Layout

- Canonical hub skill: `skills/unslop-write/SKILL.md` paired with 10 section-aware sub-skills under `skills/unslop-*/SKILL.md` (do **not** create a root `SKILL.md`).
- Offline Python CLI scripts: `skills/unslop-write/scripts/` (`audit.py`, `verify_edit.py`, `calibrate.py`, `section_audit.py`, `bib_check.py`).
- Mode and pattern references: `skills/unslop-write/references/`.
- Plugin and marketplace manifests: `plugin.json`, `.claude-plugin/`, `.codex-plugin/`, `.cursor-plugin/`, `.agents/plugins/`.
- Governance and mechanical checks: `CITATION.cff`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `tools/claim_audit.py`, `tools/lint_injection.py`.
- Installers: `install/install.ps1` (Windows PowerShell 5.1+, supports `-Suite` and `-Alias`) and `install/install.sh` (POSIX/Bash, supports `--suite` and `--alias`).
- Unit tests, evaluations, and benchmarks: `tests/`, `evals/`, `benchmarks/`, and `docs/charts/`.

## Non-Negotiable Constraints

1. **Python 3.9+ stdlib only, 100% offline:** Scripts in `skills/unslop-write/scripts/` must use `from __future__ import annotations`, avoid runtime Python 3.10+ union syntax (`X | Y` outside annotations), and contain zero network imports (`urllib`, `http`, `socket`, `requests`, `httpx`, `aiohttp`, `ftplib`, `smtplib`).
2. **No hardcoded local paths or copyrighted text:** Never commit machine-specific home paths or copy verbatim textbook/lecture material.
3. **Clean `LICENSE`:** Keep `LICENSE` as verbatim OSI MIT text with only `Copyright (c) 2026 Richard Mampo (RetsardCo)` so SPDX detection stays `MIT`. Put scholarly/ecosystem attributions in `THIRD_PARTY_NOTICES.md`.
4. **Dogfood slop budget:** All committed Markdown documentation (`README.md`, `skills/unslop-*/SKILL.md`, `references/*.md`, `references/modes/*.md`, `integrations/research-agent-skills/AGENTS.md`, `AGENTS.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `THIRD_PARTY_NOTICES.md`, `benchmarks/README.md`) must score `< 5.0` under `audit.py --max 5`. Wrap intentional negative "Before" slop examples in `<!-- unslop:ignore-start -->` and `<!-- unslop:ignore-end -->` (or `% unslop:ignore-start` / `% unslop:ignore-end` in LaTeX).
5. **Manifest parity:** Keep `name` (`unslop-write`), `version` (`2.1.0`), `license` (`MIT`), `repository`, `author`, and `skills` (`./skills/`) synchronized across all 11 `skills/unslop-*/SKILL.md` files, `CITATION.cff`, `CHANGELOG.md`, `plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.cursor-plugin/plugin.json`, `.claude-plugin/marketplace.json`, and `.agents/plugins/marketplace.json`.

## Verification Commands

Run all checks after edits:

```bash
pytest -v
python evals/run_eval.py --strict
python evals/run_triggers.py --strict
python benchmarks/verify_gate/run.py --strict
python benchmarks/section_router/run.py --strict
python tools/claim_audit.py
python tools/lint_injection.py
python skills/unslop-write/scripts/audit.py README.md skills/unslop-*/SKILL.md --max 5
```
