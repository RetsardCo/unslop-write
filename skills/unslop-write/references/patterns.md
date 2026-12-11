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

<!-- unslop:ignore-start -->
**Before:** In the rapidly evolving landscape of clinical diagnostics, our groundbreaking, meticulous framework delves into an intricate tapestry of biomarkers to seamlessly unlock the potential of early detection and foster robust patient outcomes.
<!-- unslop:ignore-end -->

**After:** Our classifier combines three serum biomarkers to flag stage-I sepsis 6.2 hours earlier than standard triage in a 410-patient retrospective cohort [VERIFY].

---

## Layer 2: Syntactic Frames and Boilerplate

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
Unicode em-dashes (`—`) spike sharply in synthetic prose. Keep em-dash density below `4.0` per 1,000 words in research and technical text (below `6.0` in everyday and narrative writing), and never place two or more em-dashes in a single sentence. Use commas, parentheses, colons, or a second sentence instead. Keep ASCII `--` strictly for CLI flags, YAML separators, or LaTeX ranges (`7.1--11.7`).

### Bold-lead bullet walls and emoji lists
Three or more consecutive `- **Label:** explanation` bullets signal template generation. Convert flat label lists into tight prose paragraphs, numbered steps, or a compact Markdown table when comparing parallel attributes. Strip decorative emojis from prose, documentation, and academic drafts.

### Rule-of-three padding
Cut gratuitous triads (`speed, scale, and reliability`; `clear, concise, and compelling`) down to the one or two concrete attributes backed by evidence.

---

## Layer 4: Discourse and Rhythm

### Monotone sentences and uniform paragraphs
When sentences cluster around the same word count (`CV < 0.28` across 8+ sentences and 200+ words), prose drones. Follow a 26-word evidence sentence with a 7-word conclusion. Similarly, vary paragraph lengths (`CV >= 0.20` across 5+ paragraphs) so single-claim transitions stand apart from multi-sentence analysis.

### Repeated sentence openers
Starting three consecutive sentences, or more than 35% of a passage, with the same word (`The`, `This`, `Additionally`) flattens cadence. Alternate grammatical subjects, causal clauses, and concrete nouns while preserving terminology lock.
