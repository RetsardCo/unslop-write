# Contributing to unslop-write

Thank you for contributing to `unslop-write`.

## Prerequisites

- Python 3.9 or higher (all runtime scripts use the Python standard library only)
- `pytest` for running the unit test suite (`pip install pytest`)

## Development Workflow

1. Fork and clone the repository.
2. Make focused changes inside the relevant module (`skills/unslop-write/scripts/`, `skills/unslop-write/references/`, `evals/`, `benchmarks/`, `tools/`, or `tests/`).
3. Run the full verification suite before opening a pull request:

```bash
pytest -v
python evals/run_eval.py --strict
python evals/run_triggers.py --strict
python benchmarks/verify_gate/run.py --strict
python tools/claim_audit.py
python tools/lint_injection.py
python skills/unslop-write/scripts/audit.py README.md skills/unslop-write/SKILL.md --max 5
```

## Guidelines

1. **Zero external runtime dependencies**: Keep `skills/unslop-write/scripts/` free of third-party packages and network imports, and preserve Python 3.9+ compatibility (`from __future__ import annotations`).
2. **Original prose and clean citations**: Never copy verbatim text from textbooks, papers, or proprietary datasets.
3. **Negative examples**: Wrap AI-slop "Before" examples in `<!-- unslop:ignore-start -->` / `<!-- unslop:ignore-end -->` (or `% unslop:ignore-start` / `% unslop:ignore-end`) so live prose stays under `--max 5`.
4. **Test coverage**: Add unit tests in `tests/` (and fixture or benchmark coverage in `evals/` or `benchmarks/` when relevant) for new patterns, parser edge cases, or verification rules.
5. **Packaging parity**: Synchronize version, repository, author, license, and `./skills/` paths across `SKILL.md`, `CITATION.cff`, `CHANGELOG.md`, `plugin.json`, `.claude-plugin/`, `.codex-plugin/`, `.cursor-plugin/`, and `.agents/plugins/`.
6. **Single canonical `SKILL.md`**: Keep `skills/unslop-write/SKILL.md` as the only `SKILL.md` in the repository; never add a root-level `SKILL.md`.
