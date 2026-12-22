# SD-NN · <Question> — reference-solution outline (six-chapter, C4-first format)

Format: derivation-first · Target level: staff (manager layer as one recap row) · Target length: __ min (60–120 typical, hard
limit 300) · Words: __ (~8,000–15,000 typical)
Worked example: `solutions/SD-39-ride-matching/video/OUTLINE.md`. Format: `.claude/skills/reference-solution/GUIDELINES.md` (§3.3–§3.5, §4.2).

## Thesis and hook

- **Thesis** (one sentence, key-line voice):
- **Hook** (why it is harder than it looks, as one picture):

## Scale line (GUIDELINES §3.1)

Volume per month: · Total over the retention period: · Peak and its cause:
(every number below names which of these it starts from)

## 1 · Prompt, clarifying Q&A and C4 context

- **Before you watch** (GUIDELINES §3.7): assumed · explained here (the leaned-on concept, its primer slides, its `theory/` chapter):
- **What this question grades** (weak · strong): Requirements · Correctness · Trade-offs · Depth · Operations
- **Clarifying questions** (4–6) and the interviewer's answers, each with what it moves in the design:
- **FR1 …** :
- **NFRs** with numbers (initial targets):
- **Properties** — safety `S1-<slug>` …, liveness `L1-<slug>` …:
- **IN / OUT** of scope:
- **C4 context (L1)**: actors and external systems; which boundaries are `[HTTPS]`, which `[Event]` / `[Batch]`:
- **Background primer** (2–4 slides, only if a number, the data model or V1 leans on a domain concept): concept · pictures · vocabulary · sources:
- **The core is N things**:

## 2 · Back-of-the-envelope — the causal chain (GUIDELINES §3.3)

Spec 3.1: **one or two deciding numbers** (the ones that draw the line against chapter 5's simpler design), each a `derive()`
slide (givens with sources, 2–5 numbered LaTeX equations) then `estimate(..., deciding=True)`; **every other number one row of
`brief()`** (contention when the crux is a race and the derived latency budget among them). `Used in` names later anchors:
V<n>, C<n> (challenge), R<n> (runner-up), ch<n>.

| Deciding ref | Givens (symbol · value · source) | Equations (LaTeX) | Result → what it decides |
|---|---|---|---|

| Ref | Number | From (scale line) | Arithmetic | Threshold (labelled) | Naive design and how it breaks | Forces | Used in |
|---|---|---|---|---|---|---|---|

Budget bar (latency or freshness): each stage justified by subtraction from the NFR, and the spare named.
Brief table (the compact form the recap sheet reuses): number · arithmetic · decision · used in.

## 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5)

### 3.1 Journeys → API (one journey per core FR)

| Journey (FR) | Actor steps (what is known at each) | Endpoint and why (NFR or number) | Fields, each with its tag | Cut aloud |
|---|---|---|---|---|

| Field | Needed by (FR / property / consumer) | Introduced in (3.1 / challenge n, NEW) |
|---|---|---|

Closing slide: the table of all interfaces.

### 3.2 Entities and names

Conceptual (Chen): entities (identity only) · relationships with cardinality · which cardinality is the protected property:
Naming and boundaries (one slide per non-obvious split: hot vs cold, mutable vs static, contended vs not, owner, store):

### 3.3 Physical model, column group by column group

Stages (`ERD(stages=…)`): `3a 3b … C1 C2 …`

| Step | Slide / figure | Adds (≤ 3 columns or one table) | Because (use case, transition, idempotency rule, failure) |
|---|---|---|---|

Lifecycle (state machine) with only what the FRs need; one `States(stages=…)` when later stages add states (each addition a
delta, the final machine in the recap):

## 4 · The design, driven by challenges

**V1** (the C4 container view, technologies on the boxes): the boxes, and why this is the simplest correct design:
Happy-path flow on V1 (numbered arrows):
Technology cards shown with V1 (from `stack.json`):

### Challenges

Each: the interviewer's question · the case (trace) · the break (container view or component zoom, `views.json` key) · the options
matrix (where the choice is made) · the runner-ups (below) · the mechanism (property protected → how → rules out → costs) · the
fix one level down (what is written, what it covers and does not, why this tool and not the one under it) · the ERD delta and API
delta it needs · the Rejected line · the version it produces (V2, V3 … or "zoom only") · the push and the second fix · "if asked,
I'd say" · the bridge to the next. Mark the crux (and whether it is a race).

#### Challenge 1 · <title>
#### Challenge 2 · <title>
#### Challenge 3 · <title>
#### Challenge 4 · <title>   (optional: spec 3.1 has 3–4 on a mature V1)
#### Challenge 6 · How would you know it is broken?   (observability, always last)

### Runner-ups (GUIDELINES §4.2: the crux, and any contested pick; ≤ 2 per challenge, ≤ 4 in all)

| Id | Challenge | Rival | Whiteboard view (`from` + `runner_up`) | How it works (`how_seq`) | Where it breaks (`breaks_seq`) | Number (`number_ref`) | The pick keeps / adds |
|---|---|---|---|---|---|---|---|

## 5 · When you don't need all this

The simpler design (its own view, ALTERNATE) · what it gives up · the crossover number from chapter 2:

## 6 · Recap

Final view badges (alias → mechanism) · the mistakes table · follow-up questions with where each is answered · the close:

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported (master, `video: false`) | — | — |
| v1, flow-v1, v2 … | containers | hide / new / flow / breaks | ch4 |
| comp-<container> | exported (grid, grouped steps) | — | ch4, the first time a challenge enters it |
| <zoom keys> | comp-<container> | keep + breaks / fix (rest dimmed) | ch4, via zoom() |
| recap | containers | badges | ch6 |
| alt | exported | alternate | ch5 |
| ru-<name> | exported (or a filter of the master) | runner_up | ch4, the crux challenge |

## Canon check

| Point the standard treatments make | Covered where (slide) / dismissed why |
|---|---|

## Budget

Guidance, not caps: never cut a derivation step to save minutes.

| Chapter | Minutes | Words | Logical slides |
|---|---|---|---|
| 1 · Prompt + context | 6–8 | | |
| 2 · Estimates | 10–14 | | |
| 3 · API + data (3.1 · 3.2 · 3.3) | 20–28 | | |
| 4 · Design + challenges (incl. runner-ups) | 40–65 | | |
| 5 · Alternate | 3–5 | | |
| 6 · Recap | 5–7 | | |
