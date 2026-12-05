# SD-101 · Universal reporting: permission-aware dashboards over a work graph — reference-solution outline (six-chapter, C4-first format)

Format: derivation-first · Target level: staff (manager layer as one recap row and one follow-up) · Target length: 80–95 min
(60–120 typical) · Words: ~10,500 · 6 challenges. Slides and narration: `src/*.py`; C4: `../workspace.dsl` + `../views.json`;
technologies: `../stack.json`. Source of the brief: an author-supplied blueprint, used as suggestions only; company-specific team
names and offices are generalised ("two squads in two time zones"). Re-cut 2026-12-04 from the 2026-11-28 cut (69 min).

## Thesis and hook

- **Thesis** (key line): *A chart is a query, not a document. Compile one declarative spec inside the viewer's permissions,
  against a copy of the work graph built for scanning, and cache the answer per visibility, never per chart.*
- **Hook** (figure `tension`): one shared dashboard URL, two VPs, two different correct numbers (214 and 200 overdue tasks):
  the 14 belong to a private project only one of them is in.

## Scale line (GUIDELINES §3.1)

Volume per month: **3 B task changes** and **1.3 B chart loads** · Total: **5 B tasks** in the work graph, **2 years** of
history charted · Peak and its cause: **4,000 chart loads/s on Monday at 9 a.m.** (8 × the average, weekly reviews in two
regions), and **one organisation with 40 M tasks and 400 k projects** whose executive dashboard spans all of it.

## 1 · Prompt, clarifying Q&A and C4 context

- **Before you watch**: assumed — C4, SQL `GROUP BY` and joins, Kafka topics and consumers, a cache key, back-of-the-envelope ·
  explained here — **change capture into a columnar copy** (the binlog, the connector, before and after images, why a column
  store scans 20–50 × fewer bytes): three primer slides at the end of chapter 1; `theory/06-messaging-and-streams.md` (CDC) and
  `theory/03-partitioning-and-storage.md` (columnar warehouses).
- **Graded** (weak · strong): requirements (who views what, how fresh, how private) · correctness (scope inside the query, a
  task counted once, the drill-down equals the bar) · trade-offs (freshness tiers, what is cached and by what key) · depth
  (scope predicate, cache key, intervals, epochs) · operations (leak canaries, CDC lag, cost guards).
- **Clarifying** (5): viewers and sizes (exec over 40 M tasks vs PM over ≤ 5 k → two latency tiers) · freshness (5 s project,
  15 s org-wide labelled → push, not poll) · privacy (private projects and teams; counts and labels are data; zero leakage →
  the crux) · history (burn-up, "as of" over 2 years → intervals) · who else (other product teams embed charts; an assistant
  later → one spec, one engine).
- **FR1** build charts and dashboards · **FR2** view, inside the viewer's permissions · **FR3** drill down to the exact tasks ·
  **FR4** history charts · **FR5** embed: other teams render widgets from the same spec.
- **NFRs** (initial targets): 4,000 loads/s peak · p95 800 ms project, 2.5 s org-wide · fresh 5 s project, 15 s org-wide ·
  99.9 % reads, and reporting never slows task editing · zero leakage.
- **Properties**: `S1-no-hidden-counts` · `S2-chart-equals-list` · `L1-fresh-in-seconds` · `L2-fast-first-paint`.
- **IN / OUT**: in — charts, dashboards, drill-down, history, embedding, the assistant's path to a spec. Out — task editing,
  defining the permission model, scheduled exports, the LLM itself.
- **C4 context (L1)**: viewer → system `[HTTPS]` · product surfaces → system `[HTTPS]` · system → permission service `[gRPC]`
  · work graph → system `[CDC events]` (async, drawn as an event boundary).
- **Background primer** (3 slides, `Background · change capture n of 3`): row vs column scan (figure `primer-columnar`), the
  capture pipeline with before/after images (figure `primer-cdc`), vocabulary with *where used*. Sources named aloud: the
  Debezium documentation, the ClickHouse documentation.
- **The core is three things**: a spec compiled by one engine; a scan-shaped copy fed by change capture; the viewer's scope
  inside every query and every cache key.

## 2 · Back-of-the-envelope — the causal chain (GUIDELINES §3.3)

