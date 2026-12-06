# SD-21 · Data warehouse / batch analytics platform — reference-solution outline (six-chapter, C4-first format)

Format: derivation-first (issue #18, GUIDELINES 2026-12-01) · Target level: staff (manager layer as one challenge push and one
follow-up) · Target 80–100 min (60–120 typical, hard limit 300) · ~10,000–11,000 words · 5 challenges, 2 runner-ups on the crux.
The slides and narration are `src/*.py`; the C4 views are `../workspace.dsl` + `../views.json`; the technologies `../stack.json`.
Every number below is illustrative.

## Thesis and hook

- **Thesis** (key line): *Land everything once, immutable and partitioned; build every table as a reproducible function of the
  layer below; and publish a table only as an atomic, audited snapshot, because a wrong number on time is worse than a right
  number late. The 8 a.m. deadline is then a critical path you manage, and cost is a pruning rule you enforce.*
- **Hook** (figure `tension`): three things that look like one "nightly ETL": a scheduling problem (a deadline over a DAG of
  ~2,000 tables), a correctness problem (100 sources that change without warning), and a cost problem (one careless query can
  cost more than weeks of the pipeline).

## Scale line (GUIDELINES §3.1)

Volume per month: **100 source services sending 50 TB a day** (uncompressed, as the sources emit it), about 1.5 PB a month ·
Total over the retention period: **13 months kept, ~5 PB stored** as compressed columnar files, all layers · Peak and its cause:
**the night**: every source closes its day at 00:00 UTC and ~40 tier-1 tables must be published for that day by **08:00 UTC**;
then **500 analysts, 10,000 queries a day**, about 3 × the average in 09:00–11:00 when the fresh day lands.

## 1 · Prompt, clarifying Q&A and C4 context

- **Before you watch** (GUIDELINES §3.7): assumed: C4, SQL, Kafka topics and consumers, a DAG scheduler such as Airflow, object
  storage, envelope arithmetic · explained here: **columnar files and partitions** (row groups, min/max statistics, pruning,
  why file size matters), in three primer slides at the end of chapter 1; the table snapshot format is taught inside challenge 1,
  where it is first needed; theory chapter `theory/16-columnar-storage-and-table-formats.md`.
- **What this question grades** (weak · strong):
  - **Requirements**: "move data nightly" · asks which tables the deadline covers and whether late or wrong is worse.
  - **Estimates**: no numbers · 50 TB/day → 580 MB/s → CDC, not a nightly dump; 5 PB → object storage; a 2 PB scan vs a day of pipeline.
  - **Correctness**: jobs overwrite final tables · immutable raw, reproducible layers, atomic audited publish.
  - **Depth**: "use Airflow" · data-aware DAG, pinned input snapshots, branch → audit → fast-forward, schema contracts.
  - **Operations**: alerts at 08:01 · projected-finish paging at 05:30, freshness labels, per-team cost attribution.
- **Clarifying questions** (6):
  1. *What does "by 8 a.m." cover?* ~40 tier-1 tables (finance, exec) complete for yesterday by 08:00 UTC; ~2,000 others by noon; a handful hourly. → tiers; a critical path only for tier 1.
  2. *Which is worse, late or wrong?* Wrong: finance once restated a quarter after a silent pipeline bug. → `S2-no-unaudited-publish`; late-but-right.
  3. *How does data leave the sources?* ~70 relational databases whose replication log we may read; ~30 services emit events to Kafka; schemas change weekly, without warning. → CDC, contracts (challenge 2).
  4. *Build or buy one managed warehouse?* One cloud; leadership wants an open table format on object storage so ML teams read the same tables from Spark and 5 PB is not locked in one vendor. → lakehouse, separate engines; chapter 5 names the buy option at lower scale.
  5. *What do analysts run?* 500 analysts, 10,000 queries a day, most seconds over recent days, a few an hour over a year; cost per team is a board question. → storage/compute split, pruning, attribution (challenge 4).
  6. *How far back must we rebuild?* Any day in 13 months: finance restates a month when a bug is found. → raw kept 13 months, immutable; backfill first-class (challenge 3).
