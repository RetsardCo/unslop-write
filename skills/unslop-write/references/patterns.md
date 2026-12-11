# Four-Layer Slop Pattern Taxonomy

Use this reference alongside `scripts/audit.py` and the active mode guide. Every negative "Before" example below is wrapped in `unslop:ignore` markers so auditors score only the live guidance.

---

## Layer 1: Lexical Stock Vocabulary

Large language models over-index on ornamental verbs, vague abstract nouns, and empty hype adjectives (Kobak et al., 2025, DOI `10.1126/sciadv.adt3813`; Russell, Karpinska, & Iyyer, 2025, `arXiv:2501.15654`). Replace these tokens with the concrete verb, object, or measurement they mask.

| Flagged pattern | Typical replacement |
| --- | --- |
| `delve`, `delve into` | `examine`, `test`, `trace`, `measure` |
| `tapestry`, `intricate tapestry` | `mix`, `structure`, `interaction`, or cut |
| `pivotal`, `paramount`, `testament to` | `central`, `required`, `evidence of` |
| `realm`, `landscape`, `ever-evolving` | specific domain (`clinical NLP`, `compiler passes`) |
| `plethora`, `myriad` | exact count or `dozens of`, `several` |
| `beacon`, `embark on a journey` | state the project, model, or first step directly |
| `meticulous`, `meticulously` | state the actual verification or protocol |
| `underscore(s|d)` | `shows`, `confirms`, `leaves open` |
| `foster(s|ing)`, `harness(ing)`, `bolster(s|ing)` | `supports`, `uses`, `increases` |
| `groundbreaking`, `game-changing`, `cutting-edge` | name the benchmark delta or new capability |
| `seamless`, `seamlessly` | `automated`, `single-step`, or state latency |
| `comprehensive overview` | `summary`, `survey of N studies` |
| `paradigm shift`, `unlock the potential` | describe the changed mechanism or constraint |
| unqualified `robust framework` | name the estimator, tolerance, or software module |
| `sheds light on`, `paves the way for` | `shows that`, `explains why`, or state what changed |
| `showcase`, `boast`, `garner` | `show`, `have`, `receive` |
| `wide/broad/diverse range/variety/array of` | name the items or give the exact count |
| `remarkably`, `incredibly`, `truly`, `undeniably` | cut or state the measured effect (`research`, `technical`, `everyday`) |
| repeated `novel` (`> 1` in `research`) | use `novel` at most once; state what changed |

<!-- unslop:ignore-start -->
**Before:** In the rapidly evolving landscape of clinical diagnostics, our groundbreaking, meticulous framework delves into an intricate tapestry of biomarkers to seamlessly unlock the potential of early detection and foster robust patient outcomes.
<!-- unslop:ignore-end -->

**After:** Our classifier combines three serum biomarkers to flag stage-I sepsis 6.2 hours earlier than standard triage in a 410-patient retrospective cohort [VERIFY].

---

## Layer 2: Syntactic Frames and Boilerplate

### Zero-tolerance assistant chat residue
Never leave conversational model residue in edited prose. Phrases such as `As an AI language model`, `Here is a revised version`, `Certainly!`, `Great question`, `I apologize`, or knowledge-cutoff disclaimers carry a flat `+10.0` penalty per hit in `audit.py` so even a single leaked phrase in a long manuscript fails `--max 5`.

<!-- unslop:ignore-start -->
**Before:** Certainly! Here is a revised version of your abstract. As an AI language model, I cannot verify citations as of my last knowledge cutoff.
<!-- unslop:ignore-end -->

**After:** Delete the assistant wrapper completely and output only the verified draft.

### Wordy connectors and colon teasers
Replace padded prepositional phrases (`in order to` -> `to`; `due to the fact that` / `in light of the fact that` -> `because`). Avoid repeating colon teasers (`The result:`, `The takeaway:`, `The catch:`, `The reality:`) across two or more sentences; write direct declarative sentences instead.

<!-- unslop:ignore-start -->
**Before:** The catch: latency rose due to the fact that retries ran in order to recover. The reality: queues saturated.
<!-- unslop:ignore-end -->

**After:** Latency rose because retries ran without jitter and saturated the queues.

### Throat-clearing openers and closers
Delete frames such as `It is important to note that`, `It is crucial to remember that`, `It is worth noting that`, `In today's fast-paced world`, and `In conclusion, it is clear that`. Start with the subject and claim.

