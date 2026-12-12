# Research and Writing Skill Coordination (`research-agent-skills` + `unslop-write`)

Use `KalarisLabs/research-agent-skills` and `RetsardCo/unslop-write` as two complementary, non-overlapping layers.

## Layer Ownership

1. **Layer 1 (`research-agent-skills`):** Literature discovery, study design, statistical computation, venue templates, provenance-bound drafting (`scientific-writing`), online DOI lookup (`citation-verification`), read-only BibTeX hygiene (`bibtex-hygiene`), and epistemic review (`ara-rigor-reviewer`, `scientific-critical-thinking`).
2. **Layer 2 (`unslop-write` 11-skill suite):** Anti-slop prose auditing (`audit.py`), section-aware structural and terminology checks (`section_audit.py`), offline `.tex`/`.md`/`.bib` cross-checking (`bib_check.py`), voice calibration (`calibrate.py`), and invariant edit verification (`verify_edit.py`). Supersedes `unslop-academic-writing` for prose QA so two skills never rewrite the same text.

## Conflict Resolution and Invariants

- Precedence: verified research evidence > methodology, reporting guidelines, and venue formatting > prose tightening.
- Never invent citations, sample sizes, statistics, dates, or quotes.
- Preserve technical terminology, LaTeX math, inline code, URLs, and Pandoc `[@key]` or BibTeX `\cite*` keys.
- **Same-line provenance rule:** Keep `[claim:C###]` and `[evidence:E###]` tags on the exact same physical line as each reported number or declaration so `audit_claims.py` and `lint_manuscript.py` remain valid after edits.
- **BibTeX hygiene safety:** Run `bib_lint.py` read-only. Never invoke `bib_lint.py --fix` on files with `@string` macros, BibLaTeX `date`, or `% UNVERIFIED` annotations. Strip commented `% @article{...}` entries before running `verify_citations.py`.
- Human sign-off is required before final submission.

## Execution Order

1. Gather evidence and run statistical analysis (`research-agent-skills`).
2. Draft prose and register claims (`scientific-writing` / venue template).
3. Review scientific logic and directionality (`ara-rigor-reviewer` / `scientific-critical-thinking`).
4. Audit structure and prose (`section_audit.py` + `audit.py --max 5`) and tighten top-down with the matching `unslop-*` sub-skill.
5. Verify invariants (`verify_edit.py <before> <after> --mode research --max-after 5`; add `--fail-on-placeholders` on final submission checks).
6. Re-validate Layer 1 manifests (`audit_claims.py`, `lint_manuscript.py`) and verify bibliography sync (`bib_check.py --strict-orphans --follow-inputs`).

## Selective Task Pairing (Load 1 to 3 Skills per Task)

- Literature review -> `literature-review` + `unslop-literature-review`
- Title and abstract -> `abstract-and-title` + `unslop-abstract-title`
- Introduction -> `scientific-writing` + `unslop-introduction`
- Methods and Results -> `experimental-design` + `statistical-analysis` + `unslop-methods-results`
- Discussion and Limitations -> `ara-rigor-reviewer` + `unslop-discussion-limitations`
- Full thesis / capstone -> `scientific-writing` + `venue-templates` + `unslop-thesis-capstone`
- Bibliography checks -> `citation-verification` + `bibtex-hygiene` (read-only) + `unslop-citation-integrity`
- Peer-review rebuttal -> `rebuttal-and-response-to-reviewers` + `unslop-peer-review-rebuttal`
