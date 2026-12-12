# Partner Workflow: Research Skill Suites + `unslop-write`

Use `unslop-write` alongside domain research skill suites such as `KalarisLabs/research-agent-skills` as two distinct layers. Each layer holds clear ownership so two skills never fight over or double-rewrite the same manuscript prose.

## Two-Layer Ownership

| Layer | Responsibility | Examples |
| --- | --- | --- |
| **Layer 1: Research & Drafting** | Literature search, study design, statistics, provenance manifests, venue formatting, online DOI lookup, epistemic review | `research-agent-skills` (`literature-review`, `scientific-writing`, `citation-verification`, `ara-rigor-reviewer`) |
| **Layer 2: Prose QA & Invariant Gate** | Slop scoring, section structural checks, offline `.bib` cross-checking, before/after preservation, placeholder gating | `unslop-write` (`audit.py`, `section_audit.py`, `bib_check.py`, `verify_edit.py`) |

`unslop-write` governs all anti-slop prose auditing and editing. Do not invoke competing generic rewriters such as `unslop-academic-writing` on text already managed by `unslop-write`.

## Conflict Resolution

1. Verified research evidence outranks style rules.
2. Methodology, reporting guidelines, and venue constraints outrank prose tightening.
3. Neither layer may invent citations, sample counts, statistics, dates, or claims.
4. Automated gates verify lexical, numeric, and bibliographic invariants rather than scientific truth. Human sign-off remains mandatory before submission.

## Seven-Step Execution Order

1. **Evidence first:** Run literature search, statistical analysis, and evidence curation before drafting prose.
2. **Draft with provenance:** Use `scientific-writing` or venue templates (`icml`, `neurips`, `nature-portfolio`, `apa7`) to establish structure and claim-to-evidence links.
3. **Epistemic check:** Run `ara-rigor-reviewer` or `scientific-critical-thinking` before prose tightening. Semantic reviewers catch directional inversions (such as flipping `increased` to `decreased`) that offline invariant checks intentionally treat as out of scope.
4. **Prose audit and top-down edit:** Run `section_audit.py <manuscript> --check-terminology` and `audit.py <manuscript> --mode research`, then apply targeted sub-skill edits (`unslop-abstract-title`, `unslop-introduction`, `unslop-literature-review`, `unslop-methods-results`, `unslop-discussion-limitations`, `unslop-peer-review-rebuttal`).
5. **Preserve same-line provenance markers:** When editing `scientific-writing` drafts, keep `[claim:C###]` and `[evidence:E###]` tags on the exact same physical line as every reported number or policy declaration. Hard-wrapping prose onto a new line separates claims from markers and breaks `audit_claims.py` and `lint_manuscript.py`.
6. **Verify invariants and re-run Layer 1 validators:** Run `verify_edit.py <before> <after> --mode research --max-after 5` (use `--fail-on-placeholders` on final submission passes so pre-existing `[VERIFY]` or `[[TODO]]` markers cannot slip through). Afterward, re-run `audit_claims.py` and `lint_manuscript.py` on `scientific-writing` workspaces.
7. **Run the four-stage citation pipeline** before final sign-off.

## Selective Task-to-Skill Pairing

Load only the 1 to 3 matching skills for the active task rather than loading every skill in context at once:

| Task | Layer 1 (Research & Drafting) | Layer 2 (Prose QA & Gates) |
| --- | --- | --- |
| Literature review | `literature-review` / `systematic-review-prisma` + `paper-lookup` | `unslop-literature-review` + `section_audit.py` + `verify_edit.py` |
| Title and abstract | `abstract-and-title` + venue skill | `unslop-abstract-title` (`--abstract-max-words`) + `verify_edit.py` |
| Introduction / Ch. 1 | `scientific-writing` / `ml-paper-writing` / `systems-paper-writing` | `unslop-introduction` + `verify_edit.py` |
| Methods and Results / Ch. 3–4 | `experimental-design` + `statistical-analysis` + `scientific-writing` | `unslop-methods-results` + `verify_edit.py` then `audit_claims.py` |
| Discussion and Limitations / Ch. 5 | `scientific-writing` + `ara-rigor-reviewer` / `scientific-critical-thinking` | `unslop-discussion-limitations` + `verify_edit.py` |
| Full thesis or capstone | `scientific-writing` + `apa7` / `venue-templates` | `unslop-thesis-capstone` (`section_audit.py --check-terminology --strict-sections`) |
| Citations and bibliography | `citation-verification` (online) -> `bibtex-hygiene` (read-only) | `unslop-citation-integrity` (`bib_check.py --strict-orphans --follow-inputs`) |
| Peer-review rebuttal | `rebuttal-and-response-to-reviewers` + `cover-letter-to-editor` | `unslop-peer-review-rebuttal` + `verify_edit.py` |
| Final submission gate | `ara-rigor-reviewer` + `audit_claims.py` + `lint_manuscript.py` | `audit.py --max 5` + `verify_edit.py --fail-on-placeholders` |

## Four-Stage Citation and Bibliography Pipeline

| Stage | Tool | Network | Safety Rules and Parser Notes |
| --- | --- | --- | --- |
| 1. Online existence | `citation-verification/scripts/verify_citations.py` | Online | Validates titles, authors, years, and DOIs via Crossref/OpenAlex/arXiv. Strip commented `% @article{...}` stubs first because naive regex scanners parse commented entries. |
| 2. BibTeX hygiene | `bibtex-hygiene/scripts/bib_lint.py` | Offline | Run **read-only** to inspect acronyms (`{BERT}`) and duplicate DOIs. Never run `--fix` on `.bib` files containing `@string` macros, BibLaTeX `date` fields, or `% UNVERIFIED` comments, because `--fix` strips `@string` definitions and all `%` comments. |
| 3. Manuscript sync | `unslop-write/scripts/bib_check.py` + `verify_edit.py` | Offline | Supports `\yrcite`, `\citeyearpar`, `\citeposs`, `@string` macros, BibLaTeX `date`, Markdown/Quarto `[@key]` citations, and recursive `\input{}`/`\include{}` via `--follow-inputs`. |
| 4. Full-text entailment | `scientific-literature/citation_checker` (optional) | Online | Audits whether cited full-text PDFs support attributed claims before journal submission. |

## Drop-In Workspace Coordination Rule

Copy [`integrations/research-agent-skills/AGENTS.md`](../../../integrations/research-agent-skills/AGENTS.md) into a project root (or append it to `GEMINI.md` / `CLAUDE.md` / `.cursor/rules/`) to enforce these boundaries automatically across agent sessions.
