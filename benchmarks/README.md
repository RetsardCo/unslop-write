# unslop-write Benchmarks

Reproducible evaluation suite covering pre-LLM false-positive calibration, ESL parity, edit-verification accuracy, throughput, and skill trigger routing. All JSON outputs live in [`benchmarks/results/`](results/) and drive the SVG charts in [`docs/charts/`](../docs/charts/).

## Reproduce Locally

```bash
# Tier 1: Score pinned public pre-LLM and 2024-2025 corpora (uses benchmarks/calibration/corpus.json offline)
python benchmarks/calibration/run.py --write-results

# Re-fetch public corpora from OpenAlex, Python PEPs, IETF RFCs, Python releases, and Project Gutenberg
python benchmarks/calibration/run.py --fetch --write-results

# Tier 2: Evaluate all 150 verify-gate pairs (100 adversarial + 40 clean + 10 out-of-scope probes)
python benchmarks/verify_gate/run.py --strict --write-results

# Tier 3: Measure parser and audit throughput across .md, .tex, and .docx
python benchmarks/perf/run.py

# Trigger routing accuracy (20 positive + 20 near-miss negative prompts)
python evals/run_triggers.py --strict --write-results

# Fixture regression suite
python evals/run_eval.py --strict

# Verify SVGs match JSON outputs
python benchmarks/charts.py --check
```

`benchmarks/rewrite_pilot/run.py` is an opt-in scaffold for dual-order blind A/B judging with `claude -p`. It runs in `--dry-run` mode by default and is excluded from CI.

---

## Tier 1: Pre-LLM Corpus Calibration & ESL Parity

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../docs/charts/calibration-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../docs/charts/calibration-light.svg">
  <img alt="Tier 1 calibration chart across four modes and ESL proxy splits" src="../docs/charts/calibration-light.svg">
</picture>

`audit.py` is a deterministic lexical, syntactic, formatting, and rhythm checklist, not an AI detector. A well-calibrated rule set must stay quiet on genuine human writing across genres and linguistic backgrounds.

| Corpus Split | Mode | n | Clean (< 5.0) | Clean Rate | Wilson 95% CI | Mean Slop |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| OpenAlex 2012–2015 (`research_dev`) | `research` | 30 | 28 | 93.3% | `[0.7868, 0.9815]` | 0.59 |
| OpenAlex 2016–2018 (`research_heldout`) | `research` | 100 | 89 | 89.0% | `[0.8137, 0.9375]` | 1.54 |
| Pre-2020 Python PEPs + IETF RFCs | `technical` | 30 | 29 | 96.7% | `[0.8333, 0.9941]` | 2.22 |
| Pre-2022 Python Release Announcements | `everyday` | 30 | 30 | 100.0% | `[0.8865, 1.0000]` | 0.00 |
| Pre-1928 Project Gutenberg Excerpts | `narrative` | 30 | 27 | 90.0% | `[0.7438, 0.9654]` | 1.05 |
| ESL Proxy: Anglophone (`US\|GB\|CA\|AU`) | `research` | 50 | 44 | 88.0% | `[0.7620, 0.9438]` | 2.13 |
| ESL Proxy: Non-Anglophone (`CN\|JP\|KR\|DE\|FR\|BR`) | `research` | 50 | 47 | 94.0% | `[0.8378, 0.9794]` | 0.65 |

### Mode Detection, Sensitivity & Methodological Caveats

1. **Research `detect_mode()` accuracy:** `96/100` (`96.0%`, 95% CI `[0.9016, 0.9843]`) on held-out 2016–2018 plain-text OpenAlex abstracts (`30/30` on `research_dev`).
2. **2024–2025 Excess-Vocab Cohort vs. 2012–2018 Controls (`n=50` vs `n=50`):** Sensitivity `100.0%` (`50/50`, 95% CI `[0.9287, 1.0]`), Specificity `90.0%` (`45/50`, 95% CI `[0.7864, 0.9565]`), AUROC `0.9752`. Note: the 2024–2025 cohort was queried for Kobak et al. (2025) excess-vocabulary keywords rather than verified LLM authorship labels.
3. **ESL institutional proxy caveat:** OpenAlex `authorships.institutions.country_code` reflects author institutional location rather than verified native language (L1). On `n=50` per arm, non-Anglophone institutional abstracts passed at `94.0%` versus `88.0%` for Anglophone abstracts (`+6.0` percentage points in the non-Anglophone direction, zero anti-ESL penalty).
4. **Head-to-head vs. `slop_check.py`:** On three targeted regression probes, `audit.py` detected hard-wrapped multi-word slop (`53.00` vs `0.00` missed by `slop_check.py`), detected uniform paragraph lengths (`CV=0.0`, flagged vs `0.00` missed by `slop_check.py`), and stayed silent on a polite everyday email (`0.00` vs `322.6` false positive on `slop_check.py`).

Exact source URLs, DOIs, and fetch timestamps are pinned in [`benchmarks/results/manifest.json`](results/manifest.json).

---

## Tier 2: Edit-Verification Gate (`n=150`)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../docs/charts/verify-gate-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../docs/charts/verify-gate-light.svg">
  <img alt="Tier 2 verify-gate catch rates across 14 adversarial classes and clean rewrites" src="../docs/charts/verify-gate-light.svg">
</picture>

