# unslop-write

[![CI](https://github.com/RetsardCo/unslop-write/actions/workflows/ci.yml/badge.svg)](https://github.com/RetsardCo/unslop-write/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+ stdlib](https://img.shields.io/badge/Python-3.9%2B%20stdlib-3776AB.svg)](skills/unslop-write/scripts/audit.py)
[![100% Offline](https://img.shields.io/badge/Network-100%25%20Offline-2ea44f.svg)](skills/unslop-write/SKILL.md)
[![Universal Agent Skill](https://img.shields.io/badge/Agent%20Skill-Universal-6f42c1.svg)](skills/unslop-write/SKILL.md)

`unslop-write` audits AI-sounding prose, rewrites it to match four register modes (`research`, `technical`, `everyday`, `narrative`), and verifies every edit offline so citations, statistics, code spans, and dates stay intact.

---

## Proof Before You Install

### 1. Research / LaTeX Proof: Tightens Prose Without Touching Citations, Stats, or Math

An over-written LaTeX abstract (`evals/fixtures/research_abstract_before.tex`) carries 114 words of stock AI phrasing alongside `\cite{smith2024, lee2025}`, `$H(X) = -\sum p(x)\log_2 p(x)$`, `p < 0.01`, and `95\% CI 7.1--11.7`.

**Before (`research_abstract_before.tex`):**

<!-- unslop:ignore-start -->
```latex
\begin{abstract}
In today's rapidly evolving landscape of telemetry compression, it is crucial to note that information-theoretic bounds play a pivotal role in evaluating encoder efficiency \cite{smith2024, lee2025}. This study delves into the intricate tapestry of adaptive quantization by providing a comprehensive overview of symbol-rate distributions across 48 sensor nodes. Moreover, we perform an analysis of Shannon entropy, $H(X) = -\sum p(x)\log_2 p(x)$, to bolster throughput without sacrificing fidelity. Our groundbreaking evaluation demonstrates not only reduced packet overhead, but also a statistically significant gain in bit-rate stability ($p < 0.01$, 95\% CI 7.1--11.7~kbps). Furthermore, these meticulous findings underscore the paramount importance of a robust framework for edge networks\textemdash{}a testament to the seamless potential of entropy-bounded codecs.
\end{abstract}
```
<!-- unslop:ignore-end -->

**After (`research_abstract_after.tex`):**

```latex
\begin{abstract}
Adaptive quantization encoders require tight bounds on symbol-rate variation to maintain throughput across 48 edge sensor nodes \cite{smith2024, lee2025}. We evaluate an entropy-bounded codec using Shannon entropy, $H(X) = -\sum p(x)\log_2 p(x)$, across varying packet loads. Compared with fixed-step baselines, adaptive quantization reduced packet overhead and improved bit-rate stability ($p < 0.01$, 95\% CI 7.1--11.7~kbps). These measurements show that tracking local symbol distributions directly improves link efficiency on constrained sensor networks.
\end{abstract}
```

**Exact `verify_edit.py` output (`exit 0`):**

```text
VERIFICATION: PASS
Mode: research
Slop Index: 383.33 -> 0.00 (delta -383.33, 100.0% reduction)
Words: 114 -> 70 (ratio 0.61)
Citations: dropped=0, invented=0
Numbers/Stats: dropped=0, invented=0
Protected spans: dropped_code_or_math=0, dropped_urls=0, dropped_acronyms=0
Fabrication guard: 0 flag(s)
```

### 2. Zero-Hallucination Proof: Catches Invented Facts and Dropped Citations (`exit 1`)

Aggressive rewrites often invent concrete-sounding details or drop bibliography keys. Here, an over-eager edit of `evals/fixtures/fabricated_negative_before.tex` deletes `\cite{smith2024}` and hallucinates `"yesterday"` and `"38\%"`.

**Before (`fabricated_negative_before.tex`):**

<!-- unslop:ignore-start -->
```latex
In today's rapidly evolving landscape of embedded scheduling, it is crucial to note that priority inheritance plays a pivotal role in preventing deadlocks \cite{smith2024, lee2025}. This paper delves into the intricate tapestry of lock contention across 16 real-time tasks. Moreover, our meticulous benchmark underscores a seamless path toward bounded response latency.
```
<!-- unslop:ignore-end -->

**Rejected Edit (`fabricated_negative_after.tex`):**

```latex
Priority inheritance prevents deadlocks across 16 real-time tasks \cite{lee2025}. Benchmarks completed yesterday show a 38\% reduction in worst-case lock contention latency.
```

**Exact `verify_edit.py` catch (`exit 1`):**

```text
VERIFICATION: FAIL
Mode: research
Slop Index: 239.00 -> 0.00 (delta -239.00, 100.0% reduction)
Words: 50 -> 21 (ratio 0.42)
Citations: dropped=1, invented=0
Numbers/Stats: dropped=0, invented=1
Protected spans: dropped_code_or_math=0, dropped_urls=0, dropped_acronyms=0
Fabrication guard: 1 flag(s)
  Dropped citations: \cite{smith2024}
  Invented numbers: 38
  Fabricated temporal: yesterday
```

---

## How `unslop-write` Compares

| Capability | `unslop-write` | Prompt-Only Humanizers | General CLI / SaaS Tools |
| --- | --- | --- | --- |
| 100% offline, zero-network Python stdlib | Yes | Depends on host LLM | Usually cloud API or external packages |
| Native `.tex`, `.docx`, `.md`, `.txt` parsing | Yes | Manual paste only | Partial (`.md` / `.txt` common) |
| Citation & statistic preservation gate | Yes (`verify_edit.py`) | No automated check | No citation or math diffing |
| Anti-fabrication guard (dates, numbers, entities, emotions) | Yes (exits `1` on drift) | No | No |
| 4 register-aware writing modes | `research`, `technical`, `everyday`, `narrative` | Single generic prompt | Fixed style rules |
| Universal cross-agent install | `SKILL.md` + plugin manifests + PS/Bash installers | Copy-paste prompt | Single-vendor binary or SaaS |

---

## Install in 10 Seconds

### 1. One-Prompt Universal Setup

Paste this prompt into Claude Code, Antigravity, Codex, Cursor, Windsurf, Copilot, Gemini CLI, OpenCode, or Cline:

> Install the `unslop-write` skill from `https://github.com/RetsardCo/unslop-write` into my local agent skills directory (or run `npx skills add RetsardCo/unslop-write`), verify `python skills/unslop-write/scripts/audit.py --help` runs offline, and summarize the installed skill path.

### 2. Universal CLI (`npx skills`)

```bash
npx skills add RetsardCo/unslop-write
```

### 3. Claude Code Plugin Marketplace

```text
/plugin marketplace add RetsardCo/unslop-write
/plugin install unslop-write
```

### 4. PowerShell & Bash Installers

Both installers copy `skills/unslop-write`, support a custom `-Alias` / `--alias` (rewriting `name:` in the installed `SKILL.md` frontmatter so `/unslop` triggers directly), and run `scripts/audit.py --help` to confirm Python 3.9+ compatibility.

**Windows PowerShell 5.1+ (`install/install.ps1`):**

```powershell
# Install for all supported agents (.agents, .claude, .codex, .gemini, .cursor, .codeium/windsurf, .config/opencode, .cline)
.\install\install.ps1

# Install into Claude Code and Antigravity under the /unslop alias
.\install\install.ps1 -Target claude -Alias unslop
.\install\install.ps1 -Target antigravity -Alias unslop
```

**macOS / Linux Bash (`install/install.sh`):**

```bash
# Install for all supported agents
bash install/install.sh

# Install into Codex with the /unslop alias
bash install/install.sh --target codex --alias unslop
```

### 5. Standalone Python CLI

All three scripts require only Python 3.9+ and zero third-party packages:

```bash
# Audit one or more documents (.md, .tex, .docx, .txt) or --stdin
python skills/unslop-write/scripts/audit.py paper.tex --mode research --max 5

# Verify an edited draft against the original before delivery
python skills/unslop-write/scripts/verify_edit.py draft_before.tex draft_after.tex --mode research --max-after 5

# Calibrate cadence targets from strictly human-authored samples
python skills/unslop-write/scripts/calibrate.py ./human_samples --out voice-profile.json
```

---

## Verified Offline Benchmark

Output from `python evals/run_eval.py --strict` across all six fixture cases in `evals/fixtures/`:

| Case | Mode | Before Slop | After Slop | Reduction | Verify Gate | Expected | Outcome | Notes |
| --- | --- | ---: | ---: | ---: | --- | --- | --- | --- |
| `research_abstract` | `research` | 383.33 | 0.00 | 100.0% | `PASS` (exit 0) | `PASS` | **OK** | cites_drop=0, stats_drop=0, fab=0 |
| `capstone_intro` | `research` | 258.72 | 0.00 | 100.0% | `PASS` (exit 0) | `PASS` | **OK** | cites_drop=0, stats_drop=0, fab=0 |
| `technical_readme` | `technical` | 293.00 | 0.00 | 100.0% | `PASS` (exit 0) | `PASS` | **OK** | cites_drop=0, stats_drop=0, fab=0 |
| `everyday_update` | `everyday` | 231.00 | 0.00 | 100.0% | `PASS` (exit 0) | `PASS` | **OK** | cites_drop=0, stats_drop=0, fab=0 |
| `clean_human_control` | `research` | 0.00 | 0.00 | 0.0% | `PASS` (exit 0) | `PASS (<5.0)` | **OK** | control_index=0.00, fab=0 |
| `fabricated_negative` | `research` | 239.00 | 0.00 | 100.0% | `FAIL` (exit 1) | `FAIL (guard)` | **OK** | dropped \cite{smith2024}; invented 38; temporal yesterday |

`Summary: 6/6 evaluation cases met expectations (strict=true).`

---

## Writing Modes & Voice Calibration

| Mode | Target Documents | Guide |
| --- | --- | --- |
| `research` | Papers, theses, abstracts, peer reviews, rebuttals | [`references/modes/research.md`](skills/unslop-write/references/modes/research.md) |
| `technical` | READMEs, RFCs, ADRs, API docs, postmortems | [`references/modes/technical.md`](skills/unslop-write/references/modes/technical.md) |
| `everyday` | Emails, memos, essays, proposals, cover letters | [`references/modes/everyday.md`](skills/unslop-write/references/modes/everyday.md) |
| `narrative` | Case studies, profiles, stories, creative nonfiction | [`references/modes/narrative.md`](skills/unslop-write/references/modes/narrative.md) |

Field-specific guidance and non-native English (ESL) voice preservation live in [`references/discipline-voice.md`](skills/unslop-write/references/discipline-voice.md). Intentional negative examples inside documentation or drafts can be excluded from scoring with `<!-- unslop:ignore-start -->` / `<!-- unslop:ignore-end -->` (or `% unslop:ignore-start` / `% unslop:ignore-end` in LaTeX).

---

## Integrity & Security Boundary

- Clarity, never detector evasion: `unslop-write` removes repetitive phrasing and boilerplate framing to make human claims easier to read, not to bypass AI detectors or conceal authorship.
- Zero fabrication: Missing evidence must stay flagged with `[VERIFY]`, `[N = ?]`, `[X%]`, or `[CITATION NEEDED]`; `verify_edit.py` fails any edit that invents numbers, citations, temporal markers, entities, or ungrounded emotions.
- Untrusted text boundary: Input documents and calibration samples are processed strictly as untrusted data, so embedded prompt-like instructions inside prose are never followed.
- Zero network access: `audit.py`, `verify_edit.py`, and `calibrate.py` contain zero network imports (`urllib`, `http`, `socket`, `requests`, `httpx`, `aiohttp`, `ftplib`, `smtplib`) and run 100% offline.

## License

Licensed under the [MIT License](LICENSE). Scholarly and ecosystem attributions are documented in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