- **FR1** Land: capture every change from the 100 sources into immutable raw storage, within an hour · **FR2** Build: build the
  cleaned and modelled tables for each day (some each hour), each from the layer below, in dependency order, including any past
  day again · **FR3** Publish: make a day of a table visible only as a whole, with its freshness readable by every consumer ·
  **FR4** Query: let 500 analysts run SQL over published tables, seconds to an hour, with cost attributed per team.
- **NFRs** (initial targets): tier-1 published by 08:00 UTC on ≥ 99 % of days (≤ 3 misses a year), the rest by 12:00 · 0 wrong
  tier-1 numbers published (a failed blocking check makes a table late, not wrong) · raw landed ≤ 1 h after the source change, p99 ·
  13 months kept, any day rebuildable from raw · p95 ≤ 30 s for a query over 90 days of one mart · 100 % of query spend attributed
  to a team.
- **Properties**: `S1-no-partial-reads` · `S2-no-unaudited-publish` · `S3-raw-is-immutable` · `L1-tier1-by-8am` · `L2-late-is-announced`.
- **IN / OUT of scope**: IN: CDC and event landing, raw → clean → mart layers on object storage, the table format and catalog, the
  orchestrator and backfill, quality gates, schema contracts, the analyst query engine and its cost controls, freshness and SLA
  monitoring. OUT: sub-minute streaming analytics (SD-03), the BI tool itself, an ML feature store, reverse ETL, a discovery UI. Said
  aloud: deleting one person's rows from immutable raw (privacy erasure) is a real requirement → follow-up 2.
- **C4 context (L1)**: Analyst → Analytics platform (`[JDBC]`) · BI dashboards → Analytics platform (`[JDBC]`, sync) · Analytics
  platform → Source services (`[CDC, Kafka]`, asynchronous change capture).
- **Background primer: columnar files and partitions** (3 slides; sources: the Apache Parquet documentation, the Dremel paper,
  2010): rows vs columns, three columns of a hundred read, compression of like values · a file: row groups with min/max per
  column, so a filter skips row groups; a table as directories per day, so a date filter skips days · the vocabulary table
  (column chunk, row group, statistics, partition, pruning, file size) with where each is used.
- **The core is three things**: immutable, partitioned raw landed continuously; every table a reproducible, per-day function of
  its inputs, run by a data-aware DAG; and publish as an atomic, audited snapshot swap that readers either see whole or not at all.

## 2 · Back-of-the-envelope — the causal chain (GUIDELINES §3.3)

Seven numbers, each in four beats, then the budget bar and one summary table.

