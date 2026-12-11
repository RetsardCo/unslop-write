# Research Mode Guide

Use `research` mode for journal articles, capstone chapters, theses, abstracts, systematic reviews, and peer-review rebuttals. Recent bibliometric analyses show sharp post-2022 spikes in stylistic excess vocabulary across scientific abstracts (Kobak et al., 2025, *Science Advances* 11(27), eadt3813, DOI `10.1126/sciadv.adt3813`; Liang et al., 2024, *ICML 2024*, `arXiv:2403.07183`) and recognizable LLM phrasal cadences that readers associate with unverified drafting (Russell, Karpinska, & Iyyer, 2025, *ACL 2025*, `arXiv:2501.15654`). Clean scholarly prose lets readers check evidence without fighting ornament.

---

## Core Structural Principles

### 1. Terminology lock (Creswell & Creswell, 2018)
Choose one exact label for each construct, variable, intervention, and participant group, then use that same term from the title and research questions through Methods, tables, and Discussion. Do not rotate synonyms (`students` -> `learners` -> `participants` -> `subjects`) for stylistic variety; synonym drift forces readers to guess whether two terms mean the same variable.

### 2. Four-level thought hierarchy and hook-and-eye coherence (Creswell & Creswell, 2018)
Organize paragraphs along four descending levels:
1. Broad problem or topic frame
2. Core claim or analytical theme
3. Specific empirical evidence or method detail
4. Concrete metric, example, or test statistic

Connect consecutive sentences with hook-and-eye linking: end sentence `n` on the concept that opens sentence `n + 1`. Shared terminology carries flow across sentences so you can delete mechanical signposts (`Moreover,`, `Furthermore,`, `Additionally,`).

### 3. Active voice and trimming `"the-of"` chains (Creswell & Creswell, 2018)
Prefer active subjects when researchers or algorithms perform actions (`We stratified the cohort`, `The encoder projects tokens`). Use passive voice only when the object or protocol step is the true topic. Collapse stacked prepositional chains (`the evaluation of the reliability of the scores of the rubric` -> `evaluating rubric score reliability`).

### 4. Deficiencies Model for problem statements (Creswell & Creswell, 2018)
Build introductions around five concrete moves rather than sweeping historical warmups:
1. **Research problem:** State the concrete gap in knowledge or practice, backed by data or citations.
2. **Prior work:** Group studies that examined related facets.
3. **Specific deficiency:** Name what prior designs omitted, confounded, or left unmeasured.
4. **Audience significance:** State which researchers, practitioners, or policymakers gain actionable evidence from resolving that gap.
5. **Purpose statement:** Specify the research design, central constructs or variables, population/site, and analytical goal.

### 5. Methodology, SMART alignment, and honest limitations (Pandey & Pandey, 2015)
Every objective must map cleanly to a method, instrument, and analytical output (`Objective -> Construct/Variable -> Instrument -> Test`). Write objectives so they are Specific, Measurable, Achievable, Relevant, and bounded in scope.

State sampling frames, inclusion criteria, instrument reliability, and threats to validity plainly (Pandey & Pandey, 2015). Never mask narrow sample bounds or missing controls behind hollow assurances (`a robust, comprehensive methodology`).

---

## Thematic Literature Synthesis

Avoid serial "Author A did X. Author B did Y." summaries. Group prior studies by mechanism, methodological choice, or conflicting empirical finding:

<!-- unslop:ignore-start -->
**Before:** Smith (2021) studied retrieval latency in clinical QA. Furthermore, Lee (2022) investigated retrieval latency using dense vectors. Additionally, Patel (2023) conducted an analysis of latency with hybrid indexing.
<!-- unslop:ignore-end -->

**After:** Dense-vector retrievers cut clinical QA recall errors relative to BM25 alone (Smith, 2021; Lee, 2022), though hybrid indexing adds a 14 ms reranking cost on long-context queries (Patel, 2023) [VERIFY].

---

## IMRaD Section Rules

| Section | Focus | Constraints |
| --- | --- | --- |
| Abstract | Problem and gap, design and sample (`N`), primary result, bounded implication | Zero framing or warmup sentences |
| Introduction | Deficiencies Model leading to explicit research questions or hypotheses | One construct term locked throughout |
| Methods | Reproducible chronological order with sample sizes, parameters, and tests | Honest sampling and validity limits |
| Results | Primary outcomes with exact `p`, `CI`, effect sizes, `SD`, and `IQR` | Use `significant` only with statistical test context |
| Discussion | Answer research questions first, compare prior work, state limitations | Avoid extrapolated policy claims |

---

## Peer Review and Rebuttal Tone

Answer reviewers directly without flattery or defensiveness. Skip generic praise (`Thank you for this insightful and thought-provoking suggestion`) on every point; thank the reviewers once at the top if appropriate, then reply in a structured sequence:
1. Quote or summarize the reviewer's concern concisely.
2. State the exact edit made, naming section, page, or line (`Section 3.2, lines 142-151`).
3. Give the empirical or methodological rationale if no change was warranted.

---

## Exact Preservation Rules

1. Keep `\cite{...}`, `\citep{...}`, `\citet{...}`, `\parencite{...}`, `[1]`, `[2-4]`, and `(Author, Year)` keys and spelling exact.
2. Preserve every number, unit, percentage, sample count, `p`-value, confidence interval, and `$...$` / `\[...\]` equation verbatim (including trailing significant figures).
3. Replace stacked hedges (`may potentially suggest`) with a single accurate hedge calibrated to the study design below.
4. Never invent numbers or citations to fill a thin claim; insert `[VERIFY]`, `[N = ?]`, `[X%]`, or `[CITATION NEEDED]` and verify with `--allow-placeholders`.

---

## Evidence-Strength Hedging Ladder

Match causal and hedging verbs strictly to the underlying study design:

| Study design / evidence strength | Permitted phrasing | Avoid |
| --- | --- | --- |
| Replicated causal / meta-analyzed RCT | `causes`, `reduces by X%` | Unbounded universal claims (`always prevents`) |
| Single RCT / quasi-experiment | `indicates`, `reduced ... in this cohort` | Overgeneralizing beyond eligibility bounds |
| Observational / correlational | `was associated with`, `correlates with` | Causal verbs (`causes`, `drives`, `proves`) |
| Exploratory / small-N / underpowered | `is consistent with`, `may reflect` | Stacked hedges (`may potentially suggest`) |
| Mechanistic hypothesis | `one plausible mechanism is` | Treating untested pathways as established |

---

## Content-Level Academic Slop Checklist

1. **Full-paragraph field restatements:** Cut sweeping opening paragraphs ("AI has transformed every sector...") before stating the problem; open directly on the unresolved gap.
2. **Generic future-work closers:** Replace empty endings ("future studies should explore larger datasets") with the specific unresolved failure mode, subgroup, or parameter bound.
3. **Claims outrunning design:** Flag verbs such as `demonstrates` or `proves` when the underlying evidence is correlational, retrospective, or `N = 1`.
4. **Textbook padding in Methods or Discussion:** Delete generic textbook definitions of standard algorithms or statistical tests (`logistic regression`, `ANOVA`, `k-means`); cite the canonical method and state your exact configuration instead.
