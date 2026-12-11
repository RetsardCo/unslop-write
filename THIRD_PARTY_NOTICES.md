# Third-Party Notices and Attributions

All code, scripts, evaluation fixtures, and reference guides in `unslop-write` are original implementations licensed under the MIT License (see `LICENSE`). No copyrighted textbook excerpts, lecture slides, or proprietary external datasets are bundled in this repository.

## Scholarly Foundations

The academic editing heuristics and research-mode guidelines in `skills/unslop-write/references/modes/research.md` draw on established methodological and corpus-linguistic scholarship:

- **Creswell & Creswell (2018):** Terminology consistency (term locking), four-level thought hierarchy, hook-and-eye paragraph coherence, and the Deficiencies Model for problem statements.
- **Pandey & Pandey (2015):** Research methodology alignment, SMART objective-to-method-to-data mapping, and transparent limitation reporting.
- **Kobak et al. (2025):** Empirical identification of LLM-associated excess vocabulary in scientific and biomedical literature.
- **Russell et al. (2026):** Empirical characterization of AI-generated writing tells across academic and general prose registers.

## Ecosystem and Specification Standards

- **Agent Skills Specification:** Follows the open `SKILL.md` directory convention (`skills/<skill-name>/SKILL.md` and `agents/openai.yaml`) for cross-agent skill portability.
- **Cross-Agent Plugin Packaging:** Includes native plugin and marketplace manifests for Claude Code (`.claude-plugin/`), OpenAI Codex (`.codex-plugin/`, `.agents/plugins/`), Cursor (`.cursor-plugin/`), and Antigravity (`plugin.json`), plus local installers targeting `.agents`, `.claude`, `.codex`, `.gemini`, `.cursor`, `.codeium/windsurf`, `.config/opencode`, and `.cline`.
- **Runtime Environment:** All scripts run exclusively on the Python 3.9+ standard library with zero external runtime packages. `pytest` is used only as an optional development and CI test runner.
