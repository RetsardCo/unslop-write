# Contributing to unslop-write

Thank you for contributing to `unslop-write`.

## Prerequisites

- Python 3.9 or higher (all runtime scripts use the Python standard library only)
- `pytest` for running the unit test suite (`pip install pytest`)

## Development Workflow

1. Fork and clone the repository.
2. Make focused changes inside the relevant module (`skills/unslop-write/scripts/`, `skills/unslop-write/references/`, `evals/`, or `tests/`).
3. Run the full verification suite before opening a pull request:

```bash
pytest -v
python evals/run_eval.py --strict
python skills/unslop-write/scripts/audit.py README.md skills/unslop-write/SKILL.md --max 5
```

## Guidelines

- **Zero external runtime dependencies & 100% offline:** Do not add third-party packages or network imports to `skills/unslop-write/scripts/`. Maintain Python 3.9+ compatibility (`from __future__ import annotations`).
- **Original prose & clean citations:** Do not copy verbatim text from textbooks, papers, or proprietary datasets.
- **Negative examples:** When documenting AI-slop "Before" examples in Markdown or LaTeX, wrap them in `<!-- unslop:ignore-start -->` / `<!-- unslop:ignore-end -->` (or `% unslop:ignore-start` / `% unslop:ignore-end`) so live prose remains strictly audited under `--max 5`.
- **Test coverage:** New patterns, parser edge cases, or verification rules must include unit tests in `tests/` (and fixture coverage in `evals/fixtures/` when applicable).
- **Packaging parity:** Keep version, repository, author, license, and `./skills/` paths aligned across `plugin.json`, `.claude-plugin/`, `.codex-plugin/`, `.cursor-plugin/`, and `.agents/plugins/`.
- **Single canonical `SKILL.md`:** Keep `skills/unslop-write/SKILL.md` as the only `SKILL.md` in the repository; do not add a root-level `SKILL.md`.