| Ref | Number | From | Arithmetic | Threshold (labelled) | Naive design and how it breaks | Forces | Used in |
|---|---|---|---|---|---|---|---|
| E-land | 580 MB/s average | 50 TB/day | 50 TB ÷ 86,400 s; a 2 h nightly dump = 7 GB/s | a production replica spares ~50–100 MB/s of extraction (illustrative) | nightly full extract: 70 MB/s per source on average, the biggest ~700 MB/s, re-reading unchanged rows inside the window | read each database's change log continuously (CDC), events from their topics, land hourly; the night only transforms | V1, C2 |
| E-store | ~5 PB | 50 TB/day, 13 months | ÷ 6 compression = 8.3 TB/day × 395 = 3.3 PB raw, + ~1.7 PB clean, marts, old snapshots | object storage ~$21/TB-month → ~$105 k; 3 × replicated local SSD ~$1.5 M; one database node ~50 TB | one warehouse cluster with local disks: ~100 nodes for disk alone, paid 24/7, shared by builds and analysts | one durable copy on object storage, columnar; compute separate and elastic | V1, C4, ch5 |
| E-compute | ~7,000 core-hours/day | 50 TB/day | × 5 passes = 250 TB processed ÷ ~10 MB/s per core ≈ 25 M core-s; tier-1 path ≈ 40 % = 2,800 core-h | the critical path must fit 3 h (E-budget) → ~950 cores at night | one shared cluster: the 09:00 analyst peak lands on top of a late build; a noon backfill starves analysts | separate pools on the same storage: night build (~1,000 cores), analysts, backfill last | V1, C3 |
| E-budget | critical path ≤ 3 h | 00:00 → 08:00 | 8 h − 1 h land and settle − 0.5 h audit and publish = 6.5 h; one full retry must fit: 2 × CP ≤ 6.5 h | `L1-tier1-by-8am` at 99 % (≤ 3 misses a year) | a 6 h critical path fits exactly once; one retry ends at ~13:00 | CP ≤ 3 h, 0.5 h spare; tier-1 first; projected-finish alerts | C1, C3, C5 |
| E-change | ~1.5 bad inputs a week | 100 sources, weekly changes | ~2 schema changes a week, ~1 in 4 breaking, + ~1 volume anomaly a week ≈ 75 a year | `S2-no-unaudited-publish` allows 0 for tier 1 | publish on success: a job succeeds on bad input; ~75 wrong tables a year reach dashboards first | audit before publish; contracts at ingest, at change time | R1, C2 |
| E-files | ~1.15 M files a day | 50 TB/day, hourly landing | ~8,000 topic partitions × 144 ten-minute flushes; 8.3 TB ÷ 1.15 M ≈ 7 MB each; one big table, 90 days ≈ 6.5 M files | Parquet scans well at 128 MB–1 GB; a LIST returns 1,000 keys | the engine lists directories and opens every footer: minutes of planning before the first byte | compaction to ~512 MB; table metadata with per-file stats instead of listing | C1, C4 |
| E-scan | $10,000 or 9 h for one query | 10,000 queries/day; the largest fact ~2 PB | pruned: 7 days × 1 country ≈ 50 GB; unpruned 2 PB × $5/TB; or 2 PB ÷ 60 GB/s (600 cores) ≈ 9 h | the whole nightly build ≈ 7,000 core-h × $0.08 ≈ $560 a day | no guard: one careless query = ~18 days of pipeline, or every analyst blocked for 9 h | required partition filters, plan-time scan estimate and cap, pools and attribution per team | C4 |

Budget bar (`budget.svg`): land and settle 1 h + critical path 3 h + one retry 3 h + audit and publish 0.5 h = 7.5 h; **0.5 h spare**.

## 3 · API contracts and the data model, derived

### 3.1 Journeys → API (one journey per core FR; every field tagged, untagged fields cut aloud)

| Journey | Sequence | Endpoint and why | Fields (tag) | Cut aloud |
|---|---|---|---|---|
| FR1 land | `j-land` | the change event on a Kafka topic per source table: 580 MB/s of changes cannot be pulled; the log pushes them | `source`, `table` (FR1) · `op`, `pk` (FR2) · `lsn` (S3) · `ts_ms` (FR2) · `after` (FR1) | `before` image, PII flags; `schema_version` arrives in C2 |
| FR2 build | `j-build` | a dataset spec in git (YAML): ~2,000 tables are declared, reviewed and planned, not hand-scheduled | `dataset`, `inputs` (FR2) · `partition` (FR2, S3) · `tier`, `deadline` (L1) | `schedule: cron` (runs when inputs are ready); `checks` arrive in C1, `owner` in C5 |
| FR3 publish | `j-status` | `GET /v1/tables/{name}/status`: 40 dashboards ask "is today ready?" before they read | `as_of` (FR3) · `published_at` (L1) · `state` (bi) | row counts (inside the checks); `snapshot_id` arrives in C1 |
| FR4 query | `j-query` | `POST /v1/statement` (Trino protocol): SQL is the contract analysts already speak | `X-Trino-User` (FR4) · the SQL with a `dt` filter (FR4) · `processedBytes` (FR4) | result caching hints; `X-Trino-Client-Tags: team=…` arrives in C4 |

| Field | Needed by | Introduced in |
|---|---|---|
| `lsn` | `S3-raw-is-immutable` (replay gives the same table) | 3.1 |
| `partition: dt` | FR2, `S3` (one day is the unit of rebuild) | 3.1 |
| `checks` (dataset spec) | `S2-no-unaudited-publish` | Challenge 1 (NEW) |
| `snapshot_id` (status) | `S1-no-partial-reads` | Challenge 1 (NEW) |
| `schema_version` (change event) | `S2` (contract check at ingest) | Challenge 2 (NEW) |
| `X-Trino-Client-Tags: team=` | FR4 (attribution) | Challenge 4 (NEW) |
| `owner` (dataset spec) | `L2-late-is-announced` | Challenge 5 (NEW) |

