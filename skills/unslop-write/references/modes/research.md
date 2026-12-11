# Research Mode Guide

Use `research` mode for journal articles, capstone chapters, theses, abstracts, systematic reviews, and peer-review rebuttals. Recent bibliometric analyses show sharp post-2022 spikes in stylistic excess vocabulary across scientific abstracts (Kobak et al., 2025) and recognizable LLM phrasal cadences that readers associate with unverified drafting (Russell et al., 2026). Clean scholarly prose lets readers check evidence without fighting ornament.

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

- **Abstract:** Compress into four direct beats: problem and gap, design and sample (`N`), primary quantitative result, and bounded implication. Zero framing sentences.
- **Introduction:** Follow the Deficiencies Model and close with explicit research questions or testable hypotheses.
- **Methods:** Write in reproducible chronological order with exact sample sizes, parameters, software versions, and statistical tests.
- **Results:** Lead with primary outcomes and exact metrics (`p`, `CI`, effect sizes, `SD`, `IQR`). Use `significant` or `significantly` only when backed by a statistical test result in the same or adjacent sentence.
- **Discussion:** Answer each research question first, compare results against cited prior work, state study limitations directly, and avoid extrapolated policy claims.

---

## Peer Review and Rebuttal Tone

Answer reviewers directly without flattery or defensiveness. Skip generic praise (`Thank you for this insightful and thought-provoking suggestion`) on every point; thank the reviewers once at the top if appropriate, then reply in a structured sequence:
1. Quote or summarize the reviewer's concern concisely.
2. State the exact edit made, naming section, page, or line (`Section 3.2, lines 142-151`).
3. Give the empirical or methodological rationale if no change was warranted.

---

## Exact Preservation Rules

- **Citations:** Keep `\cite{...}`, `\citep{...}`, `\citet{...}`, `[1]`, `[2-4]`, and `(Author, Year)` keys and spelling exact.
- **Quantitative spans:** Preserve every number, unit, percentage, sample count, `p`-value, confidence interval, and `$...$` / `\[...\]` equation verbatim.
- **Calibrated hedging:** Replace stacked hedges (`may potentially suggest`) with a single accurate hedge (`suggests`, `indicates`, `is consistent with`).
- **Missing data:** Never invent numbers or citations to fill a thin claim; insert `[VERIFY]`, `[N = ?]`, `[X%]`, or `[CITATION NEEDED]`.
