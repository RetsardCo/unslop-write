# Third-Party Notices and Attributions

All code, scripts, evaluation fixtures, and reference guides in `unslop-write` are original implementations licensed under the MIT License (see `LICENSE`). No copyrighted textbook excerpts, lecture slides, or proprietary external datasets are bundled in this repository.

## Scholarly Foundations

The academic editing rules and ESL preservation guidelines in `skills/unslop-write/references/` draw on published methodological and corpus-linguistic scholarship:

| Reference | Venue / Identifier | Contribution applied |
| --- | --- | --- |
| Creswell & Creswell (2018) | Research Design (5th ed.) | Terminology lock, four-level thought hierarchy, hook-and-eye coherence, Deficiencies Model |
| Pandey & Pandey (2015) | Research Methodology | Methodology alignment, SMART objective-to-method-to-data mapping, limitation reporting |
| Liang et al. (2023) | *Patterns* 4(7), `100779`, DOI `10.1016/j.patter.2023.100779` | Evidence of AI-detector false-positive bias against non-native English writers |
| Liang et al. (2024) | *ICML 2024*, `arXiv:2403.07183` | Corpus measurement of LLM lexical shifts in scientific publications |
| Kobak et al. (2025) | *Science Advances* 11(27), eadt3813, DOI `10.1126/sciadv.adt3813` | Empirical identification of post-2022 excess vocabulary in scientific abstracts |
| Russell, Karpinska, & Iyyer (2025) | *ACL 2025*, `arXiv:2501.15654` | Empirical characterization of AI-generated writing tells across prose registers |

## Ecosystem and Specification Standards

This package follows the open Agent Skills specification (`skills/<skill-name>/SKILL.md` and `agents/openai.yaml`) for cross-agent portability. Native plugin and marketplace manifests target Claude Code (`.claude-plugin/`), OpenAI Codex (`.codex-plugin/`, `.agents/plugins/`), Cursor (`.cursor-plugin/`), and Antigravity (`plugin.json`), paired with local installers for `.agents`, `.claude`, `.codex`, `.gemini`, `.cursor`, `.codeium/windsurf`, `.config/opencode`, and `.cline`.

All runtime scripts execute on the Python 3.9+ standard library with zero external packages. `pytest` is used only as an optional development and CI test runner.