### 3.2 Entities and names

Conceptual (`erd-concept`, Chen): SOURCE —FEEDS (1:N)— DATASET —BUILT BY (1:N)— RUN, and DATASET —DEPENDS ON (M:N)— DATASET.
The note: per dataset and day, exactly ONE run's output is what readers see; that cardinality is `S1-no-partial-reads`.
Naming slide: a "table" is three things: the **spec** (declared in git: inputs, tier, deadline), the **data** (immutable files, many
versions), the **pointer** (which version readers see: the only mutable cell). Second naming slide: the three layers and why each is
its own name: raw (as the source said it, never rewritten), clean (typed, deduplicated, current state), mart (modelled for a
question, tier-1 lives here).

### 3.3 Physical model, column group by column group (`erdsvg` stages `3a 3b C1 C2 C3 C5`, `since=` per column)

| Step | Slide / figure | Adds | Because |
|---|---|---|---|
| 1 | 3.3 specs (`erd-3a`) | `source(source_id PK, kind, owner_team)` | FR1: who sends what |
| 2 | | `dataset(dataset_id PK, layer, partition_key)` + `source_id FK` | FR2: the spec; raw datasets have a source |
| 3 | | `dataset.tier, deadline` | L1 |
| 4 | | `dataset_input(dataset_id, input_id)` | FR2: the DAG edges |
| 5 | 3.3 runs (`erd-3b`) | `run(run_id PK, dataset_id FK, part)` | FR2: one run per dataset and day |
| 6 | | `run.state, started_at, ended_at` | the lifecycle; retries |
| C1 | `erd-c1` | `snapshot(snapshot_id PK, run_id FK, branch, committed_at)`; `dataset.published_snapshot`; `check_result(run_id, check, status)` | atomic publish; the audit |
| C2 | `erd-c2` | `contract(source_id, version, schema, compat)` | schema contracts |
| C3 | `erd-c3` | `run.input_snapshots`, `run.kind`, `run.priority` | reproducible re-runs; backfill pool |
| C5 | `erd-c5` | `source.watermark`, `dataset.p90_minutes` | completeness; projected finish |
| recap | `erd-physical` | the whole model, once | |

The analytic tables' own layout (`plain` slide in 3.3): the largest fact partitioned by event day, sorted by country and customer
inside each day, 512 MB Parquet files with zstd, because 80 % of queries filter the last 7–90 days and group by country.
Lifecycle: `state-run-v1` in 3.3 (waiting → running → succeeded / failed → retry); `state-run` with audit, published and blocked in
challenge 1.

## 4 · The design, driven by challenges