<!-- unslop:ignore-start -->
**Before:** It is important to note that caching reduces tail latency. In conclusion, it is clear that local indexes matter.
<!-- unslop:ignore-end -->

**After:** Caching reduces p99 latency from 140 ms to 22 ms [VERIFY]. Local indexes carry most of that gain.

### Contrastive crutches
AI drafts overuse balanced negations (`not only X, but also Y`, `not just X, but Y`, `It's not about X—it's about Y`). State what the subject actually does or causes.

<!-- unslop:ignore-start -->
**Before:** Memory safety is not just a compiler feature, it is a reliability guarantee. It's not about syntax—it's about eliminating entire bug classes.
<!-- unslop:ignore-end -->

**After:** Borrow checking eliminates use-after-free bugs at compile time rather than leaving them to runtime tests.

### Stacked hedges
One calibrated hedge signals precision; stacking two or three (`may potentially`, `might possibly`, `could arguably`, `appears to possibly`, `tends to somewhat`) sounds evasive. Keep at most one hedge matched to the evidence.

<!-- unslop:ignore-start -->
**Before:** Elevated cortisol levels may potentially suggest that sleep fragmentation could arguably impair recall.
<!-- unslop:ignore-end -->

**After:** Elevated cortisol levels suggest that sleep fragmentation impairs recall (`p = 0.02`, [VERIFY]).

### Formulaic signposts, run-ups, and mic-drop closers
Cut mechanical paragraph starters (`Moreover,`, `Furthermore,`, `Additionally,`), staged run-ups (`Here's the thing:`, `The reality is`, `Let's break this down`), and dramatic fragments (`Let that sink in.`, `Full stop.`, `And that changes everything.`). Connect sentences through shared concepts instead.

<!-- unslop:ignore-start -->
**Before:** Here's the thing: retries amplify outages. Moreover, unjittered backoff synchronizes client traffic. Let that sink in.
<!-- unslop:ignore-end -->

**After:** Retries amplify outages when clients reconnect together. Adding randomized backoff spreads that load across the recovery window.

### Nominalizations and `"the-of"` chains
Convert heavy noun phrases (`perform an analysis of`, `conduct an investigation into`, `provide a description of`, `make a determination of`, `plays a pivotal role in`) and long prepositional chains (`the evaluation of the quality of the output of`) into direct active verbs (Creswell & Creswell, 2018).

<!-- unslop:ignore-start -->
**Before:** We conducted an investigation into the role of the normalization of the gradients of the encoder.
<!-- unslop:ignore-end -->

**After:** We investigated how gradient normalization affects the encoder.

---

## Layer 3: Formatting Tells

### Em-dash pileups
Unicode em-dashes (`—`), LaTeX `\textemdash`, and prose `---` spike in synthetic prose. Keep density below `4.0` per 1,000 words in `research` and `technical` text (below `6.0` in `everyday` and `narrative`). One paired parenthetical em-dash is allowed in `narrative` and `everyday` (`>= 3` dashes per sentence flagged, `>= 2` in `technical`, `>= 3` in `research`). Keep ASCII `--` strictly for CLI flags, YAML separators, or LaTeX numeric ranges (`7.1--11.7`).

### Bold-lead bullet walls and emoji lists
Three or more consecutive `- **Label:** explanation` bullets signal template generation. Convert flat label lists into tight prose paragraphs, numbered steps, or a compact Markdown table when comparing parallel attributes. Strip decorative emojis from prose, documentation, and academic drafts.

### Rule-of-three padding
Cut gratuitous triads (`speed, scale, and reliability`; `clear, concise, and compelling`) down to the one or two concrete attributes backed by evidence.

---

## Layer 4: Discourse and Rhythm

### Monotone sentences and uniform paragraphs
When sentences cluster around the same word count (`CV < 0.25` across 10+ sentences and 250+ words), prose drones. Follow a 26-word evidence sentence with a 7-word conclusion. Similarly, vary prose paragraph lengths (`CV >= 0.18` across 5+ non-list paragraphs `>= 20` words) so single-claim transitions stand apart from multi-sentence analysis.

### Repeated sentence openers and transition overuse
Starting three consecutive sentences, or at least 30% of sentences (`>= 10` sentences / `>= 250` words), with the same non-article bigram flattens cadence. Opening more than 20% of sentences with transition adverbs (`Moreover`, `Furthermore`, `Additionally`, `Consequently`, `Therefore`, `Notably`) also triggers `transition-overuse`; alternate syntactic subjects and link ideas through shared nouns instead.