| Ref | Number | From (scale line) | Arithmetic | Threshold (labelled) | Naive design and how it breaks | Forces | Used in |
|---|---|---|---|---|---|---|---|
| E-reads | 4,000 scans/s vs 5 k writes/s | volume | 1.3 B ÷ 2.6 M s ≈ 500/s × 8 = 4,000/s; 3 B ÷ 2.6 M ≈ 1,150/s × 4 ≈ 5 k/s | one MySQL shard: sized for its edits; a 1 M-row `GROUP BY` ≈ 1 s of a core on a row store (illustrative) | `GROUP BY` on the OLTP or its replicas: reporting competes with editing; a 40 M-row chart holds a core for 40 s | a separate scan-shaped copy fed by change capture; 5 k/s is one CDC pipeline (does not cross) | V1, ch5 |
| E-bigorg | 240 MB, 0.4 s a chart | peak org | 40 M × 3 cols × 2 B ≈ 240 MB ≈ 0.4 s of a 16-core node | p95 2.5 s org-wide | compute every load: 10 % of the peak = 400/s × 0.4 s = 160 nodes busy | share results; the big org on its own shards; a cost guard | C2 |
| E-scope | 480 KB vs 3 KB | peak org | 60 k of 400 k projects × 8 B = 480 KB; × 4,000/s ≈ 1.9 GB/s | a query text of a few KB parses in well under 1 ms (illustrative) | pass the visible-ID list (R1): 480 KB in every statement and every key | compile: org-visible ∨ ~40 teams ∨ ~300 private IDs ∨ assignee: ~3 KB | R1, C1 |
| E-sharing | 2,000 viewers, ~20 scopes | peak | 2,000 × 8 charts = 16,000 queries × 0.4 s = 6,400 node-s/min ≈ 107 nodes | one dashboard must not need 100 nodes | key by chart (leaks) or by user (2,000 ×) | key by scope fingerprint: 8 × 20 = 160 computations, 100 × fewer | R2, C2 |
| E-homing | 1.3 homes a task | total | 5 B tasks → 6.5 B memberships; sum of project counts ≈ 30 % high | S2: the bar equals its list, exactly | sum per-project counts into a portfolio | a task stored once; distinct count over a membership semi-join | C3 |
| E-history | 3.7 T vs 72 B rows | total, 2 years | 5 B × 730 days = 3.7 T; 3 B × 24 months = 72 B × 40 B ≈ 2.9 TB | current state ≈ 0.8 TB compressed: history may cost a few × that, not 50 × | a snapshot of every task every day | validity intervals closed by each change | ch3, C3 |
| E-budget | 5 s, stage by stage | NFR | 5 − 0.6 (binlog, CDC) − 1.2 (Kafka, batch) − 0.5 (insert visible) = 2.7 s left | `L1-fresh-in-seconds`: 5 s project | poll every 5 s: the poll alone spends the budget | push a signal, refetch with `min_epoch`: 1.1 s; 1.6 s spare | C4 |

Budget bar: binlog + CDC 0.6 · Kafka + ingester batch 1.2 · insert visible 0.5 · signal + refetch 1.1 · spare 1.6 (of 5 s).
Summary table: the seven rows plus writes 5 k/s (one pipeline) and current state ≈ 0.8 TB (size is not the problem).

## 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5)

### 3.1 Journeys → API (one journey per core FR)