The dataset in [`benchmarks/verify_gate/dataset.json`](verify_gate/dataset.json) contains `140` in-scope pairs (`100` adversarial mutations across `14` classes plus `40` clean rewrites across `4` modes) alongside `10` explicitly labeled `out_of_scope_semantic` probes. On the `140` in-scope pairs (`TP=100`, `FP=0`, `TN=40`, `FN=0`), `verify_edit.py` records `100.0%` recall (`1.0000`, `[0.9630, 1.0000]`), `100.0%` precision (`1.0000`, `[0.9630, 1.0000]`), `F1=1.0000`, `100.0%` accuracy (`[0.9733, 1.0000]`), and `0.0%` false alarm rate (`0.0000`, `[0.0000, 0.0876]`). On the `10` out-of-scope semantic probes, it catches `0/10` as expected because `verify_edit.py` inspects citations, numbers, protected spans, and lexical fabrications rather than pure semantic polarity inversions.

| Summary Metric | Value | Wilson 95% CI | Notes |
| --- | ---: | --- | --- |
| Confusion Matrix (`n=140`) | `TP=100, FP=0, TN=40, FN=0` | `—` | 14 adversarial classes + 4 clean modes |
| Recall | `1.0000` (`100.0%`) | `[0.9630, 1.0000]` | All 100 adversarial edits rejected (`exit 1`) |
| Precision | `1.0000` (`100.0%`) | `[0.9630, 1.0000]` | Zero false alarms on 40 clean rewrites |
| F1 / Accuracy | `1.0000` / `1.0000` | `[0.9733, 1.0000]` | `—` |
| False Alarm Rate (FAR) | `0.0000` (`0.0%`) | `[0.0000, 0.0876]` | `—` |
| Out-of-scope semantic probes | `0/10` caught | `—` | Pure polarity flips require human review |

<details>
<summary>Per-class Verify Gate breakdown (14 adversarial classes + 4 clean modes + 10 boundary probes)</summary>

| Class | Group | n | Matched Expected | Rate | Wilson 95% CI |
| --- | --- | ---: | ---: | ---: | --- |
| `author_year` | adversarial | 8 | 8 | 100.0% | `[0.6756, 1.0000]` |
| `biblatex_natbib` | adversarial | 7 | 7 | 100.0% | `[0.6457, 1.0000]` |
| `bibtex_cite` | adversarial | 7 | 7 | 100.0% | `[0.6457, 1.0000]` |
| `duplicate_drop` | adversarial | 7 | 7 | 100.0% | `[0.6457, 1.0000]` |
| `emotion_fabrication` | adversarial | 7 | 7 | 100.0% | `[0.6457, 1.0000]` |
| `entity_acronym_fabrication` | adversarial | 7 | 7 | 100.0% | `[0.6457, 1.0000]` |
| `footnote_bracket` | adversarial | 7 | 7 | 100.0% | `[0.6457, 1.0000]` |
| `latex_percent` | adversarial | 7 | 7 | 100.0% | `[0.6457, 1.0000]` |
| `numeric_range` | adversarial | 7 | 7 | 100.0% | `[0.6457, 1.0000]` |
| `placeholder_or_ratio` | adversarial | 7 | 7 | 100.0% | `[0.6457, 1.0000]` |
| `protected_span_drop` | adversarial | 7 | 7 | 100.0% | `[0.6457, 1.0000]` |
| `signed_sci_unit` | adversarial | 7 | 7 | 100.0% | `[0.6457, 1.0000]` |
| `stat_pvalue_ci` | adversarial | 8 | 8 | 100.0% | `[0.6756, 1.0000]` |
| `temporal_fabrication` | adversarial | 7 | 7 | 100.0% | `[0.6457, 1.0000]` |
| `clean_research` | clean | 10 | 10 | 100.0% | `[0.7225, 1.0000]` |
| `clean_technical` | clean | 10 | 10 | 100.0% | `[0.7225, 1.0000]` |
| `clean_everyday` | clean | 10 | 10 | 100.0% | `[0.7225, 1.0000]` |
| `clean_narrative` | clean | 10 | 10 | 100.0% | `[0.7225, 1.0000]` |
| `out_of_scope_semantic` | boundary probe | 10 | 0 | 0.0% | `—` |

</details>

---

## Tier 3: Offline Throughput & Trigger Routing

### Throughput Microbenchmark (`benchmarks/results/perf.json`)

Measured on Python `3.13.16` (`win32`), `15` timed iterations per cell after `3` warmup passes:

| Format | Target Words | Actual Words | Median (ms) | p95 (ms) | Words/sec |
| --- | ---: | ---: | ---: | ---: | ---: |
| `.md` | 500 | 538 | 11.73 | 12.92 | 45,861 |
| `.md` | 2,000 | 2,014 | 40.79 | 47.06 | 49,372 |
| `.md` | 10,000 | 10,004 | 381.86 | 415.77 | 26,198 |
| `.tex` | 500 | 501 | 23.27 | 26.42 | 21,526 |
| `.tex` | 2,000 | 2,006 | 93.36 | 104.03 | 21,487 |
| `.tex` | 10,000 | 10,000 | 463.16 | 492.14 | 21,591 |
| `.docx` | 500 | 538 | 24.74 | 25.07 | 21,749 |
| `.docx` | 2,000 | 2,014 | 83.70 | 86.48 | 24,062 |
| `.docx` | 10,000 | 10,004 | 410.12 | 428.87 | 24,393 |

### Trigger Routing (`benchmarks/results/trigger-evals.json`)

All `40` routing prompts (`20` positive prose-editing requests and `20` near-miss negative coding, BibTeX-sorting, detector-evasion, or fabrication prompts) pass (`40/40`, `100.0%` accuracy, `100.0%` precision, `100.0%` recall, `F1=1.0000`).
