# unslop-write

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/charts/hero-editorial-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/charts/hero-editorial-light.svg">
    <img alt="unslop-write editorial redline proof and offline benchmark figures" src="docs/charts/hero-editorial-light.svg">
  </picture>
</p>

[![CI](https://github.com/RetsardCo/unslop-write/actions/workflows/ci.yml/badge.svg?style=flat-square)](https://github.com/RetsardCo/unslop-write/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-334155.svg?style=flat-square&labelColor=1e293b)](LICENSE)
[![Python 3.9+ stdlib](https://img.shields.io/badge/Python-3.9%2B%20stdlib-1e3a5f.svg?style=flat-square&labelColor=1e293b)](skills/unslop-write/scripts/audit.py)
[![Version 2.1.0](https://img.shields.io/badge/Release-v2.1.0-334155.svg?style=flat-square&labelColor=1e293b)](CHANGELOG.md)

**Works with:** Claude Code · Antigravity · OpenAI Codex · Cursor · Windsurf · GitHub Copilot · Gemini CLI · OpenCode · Cline

```bash
npx skills add RetsardCo/unslop-write
```

*(Uses the open [Agent Skills CLI](https://skills.sh/) — `unslop-write` is an agent skill repository, not an npm library.)*

Or paste this one-line setup prompt into any coding agent:

> Install the `unslop-write` skill from `https://github.com/RetsardCo/unslop-write` into my local agent skills directory (or run `npx skills add RetsardCo/unslop-write`), verify `python skills/unslop-write/scripts/audit.py --help` runs offline, and summarize the installed skill path.

<p>
  <a href="#writing-failures-this-solves">What It Solves</a> ·
  <a href="#11-skill-section-aware-suite">11-Skill Suite</a> ·
  <a href="#proof-before-you-install">Live Proofs</a> ·
  <a href="#benchmark-evidence">Benchmarks</a> ·
  <a href="#install-in-10-seconds">Install</a> ·
  <a href="#collaborating-with-research-agent-skills">Pair with Research Skills</a> ·
  <a href="#modes--8-field-voice-guide">Modes &amp; Voice</a> ·
  <a href="#scholarly-foundations">Research</a> ·
  <a href="#security-boundary">Security</a> ·
  <a href="#faq">FAQ</a>
</p>

---

## Writing Failures This Solves

AI-assisted drafts fail in predictable ways: leaked assistant chat residue (`As an AI language model`, `Certainly!`), stock vocabulary (`delve`, `tapestry`, `pivotal`, repeated `novel`), throat-clearing frames (`It is crucial to note that`), colon teasers, `> 20%` transition-adverb overuse, bold-lead bullet walls, uniform sentence cadences, and over-eager edits that silently alter numbers or drop citations. Every `llm-chat-residue` hit applies a flat `+10.0` document penalty so even one leaked assistant phrase inside a 10,000-word manuscript fails `--max 5`.

```mermaid
flowchart LR
  A["Draft (.md / .tex / .docx / .txt)"] --> B["audit.py (4-layer score)"]
  B --> C{"Mode Rules"}
  C -->|"research / technical / everyday / narrative"| D["Top-Down Revision"]
  D --> E["verify_edit.py (Citation, Math, Fact Gate)"]
  E -->|"exit 0 (PASS)"| F["Verified Output"]
  E -->|"exit 1 (FAIL)"| D
```

### What It Does Not Do

1. No AI-detector evasion: `unslop-write` improves prose clarity and conciseness rather than randomizing tokens or optimizing against commercial detectors.
2. No pure semantic-inversion checks: `verify_edit.py` flags dropped or invented citations, numbers, units, code/math spans, and fabricated dates/entities/emotions; if an edit flips `"A increased B"` to `"A decreased B"` while keeping every number identical (`0/10` caught on our out-of-scope semantic probe set), human review must catch that polarity flip.
3. No blind from-scratch drafting: the scripts audit and tighten existing drafts rather than inventing missing evidence, so missing numbers require explicit `[VERIFY]`, `[N = ?]`, `[X%]`, or `[CITATION NEEDED]` markers under `--allow-placeholders`.

---

## 11-Skill Section-Aware Suite

`unslop-write` anchors a modular 11-skill suite: `section_audit.py` classifies `.tex` and `.md` headings into manuscript roles, runs 10 structural/terminology checks, and routes each part to a focused sub-skill, while `bib_check.py` audits `\cite*` keys against `.bib` files offline.

| Skill | Role / Target | Primary Offline Checks |
| --- | --- | --- |
| [`unslop-write`](skills/unslop-write/SKILL.md) | Canonical hub & full-draft workflow | 4-layer slop audit, verify gate, calibration |
| [`unslop-abstract-title`](skills/unslop-abstract-title/SKILL.md) | Paper titles and abstracts | `abstract-word-budget`, `abstract-framing-opener` |
| [`unslop-introduction`](skills/unslop-introduction/SKILL.md) | Introductions, backgrounds, problem gaps | `intro-historical-warmup`, `intro-missing-gap` |
| [`unslop-literature-review`](skills/unslop-literature-review/SKILL.md) | Related work and literature reviews | `lit-serial-recitation`, thematic synthesis |
| [`unslop-methods-results`](skills/unslop-methods-results/SKILL.md) | Methods, setup, evaluation, results | `methods-textbook-padding`, exact statistics |
| [`unslop-discussion-limitations`](skills/unslop-discussion-limitations/SKILL.md) | Discussion, limitations, conclusion | `discussion-generic-future-work`, `discussion-causal-overclaim` |
| [`unslop-peer-review-rebuttal`](skills/unslop-peer-review-rebuttal/SKILL.md) | Reviewer responses and rebuttal letters | `rebuttal-sycophancy`, evidence-backed replies |
| [`unslop-thesis-capstone`](skills/unslop-thesis-capstone/SKILL.md) | Multi-chapter theses and capstones | `terminology-drift` across chapters |
| [`unslop-citation-integrity`](skills/unslop-citation-integrity/SKILL.md) | `.bib` entries, DOIs, and `\cite*` keys | Undefined, duplicate, or orphan keys, malformed DOIs |
| [`unslop-technical-docs`](skills/unslop-technical-docs/SKILL.md) | READMEs, RFCs, ADRs, API docs, postmortems | Mechanism-first prose, verbatim flags and code |
| [`unslop-everyday-narrative`](skills/unslop-everyday-narrative/SKILL.md) | Emails, memos, essays, proposals, stories | Direct ask, zero fake warmth or moralizing endings |

---

## Proof Before You Install

### 1. Research / LaTeX Proof: Cuts AI Filler While Keeping Citations, Stats, and Math

**Before (`evals/fixtures/research_abstract_before.tex`):**

<!-- unslop:ignore-start -->
```latex
\begin{abstract}
In today's rapidly evolving landscape of telemetry compression, adaptive quantization encoders require tight bounds on symbol-rate variation across 48 edge sensor nodes \cite{smith2024, lee2025}. This study delves into entropy-bounded coding using Shannon entropy, $H(X) = -\sum p(x)\log_2 p(x)$, to evaluate bit-rate behavior across varying packet loads. Compared with fixed-step baselines, the adaptive encoder reduced packet overhead and improved bit-rate stability ($p < 0.01$, 95\% CI 7.1--11.7~kbps). Moreover, these measurements indicate that tracking local symbol distributions improves link efficiency on constrained wireless sensor networks without increasing buffer allocation.
\end{abstract}
```
<!-- unslop:ignore-end -->

**After (`evals/fixtures/research_abstract_after.tex`):**

```latex
\begin{abstract}
Adaptive quantization encoders require tight bounds on symbol-rate variation across 48 edge sensor nodes \cite{smith2024, lee2025}. We evaluate an entropy-bounded codec using Shannon entropy, $H(X) = -\sum p(x)\log_2 p(x)$, across varying packet loads. Compared with fixed-step baselines, the adaptive encoder reduced packet overhead and improved bit-rate stability ($p < 0.01$, 95\% CI 7.1--11.7~kbps). Tracking local symbol distributions improves link efficiency on constrained wireless sensor networks without increasing buffer allocation.
\end{abstract}
```

**Verbatim `verify_edit.py` output (`exit 0`):**

```text
VERIFICATION: PASS
Mode: research
Slop Index: 53.00 -> 0.00 (delta -53.00, 100.0% reduction)
Words: 86 -> 68 (ratio 0.79)
Citations: dropped=0, invented=0
Numbers/Stats: dropped=0, invented=0
Protected spans: dropped_code_or_math=0, dropped_urls=0, dropped_acronyms=0
Fabrication guard: 0 flag(s)
```

### 2. Zero-Hallucination Proof: Catches Dropped Citations and Invented Numbers (`exit 1`)

**Before (`evals/fixtures/fabricated_negative_before.tex`):**

<!-- unslop:ignore-start -->
```latex
It is crucial to note that priority inheritance prevents priority inversion deadlocks across 16 real-time tasks \cite{smith2024, lee2025}. This paper delves into lock contention traces collected from embedded RTOS kernels running periodic control loops under strict deadline bounds. Prior scheduling benchmarks recorded bounded blocking times when mutex owners inherit higher waiter priorities cleanly, keeping worst-case dispatch jitter predictable across high-load intervals.
```
<!-- unslop:ignore-end -->

**Rejected Edit (`evals/fixtures/fabricated_negative_after.tex`):**

```latex
Priority inheritance prevents deadlocks across 16 real-time tasks \cite{lee2025}. Benchmarks completed yesterday show a 38\% reduction in worst-case lock contention latency across RTOS kernels.
```

**Verbatim `verify_edit.py` catch (`exit 1`):**

```text
VERIFICATION: FAIL
Mode: research
Slop Index: 50.00 -> 0.00 (delta -50.00, 100.0% reduction)
Words: 60 -> 24 (ratio 0.40)
Citations: dropped=1, invented=0
Numbers/Stats: dropped=0, invented=1
Protected spans: dropped_code_or_math=0, dropped_urls=0, dropped_acronyms=0
Fabrication guard: 1 flag(s)
  Dropped citations: \cite{smith2024}
  Invented numbers: 38%
  Fabricated temporal: yesterday
```

---

## How `unslop-write` Compares

| Capability | `unslop-write` | Prompt-Only Humanizers | General CLI / SaaS Tools |
| --- | --- | --- | --- |
| 100% offline, zero-network Python stdlib | Yes (`audit.py`, `verify_edit.py`, `calibrate.py`) | Depends on host LLM | Cloud API or external runtime deps |
| Native `.tex`, `.docx`, `.md`, `.txt` parsing | Yes (skips math, tables, code, comments) | Manual copy-paste | Partial (`.md` / `.txt` common) |
| Citation & statistic verification gate | Yes (BibTeX, BibLaTeX, `[1-4]`, author-year, `p`, `CI`, sig-figs) | None | None |
| Anti-fabrication guard | Yes (dates, numbers, entities, emotions, word ratio) | None | None |
| 4 register-aware writing modes + ESL rules | `research`, `technical`, `everyday`, `narrative` | Single generic prompt | Fixed global rules |
| Universal cross-agent packaging | `SKILL.md` + 6 manifests + PS/Bash installers | Copy-paste text | Single-vendor binary or SaaS |

---

## Benchmark Evidence

All numbers below come directly from committed offline JSON outputs in [`benchmarks/results/`](benchmarks/results/) and are cross-checked by [`tools/claim_audit.py`](tools/claim_audit.py). Full methodology and source manifests live in [`benchmarks/README.md`](benchmarks/README.md).

### Pre-LLM Corpus Calibration & ESL Parity

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/charts/calibration-editorial-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/charts/calibration-editorial-light.svg">
    <img alt="Tier 1 calibration clean rates across four genres and ESL proxy splits" src="docs/charts/calibration-editorial-light.svg">
  </picture>
</p>

Across held-out pre-LLM human corpora, `audit.py` passes `85.0%` of OpenAlex 2016–2018 research abstracts (`n=100`), `90.0%` of pre-2020 Python PEPs and IETF RFCs (`n=30`), `100.0%` of pre-2022 Python release notes (`n=30`), and `86.7%` of pre-1928 Project Gutenberg excerpts (`n=30`) under `--max 5`. On OpenAlex institutional-country proxies (`n=50` per arm), non-Anglophone abstracts scored `90.0%` clean vs `86.0%` for Anglophone (`4.0` pp gap favoring non-Anglophone). `detect_mode()` classifies plain-text research abstracts at `96.0%` (`96/100`), and separating 2024–2025 excess-vocabulary abstracts from 2012–2018 controls (`n=50` vs `n=50`) yields AUROC `0.97` (`100.0%` sensitivity, `88.0%` specificity).

<details>
<summary>Raw calibration numbers, ESL caveats, and head-to-head vs. slop_check.py</summary>

| Metric | Split / Sample | Value | Wilson 95% CI / Notes |
| --- | --- | ---: | --- |
| Research clean rate | `n=100` (2016–2018 OpenAlex) | 85.0% (`85/100`) | `[0.7672, 0.9069]`, mean slop `1.98` |
| Technical clean rate | `n=30` (pre-2020 PEPs & RFCs) | 90.0% (`27/30`) | `[0.7438, 0.9654]`, mean slop `3.12` |
| Everyday clean rate | `n=30` (pre-2022 Python releases) | 100.0% (`30/30`) | `[0.8865, 1.0000]`, mean slop `0.00` |
| Narrative clean rate | `n=30` (pre-1928 Gutenberg) | 86.7% (`26/30`) | `[0.7032, 0.9469]`, mean slop `1.33` |
| ESL proxy clean rate | Anglo `n=50` vs Non-Anglo `n=50` | 86.0% vs 90.0% | `4.0` pp gap (country-code institutional proxy, not verified L1) |
| `detect_mode(research)` | `n=100` plain-text abstracts | 96.0% (`96/100`) | `[0.9016, 0.9843]` |
| 2024–25 Excess vs 2012–18 | `n=50` vs `n=50` | AUROC `0.97` | Sens `100.0%` (`[0.9287, 1.0]`), Spec `88.0%` (`[0.7620, 0.9438]`) |
| Head-to-head vs `slop_check.py` | Hard-wrap / Uniform-para / Clean email | `53.0` / flagged / `0.0` | `slop_check.py`: `0.0` (missed) / `0.0` (missed) / `322.6` (FP) |

</details>

### Edit-Verification Gate (`n=150`) & Throughput

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/charts/verify-editorial-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/charts/verify-editorial-light.svg">
    <img alt="Tier 2 verify-gate catch rates across 14 adversarial classes and 40 clean rewrites" src="docs/charts/verify-editorial-light.svg">
  </picture>
</p>

Across `140` in-scope pairs (`100` adversarial mutations across `14` classes + `40` clean rewrites), `verify_edit.py` achieves `100.0%` recall (`1.0`), `100.0%` precision (`1.0`), `F1=1.0000`, and `0.0%` false alarm rate (`0/40`), while catching `0/10` pure semantic inversions as documented. All `62/62` trigger-routing prompts (`20` core positive, `20` near-miss negative, `22` sub-skill routing across all `11` skills) route accurately, and `audit.py` processes `2,000`-word `.md` files in `48.82` ms median (`41,252` words/sec).

On **Tier 4 (`benchmarks/results/section-router.json`, `n=60`)**, `section_audit.py` routes `48/48` manuscript sections (`100.0%` accuracy, 95% CI `[0.9259, 1.0000]`) and detects all 10 structural/terminology checks at `1.0000` F1 (`TP=24, FP=0, TN=24, FN=0`, `0.0%` FAR), while `bib_check.py` scores `12/12` (`100.0%` accuracy, 95% CI `[0.7575, 1.0000]`) across `.tex`/`.bib` validation pairs.

<details>
<summary>Raw fixture regression table (evals/run_eval.py --strict), Tier 4 summary, and throughput</summary>

| Case | Mode | Before Slop | After Slop | Reduction | Verify Gate | Expected | Outcome | Notes |
| --- | --- | ---: | ---: | ---: | --- | --- | --- | --- |
| `research_abstract` | `research` | 53.00 | 0.00 | 100.0% | `PASS` (exit 0) | `PASS` | **OK** | cites_drop=0, stats_drop=0, fab=0 |
| `capstone_intro` | `research` | 65.69 | 0.00 | 100.0% | `PASS` (exit 0) | `PASS` | **OK** | cites_drop=0, stats_drop=0, fab=0 |
| `technical_readme` | `technical` | 53.00 | 0.00 | 100.0% | `PASS` (exit 0) | `PASS` | **OK** | cites_drop=0, stats_drop=0, fab=0 |
| `everyday_update` | `everyday` | 67.00 | 0.00 | 100.0% | `PASS` (exit 0) | `PASS` | **OK** | cites_drop=0, stats_drop=0, fab=0 |
| `clean_human_control` | `research` | 0.00 | 0.00 | 0.0% | `PASS` (exit 0) | `PASS (<5.0)` | **OK** | control_index=0.00, fab=0 |
| `fabricated_negative` | `research` | 50.00 | 0.00 | 100.0% | `FAIL` (exit 1) | `FAIL (guard)` | **OK** | dropped `\cite{smith2024}`; invented `38%`; temporal `yesterday` |

- `Summary: 6/6 evaluation cases met expectations (strict=true).`
- Trigger routing (`evals/run_triggers.py --strict`): `62/62` (`100.0%`, `22/22` sub-skill routing, `F1=1.0000`).
- Tier 4 Section Router & Bib Check (`benchmarks/section_router/run.py --strict`): `48/48` routing (`100.0%`), `24/24` section checks (`F1=1.0000`, `FAR=0.0%`), `12/12` `.tex`/`.bib` checks (`100.0%`).
- Offline speed (`benchmarks/results/perf.json`): `.md` 500w `12.54` ms / 2k `48.82` ms (`41,252` words/sec) / 10k `499.67` ms; `.tex` 2k `122.60` ms; `.docx` 2k `108.80` ms.

</details>

---

## Install in 10 Seconds

| Method | Command | Notes |
| --- | --- | --- |
| One-Prompt Setup | Paste the prompt at the top of this README into any agent | Works in Claude Code, Antigravity, Codex, Cursor, Windsurf, Copilot, Gemini CLI, OpenCode, Cline |
| Universal CLI | `npx skills add RetsardCo/unslop-write` | Uses the open Agent Skills CLI (`skills.sh`) |
| Claude Code Marketplace | `/plugin marketplace add RetsardCo/unslop-write` then `/plugin install unslop-write` | Installs plugin + skill directly |
| Windows PowerShell 5.1+ | `.\install\install.ps1 -Suite` (or `-Target claude -Alias unslop`) | Installs all 11 suite skills (`-Suite`) or core skill (`unslop-write`) |
| macOS / Linux Bash | `bash install/install.sh --suite` (or `--target codex --alias unslop`) | Installs all 11 suite skills (`--suite`) or rewrites `name:` via `--alias` |
| Standalone Python CLI | `python skills/unslop-write/scripts/audit.py <file> --max 5` | Python 3.9+ stdlib only; zero packages or network calls |

### Standalone CLI Examples

```bash
# Audit one or more drafts (.md, .tex, .docx, .txt) or pipe via --stdin
python skills/unslop-write/scripts/audit.py paper.tex --mode research --max 5

# Route manuscript sections, audit structure, and check cross-chapter terminology drift
python skills/unslop-write/scripts/section_audit.py paper.tex --strict-sections --check-terminology --max 5

# Validate LaTeX \cite* or Pandoc [@key] citations against .bib entries (follow \input/\include)
python skills/unslop-write/scripts/bib_check.py paper.tex --bib refs.bib --strict-orphans --follow-inputs

# Verify an edited draft against the original (pass --fail-on-placeholders before submission)
python skills/unslop-write/scripts/verify_edit.py before.tex after.tex --mode research --max-after 5 --fail-on-placeholders

# Calibrate cadence targets from strictly human-authored pre-AI samples
python skills/unslop-write/scripts/calibrate.py ./human_samples --mode research --out voice-profile.json
```

---

## Collaborating with `research-agent-skills`

`unslop-write` works as the Layer 2 prose-quality and integrity gate alongside [`KalarisLabs/research-agent-skills`](https://github.com/KalarisLabs/research-agent-skills) (Layer 1). Each suite holds distinct duties so two writing skills never double-edit the same manuscript text.

| Layer | Repository | What It Handles |
| --- | --- | --- |
| **Layer 1: Research & Drafting** | `KalarisLabs/research-agent-skills` | Literature search, study design, statistics, provenance manifests (`scientific-writing`), venue templates, online DOI verification (`citation-verification`), epistemic review (`ara-rigor-reviewer`) |
| **Layer 2: Prose QA & Invariant Gate** | `RetsardCo/unslop-write` | Offline 4-layer slop audit (`audit.py`), hierarchy-aware section checks (`section_audit.py`), `.tex`/`.md`/`.bib` sync (`bib_check.py`), fact/citation/provenance gate (`verify_edit.py`) |

```mermaid
flowchart LR
  A["1. Research & Stats\n(research-agent-skills)"] --> B["2. Provenance Draft\n(scientific-writing / venue)"]
  B --> C["3. Epistemic Review\n(ara-rigor-reviewer)"]
  C --> D["4. Audit & Tightening\n(section_audit.py + unslop-*)"]
  D --> E["5. Offline Verify Gate\n(verify_edit.py + bib_check.py)"]
  E -->|"exit 1"| D
  E -->|"exit 0"| F["6. Re-Verify Provenance\n(audit_claims.py + verify_citations.py)"]
  F --> G["7. Human Review"]
```

### How to Set Up Both Together

**1. Install both skill suites:**

```bash
npx skills add KalarisLabs/research-agent-skills
npx skills add RetsardCo/unslop-write
```

**2. Connect them in your agent rules (one-line prompt or manual copy):**

Paste this into Antigravity, Claude Code, Codex, Cursor, Windsurf, Copilot, or Gemini CLI:

> Install both `KalarisLabs/research-agent-skills` and `RetsardCo/unslop-write`, then copy `integrations/research-agent-skills/AGENTS.md` from `unslop-write` into my workspace rules (or append its coordination rules to `GEMINI.md` / `CLAUDE.md` / `.cursor/rules/`) without modifying the installed `research-agent-skills` plugin files, so `unslop-write` supersedes `unslop-academic-writing` for all prose audits and edit verification.

Or copy [`integrations/research-agent-skills/AGENTS.md`](integrations/research-agent-skills/AGENTS.md) directly into the root of any research repository:

```bash
cp integrations/research-agent-skills/AGENTS.md /path/to/your-paper/AGENTS.md
```

### Task-to-Skill Pairing (Load 1 to 3 Skills per Task)

| Task | Layer 1 (`research-agent-skills`) | Layer 2 (`unslop-write`) |
| --- | --- | --- |
| Literature review | `literature-review` / `systematic-review-prisma` + `paper-lookup` | `unslop-literature-review` + `section_audit.py` + `verify_edit.py` |
| Title & abstract | `abstract-and-title` + venue skill | `unslop-abstract-title` (`--abstract-max-words`) + `verify_edit.py` |
| Introduction / Ch. 1 | `scientific-writing` / `ml-paper-writing` / `systems-paper-writing` | `unslop-introduction` + `verify_edit.py` |
| Methods & Results / Ch. 3–4 | `experimental-design` + `statistical-analysis` + `scientific-writing` | `unslop-methods-results` + `verify_edit.py` -> re-run `audit_claims.py` |
| Discussion & Limitations | `scientific-writing` + `ara-rigor-reviewer` / `scientific-critical-thinking` | `unslop-discussion-limitations` + `verify_edit.py` |
| Full thesis / capstone | `scientific-writing` + `apa7` / `venue-templates` | `unslop-thesis-capstone` (`section_audit.py --check-terminology --strict-sections`) |
| Citations & bibliography | `citation-verification` (online) -> `bibtex-hygiene` (`bib_lint.py` read-only) | `unslop-citation-integrity` (`bib_check.py --strict-orphans --follow-inputs`) |
| Peer-review rebuttal | `rebuttal-and-response-to-reviewers` + `cover-letter-to-editor` | `unslop-peer-review-rebuttal` + `verify_edit.py` |
| Final submission gate | `ara-rigor-reviewer` + `audit_claims.py` + `lint_manuscript.py` | `audit.py --max 5` + `verify_edit.py --fail-on-placeholders` |

### Interoperability Guarantees & Safety Notes

1. Provenance & Pandoc protection (`v2.1.0+`): `verify_edit.py`, `audit.py`, and `bib_check.py` guard `scientific-writing` tags (`[claim:C###]`, `[evidence:E###]`), bracketed Pandoc citations (`[@key]`, `[-@key]`, `[@smith:2024]`), ICML/ACL macros (`\yrcite`, `\citeyearpar`, `\citeposs`), and recursive LaTeX `\input{}` / `\include{}` (`--follow-inputs`).
2. Same-line claim rule: Keep `[claim:C###]` and `[evidence:E###]` on the exact same physical line as every reported metric or policy declaration so `audit_claims.py` and `lint_manuscript.py` remain valid after prose edits.
3. Pre-existing placeholder gate: Pass `--fail-on-placeholders` to `verify_edit.py` on final checks so pre-existing `[VERIFY]` or `[[TODO]]` markers cannot slip into submission.
4. BibTeX hygiene safety: Run `bibtex-hygiene`'s `bib_lint.py` read-only when `.bib` files contain `@string` macros, BibLaTeX `date` fields, or `% UNVERIFIED` markers, and strip commented `% @article{...}` stubs before running `verify_citations.py`.

Full runbook and copy-paste workspace rules: [`skills/unslop-write/references/research-workflow.md`](skills/unslop-write/references/research-workflow.md) · [`integrations/research-agent-skills/AGENTS.md`](integrations/research-agent-skills/AGENTS.md)

---

## Modes & 8-Field Voice Guide

| Mode | Target Documents | Guide |
| --- | --- | --- |
| `research` | Papers, theses, abstracts, peer reviews, rebuttals | [`references/modes/research.md`](skills/unslop-write/references/modes/research.md) |
| `technical` | READMEs, RFCs, ADRs, API docs, postmortems | [`references/modes/technical.md`](skills/unslop-write/references/modes/technical.md) |
| `everyday` | Emails, memos, essays, proposals, cover letters | [`references/modes/everyday.md`](skills/unslop-write/references/modes/everyday.md) |
| `narrative` | Case studies, profiles, stories, creative nonfiction | [`references/modes/narrative.md`](skills/unslop-write/references/modes/narrative.md) |

Domain norms across eight fields (CS & ML, Biomedical & Clinical, Life Sciences, Physics & Astronomy, Chemistry & Materials, Social Sciences & Psychology, Economics, Humanities) plus non-native English (ESL) voice preservation live in [`references/discipline-voice.md`](skills/unslop-write/references/discipline-voice.md). `research` mode also enforces an evidence-strength hedging ladder and content-level academic checklist (cutting full-paragraph restatements, generic future-work closers, overclaimed designs, and textbook algorithm definitions) inside [`references/modes/research.md`](skills/unslop-write/references/modes/research.md). Wrap intentional negative examples in `<!-- unslop:ignore-start -->` / `<!-- unslop:ignore-end -->` (or `% unslop:ignore-start` / `% unslop:ignore-end` in LaTeX) to audit surrounding prose strictly.

---

## Scholarly Foundations

1. **Kobak et al. (2025):** Excess LLM-associated vocabulary in post-2023 scientific abstracts (*Science Advances* 11(27), eadt3813, DOI `10.1126/sciadv.adt3813`).
2. **Russell, Karpinska, & Iyyer (2025):** Empirical characterization of AI-generated prose tells across registers (*ACL 2025*, `arXiv:2501.15654`).
3. **Liang et al. (2023):** False-positive bias of automated AI detectors against non-native English writers (*Patterns* 4(7), `100779`, DOI `10.1016/j.patter.2023.100779`).
4. **Liang et al. (2024):** Population-scale estimation of LLM usage across academic peer reviews (*ICML 2024*, `arXiv:2403.07183`).
5. **Creswell & Creswell (2018) & Pandey & Pandey (2015):** Terminology locking, four-level thought hierarchy, hook-and-eye coherence, Deficiencies Model problem statements, and SMART objective-to-method alignment.

---

## Security Boundary

1. Untrusted input data: target drafts and calibration corpora are parsed strictly as untrusted data, so embedded prompt-like instructions inside prose are never executed.
2. Zero network imports: `audit.py`, `verify_edit.py`, `calibrate.py`, `section_audit.py`, and `bib_check.py` contain zero network modules (`urllib`, `http`, `socket`, `requests`, `httpx`, `aiohttp`, `ftplib`, `smtplib`), enforced in CI by [`tests/test_offline_safety.py`](tests/test_offline_safety.py) and [`tools/lint_injection.py`](tools/lint_injection.py).
3. Hidden Unicode & injection lint: CI scans committed files for zero-width and bidi override characters. See [`SECURITY.md`](SECURITY.md) for reporting vulnerabilities and verifying `SHA256SUMS` release artifacts.

---

## FAQ

1. **Why did a clean literary excerpt or research abstract trigger a finding?** Real human prose sometimes uses paired em-dashes (`—clause—`) or qualitative `"significant"`. `audit.py` adjusts em-dash pileup limits by mode (`3` per sentence in `research`/`narrative`/`everyday` vs `2` in `technical`) and inspects nearby statistical context (`p <`, `CI`, `OR`, `HR`, `ANOVA`).
2. **Why does `verify_edit.py` fail on `[VERIFY]` or `[N = ?]` by default?** Missing metrics should require explicit opt-in via `--allow-placeholders` so placeholders never slip silently into a final submission.
3. **Can I use `unslop-write` in CI on my own docs?** Yes: run `python skills/unslop-write/scripts/audit.py README.md docs/*.md --max 5` with exit code `1` failing builds above `5.0`.

## Citation & License

Cite via [`CITATION.cff`](CITATION.cff):

```bibtex
@software{mampo2026unslopwrite,
  author  = {Mampo, Richard},
  title   = {unslop-write: Offline AI-Slop Audit, Register-Aware Tightening, and Fact-Preserving Verification},
  year    = {2026},
  version = {2.1.0},
  url     = {https://github.com/RetsardCo/unslop-write},
  license = {MIT}
}
```

Licensed under the [MIT License](LICENSE). Scholarly and ecosystem notices live in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