| Journey (FR) | Actor steps (what is known at each) | Endpoint and why | Fields, each with its tag | Cut aloud |
|---|---|---|---|---|
| FR2 view (`j-view`) | dashboard knows the viewer (token) and its chart specs; the API resolves scope; the copy answers | `POST /v1/charts:query`, sync 200: p95 0.8 s fits a request; per chart, so the frame paints first (L2) | Authorization (FR2, S1) · spec entity, filter, group_by, metric (FR2) · 200 + ETag (L2) · rows (FR2) · as_of (L1) | chart type and colours (the client's), user_id in the body, SQL |
| FR4 history (`j-history`) | the same spec plus a time axis | same endpoint: a burn-up is a chart | range from, step (FR4) | snapshot date list |
| FR3 drill (`j-drill`) | a click knows the chart and the bucket | `POST /v1/charts:drill`: the same spec + bucket | spec, bucket (FR3) · tasks, next (FR3) | a raw task ID list from the client |
| FR1 save (`j-save`) | the editor knows the dashboard and its version | `PUT /v1/dashboards/{id}`, `If-Match` | If-Match (FR1) · charts, layout (FR1) · 200 + ETag (FR1) | owner, theme |
| FR5 embed (`j-embed`) | another team's widget knows the viewer and an entity | `GET /v1/catalog` then the same query | entity (FR5) · fields id/name/type (FR5, S1) · metrics (FR5) | display names as keys |

| Field | Needed by | Introduced in |
|---|---|---|
| Authorization, spec.*, rows | FR2, S1 | 3.1 |
| ETag | L2 | 3.1 |
| as_of | L1 | 3.1 |
| range.from, range.step | FR4 | 3.1 |
| spec, bucket, tasks, next (drill) | FR3 | 3.1 |
| If-Match, charts, layout | FR1 | 3.1 |
| fields, metrics (catalog) | FR5, S1 | 3.1 |
| stale_s | L1 | challenge 2, NEW |
| drill (token) on query; drill on drill | S2 | challenge 3, NEW |
| min_epoch | L1 | challenge 4, NEW |
| POST /v1/assistant:chart question, spec, chips | FR2, S1 | challenge 5, NEW |

Closing slide: the table of all interfaces.

### 3.2 Entities and names

Conceptual (Chen, `erd-concept`): TASK, PROJECT, VIEWER · TASK **IN** PROJECT (N:M) · PROJECT **VISIBLE TO** VIEWER (N:M, via
org, team or membership). Protected cardinality: **a task in many projects is counted once** (S2).
Naming (`3.2 · naming and boundaries`): "task" is three things — the work-graph object (OLTP, owned by the work graph, not ours),
the `task` row in our copy (latest version wins), and `task_interval` (history, append-only); and `membership`, not
`project_id`, because N:M.

### 3.3 Physical model, column group by column group

Stages (`ERD(stages=…)`): `3a 3b 3c C1 C2 C4`

| Step | Slide / figure | Adds | Because |
|---|---|---|---|
| 3a | `erd-3a` | task (org_id, task_gid) · completed, due_on, assignee_id · version | identity sorted by org; the FR2 filters; a replayed change rewrites, never duplicates |
| 3b | `erd-3b` | membership (org_id, project_gid, task_gid) · project (visibility, team_gid) · field_value (field_id, value) | N:M homes; the scope tests visibility; custom fields by ID |
| 3c | `erd-3c` | task_interval (valid_from, valid_to, completed) | FR4 and E-history |
| C1 | `erd-c1` | viewer_scope (viewer_id, scope_version, fingerprint) — in memory | the push: revocation while open |
| C2 | `erd-c2` | chart_result (key, rows, computed_at) — in Redis | the scope-keyed cache |
| C4 | `erd-c4` | project.epoch | the epoch a refetch waits for |

Lifecycle (`state-task-v1`): Incomplete → Completed (complete) → Incomplete (reopen); any → Deleted. Overdue is computed at
query time from `due_on < today`, never stored. The cached result's lifecycle (`state-result`) arrives in challenge 2.

## 4 · The design, driven by challenges

**V1** (`v1`): work graph → change log (Debezium, Kafka) → ingester (Flink) → analytics store (ClickHouse); query service (Go)
→ permission service, analytics store; viewers and product surfaces → query service. Flow `flow-v1`. Tech cards: change log,
analytics store.

### Challenges

| # | Challenge | Case (sequence) | Break | Options → runner-ups → mechanism | Fix (view) | ERD / API delta | Version | Push → second fix |
|:-:|---|---|---|---|---|---|---|---|
| 1 | Same dashboard, two VPs (**crux**, not a race) | `seq-c1-leak` | `scope-break` (comp-query, shown whole first) | matrix (5) → R1 visible-ID list, R2 row-level security → M1 scope compiled into the WHERE | `scope-fix`, `seq-query`; tech: query service | — / — (push: `erd-c1` viewer_scope) | zoom | access revoked while open → scope versions, `seq-revoke`, `revoke-fix` |
| 2 | Monday 9 a.m. | `seq-c2-herd` | `v1-break` | options (4 keys) → M2 cache keyed by scope fingerprint | `v2`, `key-fix`, `guard-fix`, `state-result`; tech: cache | `erd-c2` chart_result / `stale_s` | **V2** | the big org changes every second → coarse epochs, stale-while-revalidate |
| 3 | One task, three projects | `seq-c3-homes` | `homing-break` (comp-query: the compiler sums cached project results) | M3 distinct over a semi-join; one predicate for bar and list | `homing-fix`, pseudocode | — / `drill` token | zoom | "open on 1 October?" → comp-ingest whole, `hist-fix` |
| 4 | I moved it; the chart didn't | `seq-c4-stale` | `fresh-break` (comp-ingest) | M4 epochs pushed, clients refetch; read-your-writes | `v3`, `seq-live`; tech: live hub | `erd-c4` project.epoch / `min_epoch` | **V3** | 3,000 dashboards refetch at once → coalesce, jitter, single-flight |
| 5 | Ask it in English (curveball) | `seq-c5-sql` | `v3` | M5 the model emits a spec, never SQL | `v4`, `seq-agent`, `agent-fix`; tech: assistant | — / `POST /v1/assistant:chart` | **V4** | prompt injection in a task name → no authority |
| 6 | How would you know it leaked? | trace (days of one service: no exchange) | — | leak canaries, shadow re-check, CDC lag, invariant tests | `canary-fix`, symptom pairs | — | zoom | the canary itself wrong → inside canaries, silence pages |

### Runner-ups (GUIDELINES §4.2: the crux, and any contested pick; ≤ 2 per challenge, ≤ 4 in all)

| Id | Challenge | Rival | Whiteboard view | How it works (`how_seq`) | Where it breaks (`breaks_seq`) | Number | The pick keeps / adds |
|---|---|---|---|---|---|---|---|
| R1 | 1 | Pass the visible project IDs | `ru-inlist` (containers, V1's hide, runner_up api + olap) | `seq-ru1-how`: permission service lists 60 k IDs; `IN (…)` in every statement | `seq-ru1-breaks`: 480 KB × 4,000/s; a new list per membership change; assigned tasks in private projects missed | E-scope | keeps: the filter inside the query, before aggregation · adds: compiled to ~3 KB from teams and memberships |
| R2 | 1 | Row-level security in the store | `ru-rls` (containers, V1's hide, runner_up olap + acl) | `seq-ru2-how`: a role per viewer; policies synced; the store filters | `seq-ru2-breaks`: correct, but the scope is hidden in the session: no fingerprint, 2,000 computations; 2 M roles; sync lag | E-sharing | keeps: enforcement below aggregation · adds: an explicit predicate with a fingerprint, one compiler |

## 5 · When you don't need all this

One read replica of the transactional database, the same compiler and scope predicate in plain SQL, per-project caching
(`alt`, ALTERNATE). Gives up: org-wide charts at scale, history, isolation from task editing. Crossover (E-reads): below
~200 k tasks in the largest organisation and ~100 chart loads/s; we are at 40 M and 4,000.

## 6 · Recap

Badges: query service "M1 scope in WHERE", cache "M2 scope-keyed", analytics store "M3 distinct, intervals", live hub "M4
epochs", assistant "M5 spec, not SQL". recap-query, recap-ingest. The whole physical ERD once (`erd-physical`). Stack. Mistakes
(6). Follow-ups: data residency, a new entity from another team, mobile offline, a 40 M-task export, the two-team split. Close.

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported master | — | — |
| v1, flow-v1, v1-break, v2, v3, v4 | containers | hide / new / flow / breaks | ch4 |
| ru-inlist, ru-rls | containers | V1's hide + runner_up | ch4.1 |
| comp-query | exported | grouped steps | ch4.1 |
| scope-break, scope-fix, revoke-fix, key-fix, guard-fix, homing-break, homing-fix, agent-fix, canary-fix | comp-query | keep + breaks / fix | ch4.1–4.6 |
| comp-ingest | exported | grouped steps | ch4.3 push |
| hist-fix, fresh-break | comp-ingest | keep + breaks / fix | ch4.3, 4.4 |
| recap, recap-query, recap-ingest | containers / comp-* | badges | ch6 |
| alt | exported | alternate | ch5 |

## Canon check

| Point the standard treatments make | Covered where / dismissed why |
|---|---|
| Separate OLTP from analytics (CDC → OLAP) | primer, E-reads, V1, tech cards change log + analytics store |
| Permission-aware aggregation, no leak through cache | challenge 1 (crux, R1, R2), challenge 2 cache key |
| Multi-tenant isolation, noisy neighbours | challenge 2: cost guard, per-org caps, separate pools |
| Declarative chart spec / semantic layer, platform for other teams | 3.1 (query, catalog), FR5, challenge 5, follow-up (registry) |
| Multi-homing / double counting | E-homing, 3.2 cardinality, challenge 3 |
| Drill-down consistency | 3.1 drill, challenge 3 (one predicate, drill token) |
| Custom fields schema | 3.3 `field_value` by field ID |
| Historical / burn-up | E-history, 3.3 `task_interval`, challenge 3 push |
| Real-time reactivity vs thundering herd | E-budget, challenge 4 |
| Mobile/offline, progressive loading | 3.1 (per-chart query, ETag), follow-ups |
| Data residency / regional cells | follow-up, dismissed from the main design aloud |
| NL → chart via the spec, never SQL | challenge 5 |
| SLOs and leak tests | challenge 6 |

## Budget

| Chapter | Minutes | Words | Logical slides |
|---|---|---|---|
| 1 · Prompt + context (incl. primer) | 10 | 1,200 | 17 |
| 2 · Estimates | 11 | 1,300 | 10 |
| 3 · API + data (3.1 · 3.2 · 3.3) | 18 | 2,100 | 22 |
| 4 · Design + challenges (incl. runner-ups) | 46 | 5,400 | 85 |
| 5 · Alternate | 2 | 220 | 3 |
| 6 · Recap | 5 | 600 | 9 |