**V1** (`v1`): Source services ← **Ingest** (Debezium + Kafka: CDC readers and event consumers, a Kafka buffer, hourly Parquet files)
→ **Lake storage** (S3; raw, clean and mart directories partitioned by day) ← **Batch compute** (Spark on Kubernetes) submitted by
the **Orchestrator** (Airflow, one DAG of dataset specs, a task runs when its inputs' partitions exist, retries) · **Query engine**
(Trino, its own pool) ← Analyst and BI dashboards. Already decided by the numbers: CDC not dumps (E-land), object storage and
separate compute (E-store, E-compute).
Happy-path flow (`flow-v1`): 1 Ingest tails the source's log → 2 lands hourly raw files → 3 Orchestrator submits the day's
clean and mart jobs → 4 Spark reads raw, writes clean and mart partitions → 5 Analyst submits SQL → 6 Trino scans the mart's files.
Technology cards shown with V1: `ingest`, `lake`, `orch`.

| # | Challenge | Break | Mechanism | Fix (view) | Rejected | Version | Push → second fix |
|:-:|---|---|---|---|---|---|---|
| 1 | The 3 a.m. job fails (crux, not a race) | `v1-break` (`spark`, `lake`) | options A–E → **R1, R2** → M1 write-audit-publish on table snapshots; `seq-wap` | `v2` (adds `catalog`, `gate`); `erd-c1`; API deltas `checks`, `snapshot_id`; `state-run`; tech: `catalog`, `gate`, `spark` | `_SUCCESS` markers + overwrite | **V2** | the gate blocks revenue at 06:10, CFO at 08:00 → severity tiers; publish nothing new, label yesterday stale; late-but-right |
| 2 | A source renames a column | `comp-ingest`, `contract-break` (`lander`) | M2 contracts at ingest: registry + compatibility check + quarantine; Iceberg field IDs; `seq-contract` | `contract-fix` (`check`, `registry`; quarantine lives inside the check); `erd-c2`; API delta `schema_version` | silent schema evolution in the lander | zoom | compatible but semantic (dollars → cents) → declared units + distribution checks + owner page |
| 3 | Re-run last month | `comp-orch`, `backfill-break` (`pools`) | M3 backfill as a first-class run: lineage subgraph, pinned inputs, low-priority pool, one atomic multi-day publish; `seq-backfill` | `backfill-fix` (`bplan`, `pools`, `runs`); `erd-c3` | `airflow backfill` loops on the shared pool | zoom | backfill still running at 00:00 → preemption, checkpoint per day; tier-1 never waits |
| 4 | An analyst scans 2 PB | `comp-query`, `scan-break` (`coord`, `workers`) | M4 plan-time scan guard + required partition filter + resource groups per team + cost meter | `scan-fix` (`guard`, `groups`, `meter`); API delta `team` tag; compaction + clustering | a per-query timeout | zoom | "what is the monthly bill, and halve it?" → bill table; storage tiering of raw > 30 days, snapshot expiry, spot for builds |
| 5 | "All green, but the number is short" | trace | M5 completeness from source watermarks + projected finish from p90 durations + freshness labels | `v3` (adds `sla`); `erd-c5`; API delta `owner`; symptom pairs; SLIs | alerting on task failure at 08:01 | **V3** | the monitor is green, an analyst finds 2 % missing → daily reconciliation of row counts against the source |

### Runner-ups (GUIDELINES §4.2) — Challenge 1, after the matrix and before the mechanism

| Id | Rival | Whiteboard view (`from` + `runner_up`) | How it works (`how_seq`) | Where it breaks (`breaks_seq`) | Number | The pick keeps / adds |
|---|---|---|---|---|---|---|
| R1 | Overwrite the partition, then a `_SUCCESS` marker (the classic one interviewers name) | `ru-marker` from `containers` (V1; `spark`, `lake`) · `seq-ru1-how` / `seq-ru1-breaks` | delete the day's files → write new files → write `_SUCCESS`; downstream sensors wait for the marker | readers that never check the marker (Trino, analysts) see the half-written day; a failed re-run has already deleted the good day; listing 72 k files a day | E-files | keeps "one day is the unit"; adds a pointer swap that readers cannot bypass |
| R2 | Atomic snapshot commits straight to `main`, checks after (the closest) | `ru-direct` from `containers` (V1 + the catalog drawn in; `spark`, `catalog`) | Spark writes new files, commits one snapshot to `main` by a compare-and-swap of the metadata pointer; tests run after | no partial reads, ever; but a job that succeeds on bad input publishes a wrong, complete day, and downstream runs on it | E-change | keeps the snapshot commit exactly; adds the audit branch and the gate's fast-forward |

Options matrix A–E: A overwrite in place (V1) · B `_SUCCESS` markers (R1) · C write to a new path, swap a view · D snapshot commit to
main, test after (R2) · E branch → audit → fast-forward (to be earned).

## 5 · When you don't need all this

One columnar database (ClickHouse) and dbt on a nightly schedule (`alt`, ALTERNATE): a nightly extract from each source's replica,
dbt models raw → clean → marts inside the one database, `dbt test` before a view swap, analysts query the same box. Gives up:
storage and compute in one place (builds and analysts share it), one engine (no Spark on the same tables), and a ceiling.
**Crossover**: one large node holds ~50 TB compressed; 13 months × X ÷ 6 ≤ 50 TB → X ≲ 0.75 TB a day; we land 50 TB a day,
~65 × past it. Below ~0.5 TB a day and a few dozen sources, ship one columnar database with dbt (or one managed warehouse).

## 6 · Recap

`recap` badges: `ingest` `CDC + contracts` · `lake` `immutable raw, 512 MB files` · `orch` `data-aware DAG + backfill` · `spark` `pinned
inputs, per-day writes` · `catalog` `atomic snapshots + branches` · `gate` `audit before publish` · `query` `scan guard + team pools` ·
`sla` `watermarks + projected finish`. Component recaps: `recap-ingest`, `recap-orch`, `recap-query`. Stack table from `stack.json`;
six common mistakes; five follow-ups (late-arriving data after publish, privacy erasure in immutable raw, hourly tables and the
streaming seam, a second region, the week-one build order and team seams at the manager layer).

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported (master, grid 3 × 5) | — | Markdown only |
| v1 · flow-v1 · v1-break | containers | hide catalog, gate, sla · flow · breaks spark, lake | ch4 |
| ru-marker · ru-direct | containers | hide (V1) · runner_up | ch4.1 |
| v2 | containers | hide sla; new catalog, gate | ch4.1 |
| comp-ingest | exported (grid, grouped steps) | — | ch4.2 |
| contract-break · contract-fix | comp-ingest | keep + breaks / fix | ch4.2 |
| comp-orch | exported | — | ch4.3 |
| backfill-break · backfill-fix | comp-orch | keep + breaks / fix | ch4.3 |
| comp-query | exported | — | ch4.4 |
| scan-break · scan-fix | comp-query | keep + breaks / fix | ch4.4 |
| v3 | containers | new sla | ch4.5 |
| recap · recap-ingest · recap-orch · recap-query | containers / components | badges | ch6 |
| alt | exported | alternate cron, mono | ch5 |

## Canon check

| Point the standard treatments make | Covered where (slide) / dismissed why |
|---|---|
| ELT vs ETL; land raw first | ch1 thesis; V1; layers naming slide (3.2) |
| CDC (log-based) vs batch extract | E-land; clarifying Q3; V1 `ingest` card |
| Medallion / layered model (bronze, silver, gold) | 3.2 naming slide (raw, clean, mart); V1 |
| Columnar formats, compression, partitioning and clustering | primer (ch1); E-store; 3.3 layout slide; challenge 4 fix |
| Separation of storage and compute | E-store, E-compute; V1 (separate Spark and Trino pools) |
| Orchestrator with a dependency DAG, retries, sensors | V1 `orch` card; challenge 3 component view |
| Backfills and idempotent, deterministic per-partition jobs | challenge 3 (pinned inputs, one atomic multi-day publish) |
| Data quality checks that block publication (write-audit-publish) | challenge 1 crux (M1), runner-ups R1 and R2 |
| Open table formats (Iceberg / Delta / Hudi), snapshots, time travel | challenge 1 mechanism, `catalog` card |
| Schema evolution and data contracts | challenge 2 |
| Small-file problem and compaction | E-files; challenge 4 second fix |
| Star schema / dimensional modelling, slowly changing dimensions | 3.2 naming (mart layer); follow-up note: SCD type 2 in the clean layer is dismissed aloud as modelling detail outside the platform |
| Cost governance: attribution, quotas, storage tiers | challenge 4 and its push (monthly bill) |
| Data lineage | challenge 3 (lineage subgraph from `dataset_input`) |
| SLA / freshness monitoring | challenge 5, `sla` container |
| Late-arriving data | follow-up 1 (re-open a published day as a small backfill) |
| Lambda / streaming layer | dismissed aloud in scope (SD-03); follow-up 3 names the seam |

## Budget (derivation-first: guidance, not caps)

| Chapter | Minutes | Words (gen.py) | Logical slides |
|---|---|---|---|
| 1 · Prompt + context | 7–9 | pending | ~19 |
| 2 · Estimates (7 causal chains + bar + summary) | 10–13 | pending | 10 |
| 3 · API + data (3.1 journeys, 3.2 entities, 3.3 physical) | 13–17 | pending | ~20 |
| 4 · Design + challenges (incl. R1, R2 and the deltas) | 40–50 | pending | ~85 |
| 5 · Alternate | 2–3 | pending | 3 |
| 6 · Recap | 6–7 | pending | 10 |
| **Total** | **≈ 80–100 (pending render)** | pending | ~150 |
