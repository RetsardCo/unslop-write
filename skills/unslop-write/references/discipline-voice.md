# Discipline Voice & Non-Native English Preservation

Different fields enforce distinct standards for agency, hedging, and evidence. Apply the matching discipline guide before editing, and protect non-native English writers from synthetic over-smoothing.

---

## Field Conventions

### Computer Science & Engineering
- **Voice:** Active first-person plural (`We evaluate`, `Our scheduler`) is standard in systems, ML, and HCI papers.
- **Opening:** State the problem, threat model or workload, key mechanism, and measured gain in the opening paragraph.
- **Claims:** Tie every performance claim to workload, hardware, baseline, and unit (`18 ms p99`, `1.4x throughput`, `128 MB peak RSS`). Cut empty labels such as `state-of-the-art` unless backed by a cited table.
- **Notation:** Keep symbol names, big-O bounds, hyperparameters, and CLI flags verbatim inside backticks or LaTeX math.

### Biomedical & Clinical Research
- **Voice:** Mix concise active agency for study actions (`We enrolled`, `Linear regression modeled`) with restrained passive voice where clinical instruments or procedures are the grammatical focus.
- **Reporting discipline:** Keep cohort counts (`N`, exclusions, attrition), eligibility windows, primary vs. secondary endpoints, and exact statistical outputs (`OR`, `HR`, `95% CI`, `p`-values) intact.
- **Causal caution:** Distinguish association from causation in observational studies (`was associated with`, not `caused` or `proved`). Reserve `significant` strictly for statistically tested comparisons accompanied by test metrics.
- **Structure:** Follow reporting norms (CONSORT, PRISMA, STROBE) already established in the manuscript without adding speculative clinical advice.

### Social Sciences & Education
- **Voice:** Maintain Creswell's terminology lock across research questions, instruments, and analysis (Creswell & Creswell, 2018).
- **Constructs:** Name latent variables, scales, reliability coefficients (such as Cronbach's alpha), and sampling strategies explicitly.
- **Scope:** Bound claims to the studied population, setting, and timeframe instead of generalizing universally (`among 180 undergraduate engineering students at two public universities`, not `across modern education`).
- **Methods:** Align qualitative, quantitative, or mixed-methods phrasing to the author's design; never rewrite a phenomenological or ethnographic voice into clinical jargon.

### Humanities
- **Voice:** Preserve interpretive nuance, deliberate periodic sentences, and close textual engagement with primary sources.
- **Clarity over ornament:** Cut hollow academic inflation (`liminal tapestry`, `epochal paradigm shift`, `interrogating the multifaceted realm`) while keeping genuine theoretical terms (`historiography`, `hermeneutic`, `epistemic`) when used precisely.
- **Evidence:** Anchor claims to quoted or cited textual evidence, archival dates, and page or folio references without altering citation syntax.

---

## Preserving Non-Native English (ESL) Writers' Voices

Aggressive rewrites often harm multilingual scholars by overwriting clear, direct second-language prose with synthetic American idioms, casual contractions, or decorative clauses. That erases the writer's voice and introduces phrasing patterns that look artificially generated.

Follow five rules when editing ESL drafts:

1. **Fix real mechanical errors first:** Correct article usage (`a`, `an`, `the`), prepositions, subject-verb agreement, pluralization, and tense shifts across Methods vs. Discussion without altering the author's argument.
2. **Strip AI filler, not L2 directness:** Remove Layer 1 buzzwords, Layer 2 throat-clearing (`It is important to note that`), and stacked hedges—especially if an earlier grammar assistant inserted them.
3. **Keep plain formal register:** Do not inject colloquial American idioms (`ballpark`, `deep dive`, `hit the ground running`), rhetorical questions, or contractions into formal scholarly prose.
4. **Respect clear subject-verb-object sentences:** Direct SVO sentences are a strength in international scientific English. Merge or reorder sentences only when consecutive lengths become monotonous (`CV < 0.28`) or pronoun references turn ambiguous.
5. **Preserve deliberate phrasing and terminology:** If a writer uses an accurate technical phrase or regional academic convention (`programme`, `analyse`, `whilst`) consistently, preserve that spelling and register throughout the document.

<!-- unslop:ignore-start -->
**Before (over-smoothed by an earlier LLM):** In today's fast-paced academic realm, this study delves into how ESL students navigate the intricate tapestry of technical writing—and honestly, the results might surprise you.
<!-- unslop:ignore-end -->

**After (clean, direct, faithful to an ESL author's register):** This study examines how 42 graduate engineering students whose first language is not English revise methods sections for publication (`[VERIFY]` sample count).
