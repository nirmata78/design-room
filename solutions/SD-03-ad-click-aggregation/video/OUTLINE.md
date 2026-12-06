# SD-03 · Ad click aggregation: live counts and exact billing — reference-solution outline (six-chapter, C4-first format)

Format: derivation-first · Target level: staff (manager layer as one recap row) · Target length: ~110 min (60–120 typical, hard
limit 300) · Words: ~13,000
Re-cut 2026-12-05 from the 2026-11-28 pilot (issue #5) into the derivation-first format (issue #18), with the author's review asks:
Iceberg and Flink batch explained, why not Pub/Sub, why 1,024 partitions, why `min.insync.replicas=2`, the Kafka log as its own
sub-design, Lambda / Kappa / stream / batch taught and deep-dived as runner-ups, event time, server time and watermarks reworked,
and the Flink pipeline seen from several perspectives (components, parallel job graph, checkpoints, batch mode, time).

## Thesis and hook

- **Thesis** (one sentence, key-line voice): *Count once, from one log, with one piece of code run twice: fast and provisional
  for the dashboard, exact and pinned for the bill. Never increment a number you can recompute: replace it.*
- **Hook** (why it is harder than it looks, as one picture): one hour of one campaign has three numbers: live at +10 s, final at
  +48 h, corrected at +9 days (figure `tension`).

## Scale line (GUIDELINES §3.1)

Volume per month: **25 T impressions, 250 B clicks** (1 % CTR) · Total over the retention period: raw events kept **6 months**,
≈ 150 T · Peak and its cause: **30 M events/s** in the evening (3 × the 10 M/s average), and **one ad at 2 M impressions/s** in a
sports break.
(every number below names which of these it starts from)

## 1 · Prompt, clarifying Q&A and C4 context

- **Before you watch** (GUIDELINES §3.7): *assumed*: C4 diagrams, SQL, what a Kafka topic, partition and consumer group are,
  JSON over HTTPS. *Explained here*: (A) batch and stream jobs, Lambda and Kappa (primer A, end of chapter 1); (B) event time,
  server time, processing time and watermarks (primer B, end of chapter 1); theory chapter `theory/15-stream-processing-time.md`.
- **What this question grades** (weak · strong): Requirements (one number for everything · which numbers are money, who can take
  them back) · Correctness (`n = n + 1`, "exactly-once" by name · IDs minted at the source, event time, replace) · Trade-offs
  (Lambda or Kappa recited · one code run twice, what each run gives up) · Depth (stops at "Kafka and Flink" · partitions, ISR,
  watermarks, keyed state, checkpoints, snapshots) · Operations (CPU and lag · conservation, live against final, canaries).
- **Clarifying questions** (5): freshness (10 s live; hourly bill final within 2 days → two clocks) · exactness (bill exact and
  auditable; dashboard converges → one exact run, one fast run) · duplicates and lateness (SDKs retry, phones offline for days,
  skewed clocks → IDs, event time, distrust) · fraud (separate system, can invalidate after invoices → versions) · retention
  (raw 6 months, disputes 90 days, aggregates 7 years, re-run bit for bit → pinned snapshots).
- **FR1 Record** · **FR2 Live within 10 s** · **FR3 Bill: exact hourly totals, versioned** · **FR4 Correct: versions and adjustments**.
- **NFRs** (initial targets): 30 M/s ingest, ack p99 50 ms · live p99 10 s · bill final at H + 48 h, re-run bit for bit ·
  99.99 % ingest · an acknowledged event survives a zone loss.
- **Properties**: safety `S1-count-once` · `S2-right-hour-right-version` · `S3-reproducible`; liveness `L1-final-in-48h` ·
  `L2-fresh-in-10s`.
- **IN / OUT**: in — ingest, dedup, live counts, approximate reach, hourly totals, versions, corrections, audit, reconciliation.
  Out — fraud detection, ad serving and auctions, budget pacing (a consumer of live counts, said aloud), invoicing, attribution.
- **C4 context (L1)**: ad clients → system `[HTTPS]` · advertiser → system `[HTTPS]` · fraud system → system `[Kafka topic]`
  (async) · invoicing → system `[Batch, daily]`.
- **Background primer A — stream and batch, Lambda and Kappa** (4 slides): `pr-batch-stream` (bounded vs unbounded) ·
  `pr-lambda` (two layers, two codebases, a merge) · `pr-kappa` (one stream job, reprocess by replaying the log) · vocabulary
  table. Sources named: Nathan Marz, "How to beat the CAP theorem" (2011) and *Big Data*; Jay Kreps, "Questioning the Lambda
  Architecture" (O'Reilly Radar, 2014); Akidau et al., "The Dataflow Model" (VLDB 2015); the Flink documentation on batch
  execution mode.
- **Background primer B — three clocks and a watermark** (4 slides): `pr-clocks` (one impression: client, server, processing
  time) · `pr-skew` (event time against processing time; the watermark as a line under the points) · `pr-window` (early, on-time
  and late firings of one minute) · vocabulary table. Sources: Tyler Akidau, "Streaming 101" and "Streaming 102" (O'Reilly,
  2015–2016), *Streaming Systems* (2018), the Flink documentation on timely stream processing.
- **The core is three things**: an idempotent, durable intake; one aggregation, run twice; versioned final hours with a correction
  path.

## 2 · Back-of-the-envelope — the causal chain (GUIDELINES §3.3)

| Ref | Number | From (scale line) | Arithmetic | Threshold (labelled) | Naive design and how it breaks | Forces | Used in |
|---|---|---|---|---|---|---|---|
| E-rate | 30 M events/s | volume, peak | 2.5 × 10¹³ ÷ 2.6 × 10⁶ s ≈ 10 M/s; × 3 | one relational primary: ~10–50 k durable writes/s (illustrative) | `UPDATE … n = n + 1` per event: ~1,500 primaries; the hot ad's row lock at 2 M/s; a retry counts twice | append to a partitioned log; counts derived from it | V1, C1 |
| E-partitions | 1,024 partitions, ~80 brokers | peak | 30 M × 200 B = 6 GB/s; × 3 replicas = 18 GB/s; 30 M ÷ 30 k | one consumer subtask ~30 k events/s (~6 MB/s) with state lookups; one broker ~250 MB/s writes (illustrative) | 64 partitions: 470 k/s each, parallelism capped at 64; keyed by ad: one 2 M/s partition (400 MB/s) | 1,024 (a power of two, fixed from day one), keyed by event ID; ~80 brokers | V1, C4 |
| E-dedup | 0.72 TB of seen IDs; 69 TB for 48 h | peak, average | 30 M/s × 600 s × 40 B; 10 M/s × 172,800 s × 40 B | one Redis shard ~25 GB and ~100 k ops/s (illustrative) | one central `SET NX` per event: 300 shards, a round trip per event, state outside the checkpoint | keyed state inside the stream job, 1.4 GB per subtask, TTL 10 min; the bill's whole-hour dedup in batch | C2, R3, R2 |
| E-hot | 2 M/s on one key | peak | one ad's impressions; one keyed subtask ~300 k updates/s | 300 k updates/s per subtask (illustrative) | `keyBy(ad)` window: one subtask at 6.7 ×; backpressure stalls all 1,024 partitions | combine per subtask per second before the shuffle: 512 partials/s | C4 |
| E-money | ≈ $375 M a month | volume (clicks) | 0.3 % × 2.5 × 10¹¹ = 7.5 × 10⁸ × $0.50 | billing error tolerance: zero (clarifying 2) | trust "exactly-once" delivery and count what arrives | dedup on an ID minted at the source is the crux | C2, R1, R4 |
| E-late | 0.1 % after 1 h ≈ $125 M of clicks a month | volume | 0.1 % × 2.5 × 10¹¹ clicks × $0.50; 99.99 % within 36 h (initial target, to measure) | the live path's allowed lateness: 1 h | close the bill at H + 1 h: $125 M a month never billed; count by arrival: the wrong hour | three horizons: 2 min watermark, 1 h live lateness, 48 h bill cutoff; later → a version | C3, C5, R2 |
| E-budget (budget) | 6.5 s of 10 | NFR | 10 − 1 query − 1 insert − 1 SDK − 0.5 log = 6.5 s for the job: 1 s combiner + 2 s early firing | the 10 s p99 NFR | wait for the watermark (2 min) before showing anything | early firings every 2 s; 3.5 s spare for a slow minute | C1, C4 |

Budget bar (freshness): SDK batching 1 · collector + log 0.5 · combiner 1 · early firing 2 · store insert 1 · query 1 = 6.5 s;
spare 3.5 s for a slow minute, not for a synchronous call.
Summary table: events · clicks · bandwidth · log 3 days 390 TB · lake 0.6 PB/month (3.8 PB) · dedup state · hot ad · duplicates
· late · budget · billing tables 7 years ~15 TB.

## 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5)

### 3.1 Journeys → API (one journey per core FR)

| Journey (FR) | Actor steps (what is known at each) | Endpoint and why (NFR or number) | Fields, each with its tag | Cut aloud |
|---|---|---|---|---|
| FR1 record (`j-record`) | SDK knows the ID it minted, type, ad, impression, its clock · collector adds server time · log acks | `POST /v1/events`, a batch, `202` after the log ack (50 ms p99; 30 M/s → batches of 500) | `event_id` S1 · `type` FR3 · `impression_id` S1 · `ad_id` FR2 · `device_hash` FR2 · `client_ts` S2 · `202` FR1 · `accepted` FR1 | `campaign_id`, `price`, `server_ts`, a raw device ID |
| FR2 live (`j-live`) | dashboard knows campaign and range · API reads open minutes | `GET /v1/campaigns/{id}/live`, synchronous (10 s p99 fits a request) | `step` FR2 · `minute`, counts FR2 · `spend_micros` FR2 · `reach` FR2 · `as_of` L2 · `provisional` FR2 | a push stream (polling every 10 s is enough) |
| FR3 bill (`j-bill`) | invoicing knows advertiser and month · API reads final hours | `GET /v1/billing/hours`, a daily batch pull | `hour`, `version` FR3 · `cost_micros` FR3 · `manifest_id` S3 · `final` FR3 | floats, per-event rows |
| FR4 correct (`j-correct`) | fraud knows event IDs and their hours · append only | topic `fraud.invalidations` (async; may arrive after invoices) | `event_id` FR4 · `hour` FR4 · `reason` FR4 · `rule_version` S3 | a delete call |

| Field | Needed by | Introduced in |
|---|---|---|
| `event_id`, `impression_id` | S1-count-once | 3.1 |
| `client_ts` | S2-right-hour-right-version | 3.1 |
| `as_of`, `provisional` | L2 / FR2 | 3.1 |
| `version`, `manifest_id` | FR3 / S3 | 3.1 |
| `GET /v1/billing/adjustments` (`to_version`, `delta_micros`) | FR4 | challenge 5, NEW |

Closing slide: the table of all interfaces.

### 3.2 Entities and names

Conceptual (Chen): CLICK —ON (N:1)→ IMPRESSION —OF (N:1)→ AD —IN (N:1)→ CAMPAIGN; the protected cardinality: an impression bills at
most one click (S1-count-once).
Naming and boundaries: "count" is three things in three places: `live_minute` (provisional, replaced, ClickHouse), `billing_hour`
version (final, immutable, Iceberg), `adjustment` (a difference, for invoicing). "Hour" means event hour, never arrival hour.

### 3.3 Physical model, column group by column group

Stages (`ERD(stages=…)`): `3a 3b C1 C2 C3 C4 C5`

| Step | Slide / figure | Adds (≤ 3 columns or one table) | Because |
|---|---|---|---|
| 3a | `erd-3a` | events: `event_id`, `type`, `impression_id` · `ad_id`, `device_hash` · `client_ts`, `server_ts` | FR1, S1, the two clocks |
| 3b | `erd-3b` | billing_hour (key and version · totals · manifest_id) · manifest | FR3, S3 |
| C1 | `erd-c1` | live_minute (campaign, ad, minute; counts) | the live path (V2) |
| C2 | `erd-c2` | live_minute.version | a replay replaces, never adds |
| C3 | `erd-c3` | events.event_time, events.clamped | the clamp rule |
| C4 | `erd-c4` | live_minute.shard | sharded counters for the hot ad |
| C5 | `erd-c5` | invalidation, adjustment, manifest.invalid_snapshot | versions and adjustments |

Lifecycle (`state-hour-v1`): open → final v1 → final v n + 1 (FR3, FR4). The dirty state and its re-run arrive in challenge 5
(`state-hour`).

## 4 · The design, driven by challenges

**V1** (`v1`): ad clients → collector → event log → event lake → billing job → billing tables → reporting API → advertiser. Exact,
hourly, correct on the key: every number derived from the log. Flow `flow-v1`.
**V1 one level down — the event log** (sub-design): `log-partitions` (key → hash mod 1,024 → partitions → replicas in 3 zones →
512 subtasks × 2) · why 1,024 (throughput, parallelism, fixed mapping, power of two, cost ceiling) · why key by event ID (table:
round robin, ad, event ID) · `seq-acks` (acks=all, ISR, high watermark) · why `min.insync.replicas = 2` (table of RF/min-ISR
choices) · `seq-zoneloss` (a zone dies mid-append) · Kafka against Pub/Sub and Kinesis (table) · tech card `log`.
**V1 one level down — the event lake** (sub-design): `iceberg-layers` · `seq-iceberg-commit` · what it buys the bill · tech card
`lake`.

### Challenges

| # | Challenge | Case | Break | Options / runner-ups | Mechanism | Fix (view) | ERD / API delta | Rejected | Version | Push → second fix |
|:-:|---|---|---|---|---|---|---|---|---|---|
| 1 | An hour is too late | `seq-c1-case` | `v1-break` | A–E; R1 Lambda, R2 Kappa | M1 one aggregation, run twice | `v2`, `flow-live`; Flink from four angles: `comp-stream`, `flink-jobgraph`, `seq-checkpoint`; Flink batch: `comp-billing`, table, `seq-batch-run`; tech `stream` | `erd-c1` | — (runner-ups) | **V2** | live and final differ by 0.4 % → which is right; differences are data, never logic |
| 2 (crux) | The same click, three times | `seq-c2-case` | `dd-break` | A–E; R3 Redis `SET NX`, R4 Kafka exactly-once | M2 idempotency by event ID | `seq-retry`, `dd-fix`, pseudocode | `erd-c2` | Bloom filter | zoom | replay four hours → `seq-replay`, `replay-fix` |
| 3 | Yesterday's events at 6 a.m. | `seq-c3-case` | `late-break` | three clocks | M3 event time, clamped, with watermarks | `clamp`, `seq-watermark`, `late-fix`, pseudocode, `horizons`, `close-fix` | `erd-c3` | processing-time windows | zoom | quiet partition → `seq-idle`; bad SDK clock → alert |
| 4 | One ad at 2 M/s | `seq-c4-case` | `hot-break` | — | M4 two-stage aggregation | `combiner`, `hot-fix`; tech `live` | `erd-c4` | Redis `INCRBY` | zoom | 500 hot ads → bounded by active keys |
| 5 | Fraud after the invoice | `seq-c5-case` | `v3`, `fraud-break` | — | M5 versions and adjustments | `seq-correct`, `fraud-fix`, pseudocode, `state-hour` | `erd-c5`; API `GET /v1/billing/adjustments` | update in place | **V3** | 7-month-old invalidation → a contract |
| 6 | "Your numbers are 3 % high" | `seq-c6-case` | — | — | M6 checks on the numbers | `recon-fix`, cards, symptom pairs | — | lag and CPU dashboards | zoom | the reconciler wrong → canaries check the checker |

#### Challenge 1 · An hour is too late
Freshness, held back on purpose. Options: A counter per event (E-rate) · B batch only (V1) · C Lambda (R1) · D Kappa, the stream
is the bill (R2) · E one code run twice, to be earned. Then the live aggregator seen four ways and the billing job's batch run.

#### Challenge 2 · The same click, three times (crux)
Options: A trust delivery (R4) · B a central dedup store (R3) · C a unique key in the store (E-rate) · D a Bloom filter (false
positives drop real clicks) · E keyed state by event ID + whole-hour dedup in batch, to be earned.

#### Challenge 3 · Yesterday's events at 6 a.m.
The three clocks; the clamp rule (72 h back, 5 min ahead: the future is the dangerous direction, it drags the watermark); the
watermark as a minimum over partitions; three lateness horizons; the bill's hour closer.

#### Challenge 4 · One ad at 2 million a second
A hot key is a hot thread, not a hot partition. Two-stage aggregation; 16 shard rows summed on read.

#### Challenge 5 · Fraud after the invoice
V3: invalidations as events into the billing job; new versions and adjustment lines; nothing billed is edited.

#### Challenge 6 · How would you know it is broken?
Conservation per hop, live against final, canaries, the trail from invoice line to event IDs; check the checker.

### Runner-ups (GUIDELINES §4.2: the crux, and any contested pick; ≤ 2 per challenge, ≤ 4 in all)

| Id | Challenge | Rival | Whiteboard view (`from` + `runner_up`) | How it works (`how_seq`) | Where it breaks (`breaks_seq`) | Number (`number_ref`) | The pick keeps / adds |
|---|---|---|---|---|---|---|---|
| R1 | 1 | Lambda: a speed layer and a batch layer, two codebases | `ru-lambda` (containers, hide fraud; stream, live, api) | `seq-ru1-how` | `seq-ru1-breaks`: a dedup rule changed in one codebase first; live and bill disagree for weeks | E-money | keeps two runs and the batch run's authority; adds one codebase |
| R2 | 1 | Kappa: the stream job's result is the bill | `ru-kappa` (board-kappa, hide fraud, lake, batch; stream, bill) | `seq-ru2-how` | `seq-ru2-breaks`: 48 h of state (69 TB), a phone after the window, a re-run that is not bit for bit | E-dedup | keeps one codebase and the log as truth; adds a bounded second run over pinned snapshots |
| R3 | 2 | A central dedup store: Redis `SET NX` | `ru-redis` (board, hide fraud; stream, dds) | `seq-ru3-how` | `seq-ru3-breaks`: a crash between `SET NX` and the checkpoint loses an event; 30 M round trips/s | E-dedup | keeps a set of seen IDs with a TTL; adds: inside the job's checkpointed state |
| R4 | 2 | Kafka exactly-once: idempotent producer + transactions | `ru-eos` (containers, hide fraud; col, log, stream) | `seq-ru4-how` | `seq-ru4-breaks`: the SDK's retry is a new HTTP request to another collector, a new producer | E-money | keeps the idempotent producer and checkpointed state; adds an ID minted at the source |

## 5 · When you don't need all this

One ClickHouse cluster (`alt`, ALTERNATE): insert dedup token, materialised minutes, nightly billing query. Gives up: no
independent log, ingest contention, corrections as mutations, eventual dedup. **Crossover**: ~20 nodes take 1–2 M rows/s; we
average 10 M/s (E-rate); below ~200,000 events/s ship the one-cluster version.

## 6 · Recap

`recap` badges: stream `M1 M2 M3 M4` · live `replace by version` · batch `M1 M2 M3` · bill `versions` · api `provisional | final`;
`recap-stream`, `recap-billing`; the whole ERD; stack table; six mistakes; five follow-ups (reach via HyperLogLog, a second region,
a country dimension, 30-day retention, 1-second pacing numbers); the close.

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported (master, grid 3 × 5) | — | Markdown only |
| board | exported (master + `dds`, the dedup store only R3 has) | — | R3's base |
| board-kappa | exported (master + the stream → bill relationship only R2 has) | — | R2's base |
| v1 · flow-v1 · v1-break · v1-log · v1-lake | containers | hide stream, live, fraud · flow · breaks batch · focus | ch4 |
| v2 · flow-live | containers | hide fraud · new stream, live · flow | ch4.1 |
| v3 | containers | new fraud | ch4.5 |
| comp-stream | exported (grid 3 × 4, 5 grouped steps) | — | ch4.1, shown whole |
| comp-billing | exported (grid 4 × 5, 4 grouped steps) | — | ch4.1, shown whole |
| dd-break · dd-fix · replay-fix · late-break · late-fix · hot-break · hot-fix | comp-stream | keep + breaks / fix | ch4.2–4.4 |
| close-fix · fraud-break · fraud-fix · recon-fix | comp-billing | keep + breaks / fix | ch4.3, 4.5, 4.6 |
| ru-lambda · ru-eos | containers | hide + runner_up | ch4.1, 4.2 |
| ru-kappa | board-kappa | hide + runner_up | ch4.1 |
| ru-redis | board | hide + runner_up | ch4.2 |
| recap · recap-stream · recap-billing | containers / comp-* | badges | ch6 |
| alt | exported | alternate live | ch5 |

## Canon check

| Point the standard treatments make | Covered where (slide) / dismissed why |
|---|---|
| Durable log before aggregation | V1; the event-log sub-design |
| Partition count and key | V1 sub-design: why 1,024, why event ID |
| Replication, acks, ISR | V1 sub-design: `seq-acks`, min ISR table, `seq-zoneloss` |
| Idempotency key / dedup window | challenge 2 (crux), R3, R4 |
| Exactly-once is not end-to-end | challenge 2, R4 and the checkpoint sequence |
| Event time, watermarks, late data | primer B; challenge 3 |
| Lambda against Kappa | primer A; challenge 1, R1 and R2 |
| Hot keys / sharded counters | challenge 4 |
| HyperLogLog for uniques | recap follow-up; reach on the dashboard only |
| Reconciliation between paths | challenge 6 |
| Retroactive invalidation | challenge 5 |
| Reproducible history | V1 lake sub-design (snapshots), challenge 1 batch run, challenge 5 pseudocode |
| Click fraud detection itself | dismissed aloud: out of scope, a separate system |
| Ad serving, auctions, budget pacing | dismissed aloud; pacing named as a consumer of live counts |

## Budget

Guidance, not caps: never cut a derivation step to save minutes. Measured by `gen.py` after authoring (README).

| Chapter | Minutes | Words | Logical slides |
|---|---|---|---|
| 1 · Prompt + context (+ two primers) | 14–17 | ~1,900 | ~25 |
| 2 · Estimates | 10–12 | ~1,300 | 9 |
| 3 · API + data (3.1 · 3.2 · 3.3) | 14–18 | ~1,900 | ~18 |
| 4 · Design + challenges (incl. two sub-designs, four runner-ups) | 60–70 | ~7,500 | ~110 |
| 5 · Alternate | 2 | ~200 | 2 |
| 6 · Recap | 5–6 | ~650 | 8 |
