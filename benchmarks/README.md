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

# Trigger routing accuracy (20 core positive + 20 near-miss negative + 22 sub-skill routing prompts)
python evals/run_triggers.py --strict --write-results

# Tier 4: Evaluate 60 section-router and BibTeX check pairs (48 sections + 12 .tex/.bib pairs)
python benchmarks/section_router/run.py --strict --write-results

# Fixture regression suite
python evals/run_eval.py --strict

# Verify SVGs match JSON outputs
python benchmarks/charts.py --check
```

`benchmarks/rewrite_pilot/run.py` is an opt-in scaffold for dual-order blind A/B judging with `claude -p`. It runs in `--dry-run` mode by default and is excluded from CI.

---

## Tier 1: Pre-LLM Corpus Calibration & ESL Parity

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../docs/charts/calibration-editorial-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../docs/charts/calibration-editorial-light.svg">
  <img alt="Tier 1 calibration chart across four modes and ESL proxy splits" src="../docs/charts/calibration-editorial-light.svg">
</picture>

`audit.py` is a deterministic lexical, syntactic, formatting, and rhythm checklist, not an AI detector. A well-calibrated rule set must stay quiet on genuine human writing across genres and linguistic backgrounds.

| Corpus Split | Mode | n | Clean (< 5.0) | Clean Rate | Wilson 95% CI | Mean Slop |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| OpenAlex 2012–2015 (`research_dev`) | `research` | 30 | 27 | 90.0% | `[0.7438, 0.9654]` | 0.95 |
| OpenAlex 2016–2018 (`research_heldout`) | `research` | 100 | 85 | 85.0% | `[0.7672, 0.9069]` | 1.98 |
| Pre-2020 Python PEPs + IETF RFCs | `technical` | 30 | 27 | 90.0% | `[0.7438, 0.9654]` | 3.12 |
| Pre-2022 Python Release Announcements | `everyday` | 30 | 30 | 100.0% | `[0.8865, 1.0000]` | 0.00 |
| Pre-1928 Project Gutenberg Excerpts | `narrative` | 30 | 26 | 86.7% | `[0.7032, 0.9469]` | 1.33 |
| ESL Proxy: Anglophone (`US\|GB\|CA\|AU`) | `research` | 50 | 43 | 86.0% | `[0.7381, 0.9305]` | 2.46 |
| ESL Proxy: Non-Anglophone (`CN\|JP\|KR\|DE\|FR\|BR`) | `research` | 50 | 45 | 90.0% | `[0.7864, 0.9565]` | 1.07 |

### Mode Detection, Sensitivity & Methodological Caveats

1. **Research `detect_mode()` accuracy:** `96/100` (`96.0%`, 95% CI `[0.9016, 0.9843]`) on held-out 2016–2018 plain-text OpenAlex abstracts (`30/30` on `research_dev`).
2. **2024–2025 Excess-Vocab Cohort vs. 2012–2018 Controls (`n=50` vs `n=50`):** Sensitivity `100.0%` (`50/50`, 95% CI `[0.9287, 1.0]`), Specificity `88.0%` (`44/50`, 95% CI `[0.7620, 0.9438]`), AUROC `0.97`. Note: the 2024–2025 cohort was queried for Kobak et al. (2025) excess-vocabulary keywords rather than verified LLM authorship labels.
3. **ESL institutional proxy caveat:** OpenAlex `authorships.institutions.country_code` reflects author institutional location rather than verified native language (L1). On `n=50` per arm, non-Anglophone institutional abstracts passed at `90.0%` versus `86.0%` for Anglophone abstracts (`4.0` percentage points gap favoring non-Anglophone, zero anti-ESL penalty).
4. **Head-to-head vs. `slop_check.py`:** On three targeted regression probes, `audit.py` detected hard-wrapped multi-word slop (`53.00` vs `0.00` missed by `slop_check.py`), detected uniform paragraph lengths (`CV=0.0`, flagged vs `0.00` missed by `slop_check.py`), and stayed silent on a polite everyday email (`0.00` vs `322.6` false positive on `slop_check.py`).

Exact source URLs, DOIs, and fetch timestamps are pinned in [`benchmarks/results/manifest.json`](results/manifest.json).

---

## Tier 2: Edit-Verification Gate (`n=150`)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../docs/charts/verify-editorial-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../docs/charts/verify-editorial-light.svg">
  <img alt="Tier 2 verify-gate catch rates across 14 adversarial classes and clean rewrites" src="../docs/charts/verify-editorial-light.svg">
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
| `.md` | 500 | 538 | 12.54 | 14.85 | 42,913 |
| `.md` | 2,000 | 2,014 | 48.82 | 56.13 | 41,252 |
| `.md` | 10,000 | 10,004 | 499.67 | 549.71 | 20,021 |
| `.tex` | 500 | 501 | 32.30 | 33.99 | 15,510 |
| `.tex` | 2,000 | 2,006 | 122.60 | 133.71 | 16,362 |
| `.tex` | 10,000 | 10,000 | 615.58 | 638.22 | 16,245 |
| `.docx` | 500 | 538 | 27.80 | 31.66 | 19,350 |
| `.docx` | 2,000 | 2,014 | 108.80 | 112.38 | 18,512 |
| `.docx` | 10,000 | 10,004 | 555.65 | 589.31 | 18,004 |

### Trigger Routing (`benchmarks/results/trigger-evals.json`)

All `62` routing prompts (`20` core positive prose-editing requests, `20` near-miss negative coding/BibTeX-sorting/evasion/fabrication prompts, and `22` sub-skill routing prompts covering all `11` skills) pass (`62/62`, `100.0%` overall accuracy, `22/22` sub-skill accuracy, `100.0%` precision, `100.0%` recall, `F1=1.0000`).

---

## Tier 4: Section Router & BibTeX Integrity (`n=60`)

Evaluated offline via [`benchmarks/section_router/run.py`](section_router/run.py) against [`benchmarks/section_router/dataset.json`](section_router/dataset.json) (`48` labeled `.tex`/`.md` manuscript sections spanning all `10` roles and `10` structural/terminology checks + `12` `.tex`/`.bib` bibliography pairs):

| Metric | Sample | Value | Wilson 95% CI | Notes |
| --- | --- | ---: | --- | --- |
| Section Role & Sub-Skill Routing | `n=48` sections | `100.0%` (`48/48`) | `[0.9259, 1.0000]` | Covers all 10 roles (`abstract`..`general`) |
| Section Structural Check Recall | `n=24` positive | `1.0000` (`100.0%`) | `[0.8620, 1.0000]` | All 10 structural & terminology checks |
| Section Structural Check Precision / F1 | `n=48` sections | `1.0000` / `1.0000` | `[0.8620, 1.0000]` | `TP=24, FP=0, TN=24, FN=0` |
| Section Structural Check FAR | `n=24` clean controls | `0.0000` (`0.0%`) | `[0.0000, 0.1380]` | Zero false alarms on clean controls |
| Bibliography Check Accuracy | `n=12` `.tex`/`.bib` pairs | `100.0%` (`12/12`) | `[0.7575, 1.0000]` | Undefined/duplicate/orphan keys, missing fields, bad DOIs |
