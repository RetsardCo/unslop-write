# Technical Mode Guide

Use `technical` mode for READMEs, RFCs, Architecture Decision Records (ADRs), API references, postmortems, runbooks, and changelogs. Engineers read documentation to decide whether a tool fits, run it, or debug a failure. Every sentence should shorten the path to working code or a verified operational decision.

---

## Core Principles

### 1. Lead with mechanism
Open with what the software or system does, what inputs it takes, what outputs it produces, and its operating boundary. Delete scene-setting openers (`In today's fast-paced distributed ecosystem...`).

<!-- unslop:ignore-start -->
**Before:** In today's rapidly evolving cloud-native landscape, `logpipe` provides a seamless, cutting-edge framework designed to unlock the potential of structured log ingestion across microservices.
<!-- unslop:ignore-end -->

**After:** `logpipe` tails JSONL files from local disks, filters records by schema version, and writes Parquet batches to S3 every 30 seconds [VERIFY].

### 2. Show concrete commands and observed outputs
Replace adjectives (`fast`, `easy`, `scalable`) with runnable commands, flags, exit codes, and measured latencies or throughput tied to hardware and workload. Never fabricate benchmark figures; if a timing or limit is missing, mark `[VERIFY]`.

### 3. Eliminate hype and bullet walls
Cut marketing words (`blazingly fast`, `production-grade`, `enterprise-ready`, `robust`, `seamless`). When a README stacks three or more `- **Feature:** vague claim` bullets, collapse them into a concise mechanism paragraph or a structured flag/option table.

---

## Document-Type Rules

| Document type | Required structure | What to cut |
| --- | --- | --- |
| **README** | 1-sentence mechanism, install command, minimal runnable example, CLI flags or API table, limits and license | Philosophy preambles, emoji feature grids, roadmap hype |
| **RFC / ADR** | Context and constraints, proposed decision, rejected alternatives, trade-offs and failure modes | Consensus theater (`This empowers teams to...`) |
| **API Reference** | Exact signature, parameter types and defaults, return schema, error codes, rate/idempotency rules | Restating the function name in prose (`getUser gets a user`) |
| **Postmortem** | UTC timeline, root cause, contributing factors, measured blast radius, corrective actions with owners | Blame language and vague pledges (`We will strive to do better`) |
| **Changelog** | Group under `Breaking`, `Added`, `Fixed`, `Removed`; name affected symbols, flags, or issue IDs | Cheerleading release summaries (`Exciting new enhancements!`) |

---

## Strict Preservation Rules

- **Identifiers and syntax:** Never alter backticked symbols, CLI flags (`--max-after 5`), environment variable names, file paths, HTTP status codes, version numbers, or fenced code blocks.
- **Dash discipline:** Keep ASCII `--` in CLI flags, YAML frontmatter, and code examples untouched. Avoid Unicode em-dashes (`—`) in technical prose (`<= 4.0` per 1,000 words); use colons, parentheses, or separate sentences instead.
- **Errors and caveats:** Preserve every warning, prerequisite, minimum runtime version, and known limitation verbatim.
