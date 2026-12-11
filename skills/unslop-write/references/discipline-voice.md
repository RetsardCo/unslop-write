# Discipline Voice & Non-Native English Preservation

Different scholarly fields enforce distinct standards for voice, causal claims, and statistical uncertainty. Apply the matching field guide below, and protect non-native English writers from synthetic over-smoothing.

---

## Eight Scholarly Field Conventions

### 1. Computer Science & Machine Learning
Active first-person plural (`We evaluate`, `Our scheduler`) is standard across systems, ML, security, and HCI venues. Open paragraph one with the problem, threat model or workload, mechanism, and measured gain. Tie every benchmark claim to dataset, hardware, baseline, and unit (`18 ms p99`, `1.4x throughput`, `128 MB peak RSS`), avoiding unbacked labels such as `state-of-the-art` without a comparison table. Keep symbol names, big-O bounds, and CLI flags verbatim inside backticks or LaTeX math.

### 2. Biomedical & Clinical Research
Mix concise active agency for study actions (`We enrolled`, `Cox regression modeled`) with restrained passive voice where clinical procedures are the grammatical focus. Keep cohort counts (`N`, exclusions, attrition), eligibility windows, primary vs. secondary endpoints, and exact estimates (`OR`, `HR`, `aOR`, `95% CI`, `p`-values) intact. Distinguish association from causation in observational cohorts (`was associated with`, not `caused`), reserve `significant` for tested comparisons backed by statistical context, and preserve established CONSORT, PRISMA, or STROBE structure.

### 3. Life Sciences
Use either active or restrained passive voice while keeping organism names and assay conditions exact. Preserve Latin binomials, gene and protein capitalization rules, replicate counts (`n` biological vs. technical), fold-changes, and error definitions (`SD`, `SEM`, `IQR`). Replace teleological metaphors (`evolution designed`, `cells strive to`) with mechanistic selection or regulatory descriptions (`selected for`, `upregulates`).

### 4. Physics & Astronomy
Active plural (`We measure`, `We derive`) works cleanly across theoretical and experimental manuscripts. Preserve SI or CGS units, spectral bands, coordinate epochs (`J2000`), and separate statistical vs. systematic uncertainties (`1.42 +/- 0.03 (stat) +/- 0.05 (syst)`). Keep exact significant figures and scientific notation (`1.2e-4`) unaltered.

### 5. Chemistry & Materials Science
Methods sections prioritize unambiguous reproducibility: exact reagent grades, molarity, temperature, atmosphere, reaction duration, and yield percentages. Keep IUPAC nomenclature, crystal planes, spectroscopic peaks, and instrument bounds (`NMR`, `XRD`, `SEM`, `XPS`) verbatim. Report stability, selectivity, and cycle life with explicit test conditions rather than broad claims (`remarkable stability`).

### 6. Social Sciences & Psychology
Maintain Creswell's terminology lock across research questions, constructs, and analytical models (Creswell & Creswell, 2018). Name latent variables, psychometric reliability metrics (Cronbach's alpha, ICC), and sampling frames explicitly. Bound inferences to the studied population, site, and timeframe (`among 180 undergraduates at two public universities`), and preserve qualitative or mixed-methods framing without overwriting phenomenological prose into clinical jargon.

### 7. Economics
Direct active voice (`We estimate`, `Identification relies on`) is standard in empirical and theoretical economics. State the identification strategy explicitly (`RCT`, `DiD`, `IV`, `RDD`) and separate causal estimates from descriptive correlations (`reduced-form`, `correlates with`). Keep clustered standard errors, fixed effects, and first-stage `F`-statistics intact without calling specifications `robust` gratuitously.

### 8. Humanities
Preserve interpretive nuance, deliberate periodic sentences, and close engagement with primary sources. Cut hollow academic inflation (`liminal tapestry`, `epochal paradigm shift`, `interrogating the multifaceted realm`) while keeping precise theoretical terms (`historiography`, `hermeneutic`, `epistemic`). Anchor claims to quoted textual passages, archival dates, and page or folio citations without altering citation syntax.

---

## Preserving Non-Native English (ESL) Writers' Voices

Empirical audits demonstrate that automated AI-text detectors disproportionately misclassify non-native English writing as AI-generated (Liang et al., 2023, *Patterns* 4(7), `100779`, DOI `10.1016/j.patter.2023.100779`), and subsequent large-scale corpus studies document surging LLM lexical shifts across academic venues (Liang et al., 2024, *ICML 2024*, `arXiv:2403.07183`; Kobak et al., 2025, DOI `10.1126/sciadv.adt3813`). Naive "humanizers" worsen this problem by replacing clear, direct second-language prose with synthetic American idioms, casual contractions, or decorative clauses that obscure the author's voice.

Follow five rules when editing ESL drafts:

1. **Fix real mechanical errors first:** Correct article usage (`a`, `an`, `the`), prepositions, subject-verb agreement, and tense shifts across Methods vs. Discussion without altering the author's argument.
2. **Strip AI filler, not L2 directness:** Remove Layer 1 stock words, Layer 2 throat-clearing, and stacked hedges, especially if an earlier grammar assistant inserted them.
3. **Keep plain formal register:** Do not inject colloquial American idioms (`ballpark`, `deep dive`) or casual contractions into formal scholarly prose.
4. **Respect clear subject-verb-object sentences:** Direct SVO sentences are a strength in international scientific English. Merge or reorder sentences only when consecutive lengths become monotonous (`CV < 0.25`) or pronoun references turn ambiguous.
5. **Preserve deliberate phrasing and regional spelling:** If a writer uses an accurate technical phrase or consistent British/Commonwealth spelling (`programme`, `analyse`, `whilst`), preserve that convention throughout the manuscript.

<!-- unslop:ignore-start -->
**Before (over-smoothed by an earlier LLM):** In today's fast-paced academic realm, this study delves into how ESL students navigate the intricate tapestry of technical writing—and honestly, the results might surprise you.
<!-- unslop:ignore-end -->

**After (clean, direct, faithful to an ESL author's register):** This study examines how 42 graduate engineering students whose first language is not English revise methods sections for publication (`[VERIFY]` sample count).
