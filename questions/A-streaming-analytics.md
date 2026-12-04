# Archetype A · Ingest, streaming & real-time analytics

**SD-01 – SD-07, plus SD-97 and SD-101.** Interviewer: slice with `grep -n '^### SD-0n' questions/A-streaming-analytics.md`
then Read with `offset`. Do not read this file whole.

**What this archetype tests as a family:** whether they put a durable buffer between producers and
consumers, whether they know the difference between event time and processing time, and whether they
can tell the difference between *approximate and cheap* and *exact and expensive* — and choose
deliberately. The recurring senior insight across all seven: **the real-time path and the
exact/historical path are two different pipelines off the same stream, and conflating them is the
weak answer.**

---

### SD-01 · Real-time audience metrics (approximate unique counts)   [T1 · G M A]

**Read aloud:** *"Design a system that ingests viewing events from tens of millions of
internet-connected TVs and shows internal dashboards how many unique households are watching each
programme — updated to within about a minute."*

**Crux.** Exact distinct-counting at this cardinality is unaffordable, so the design must
deliberately trade accuracy for cost on the real-time path *while still preserving raw events for
exact historical analysis later.* Everything else is scaffolding.

**If they ask:**

| Question | Answer |
|---|---|
| How many devices? | ~50 million, each emitting an event every few seconds while powered on |
| Peak event rate? | Let them derive it. If pushed: assume 3M events/sec peak |
| Event size? | ~500 bytes |
| Does "unique" have to be exact? | No — within 1–2% is fine for dashboards |
| Dashboard refresh? | Once a minute is fine |
| Retention? | Raw events kept for years; exact historical analysis must be possible later |
| Regions? | One region to start |
| Who reads it? | Internal analysts, tens of concurrent dashboards — not consumer scale |

**Listen for:**
- Thin, **stateless ingest tier** behind a load balancer — collectors do validation and nothing else.
- A **durable, partitioned event log** between ingest and processing, so producer spikes and consumer
  slowness don't lose data. Ask *why* if they add it; ask *what absorbs a spike* if they don't.
- A **stream processor** computing rolling per-programme counts over time windows.
- An **approximate distinct-count structure** — they may say HyperLogLog, or "a probabilistic
  cardinality sketch". **The insight is that exact distinct-counting is too expensive**; the name is
  worth nothing without that reasoning. Sketches being *mergeable* across partitions is the detail
  that separates recall from understanding.
- Handling of **late and out-of-order events** — windowing with a watermark and a stated lateness
  cutoff, plus what happens to events arriving after it.
- A small, fast **serving store** the dashboards read; not a live query over the event store.
- **Separately: raw events landed in cheap columnar storage** for later exact/batch queries.
- **← The senior insight:** real-time-approximate and batch-exact are **two paths off one stream**,
  with the log as the shared source of truth. A candidate who builds one path and bolts the other on
  as an afterthought is at 2–3; one who names the split unprompted is at 4.
- Replay + idempotency: a consumer crashing for ten minutes must neither lose nor double-count.

**Probe ladder:**
- *Requirements:* "What did you decide is out of scope?" · "Is 1–2% error acceptable for every
  consumer of this, or just the dashboards?"
- *Estimation:* "3M/s at 500 bytes — what's that per day, and what does that number rule out?"
  (~1.5 GB/s, ~43 TB/day raw; it rules out a single ingest node and any synchronous DB write.)
- *Design:* the end-to-end walk of one event · "Why a log rather than writing straight to the
  database?"
- *Deep dives:* **"Events arrive late or out of order — how do you count them correctly?"** (the
  crux-adjacent probe; look for windowing and watermarks, not just "I'd sort them") · "Why
  approximate? What would exact cost?" · "A consumer crashes for ten minutes — do you lose data or
  double-count?" · "Programme X is a national final and is 1000× hotter than the rest — what
  happens to that partition?"
- *EM bar:* **"How would you know in production that the counts are wrong?"** (this is the best
  question in the sheet — a wrong number that looks plausible is the real operational risk here) ·
  "What's the SLA on that one-minute freshness, and what does the pipeline cost a month?"

**Curveball:** *"Legal now needs to delete all events for a given household on request, including
from the historical store."* Watch whether they touch only the storage layer or realises the sketches
are unattributable and the raw store needs a deletion path with a re-derivation story.

**Weak / Strong / Exceptional.** *Weak* — events written straight to one database, `COUNT DISTINCT`
run live, no buffer, late data ignored. *Strong* — durable log, stream processor, approximate
counting, separate batch path, replay and idempotency handled. *Exceptional* — quantifies the load
to justify each choice, reasons about lake-vs-serving-store cost, names how drift would be detected
and what the on-call story is, and scopes an MVP first.

**Traps.** Making the collector do the aggregation (loses the replay property). Treating "unique
households" as "unique devices" without asking (a household has several TVs — a strong candidate
asks). Choosing exact counting because "1–2% sounds sloppy" without pricing it.

**Deep reference:** [`guides/interviewer-guide.md`](../guides/interviewer-guide.md) §6
Problem A. When the counts become money, it is SD-03.

---

### SD-02 · Trending now / Top-K leaderboard   [T1 · G★ M★]

**Read aloud:** *"Design a system that shows the current top 10 trending shows across the country in
near real time, based on a high-volume stream of 'someone started watching X' events."*

**Crux.** Reads vastly outnumber writes, so the leaderboard must be **precomputed on the write path
and served from cache** — and the memory cost of tracking every title forces a deliberate choice
between exact counting for a bounded key space and approximate counting for an unbounded one.

**If they ask:**

| Question | Answer |
|---|---|
| Event volume? | Millions of view-start events per minute |
| Definition of trending? | Simple count over a sliding window — say the last 10 minutes |
| How many titles? | Start with ~100k. **If they ask whether it could be unbounded, say yes: user-generated content, tens of millions of keys** — that question is itself a strong signal |
| Refresh rate? | Every few seconds |
| Exact ranking required? | No, approximate is acceptable |
| Read volume? | Very high — shown to many users and dashboards |
| Global or per-region? | National top 10; per-region is a stretch goal |

**Listen for:**
- Ingest into a **durable stream**, partitioned by title (or by hash of title).
- **Sliding-window counting** with a concrete mechanism for how old events *age out* — bucketed
  sub-windows that are summed and expired is the common correct answer; "I'd subtract old events"
  usually means they haven't thought about the state.
- Recognition that **per-partition partial counts must be aggregated** into one global ranking, and
  that this aggregation is where the ordering guarantee lives.
- A **heap / top-K structure** at the aggregation point, not a full sort of all titles.
- At high cardinality, an **approximate frequency structure** (count-min sketch, or "track only heavy
  hitters") to bound memory — with the trade-off named: it over-counts, never under-counts.
- **Precompute + cache the leaderboard**; reads hit a single cached blob, not the counters.
- A stated **staleness budget** — how old the served leaderboard can be, and why that's acceptable.
- **← The senior insight:** the read path and write path have wildly different volumes, so you
  precompute on write and serve a cached result on read. If they say this in their own words, note the
  quote.

**Probe ladder:**
- *Requirements:* "What does 'trending' actually mean here — you picked a definition; defend it."
  (Raw count favours already-popular titles; a rate-of-change definition is more interesting and
  much harder. Either is fine *if justified.*)
- *Estimation:* "How much memory does your counter state need? Show me." Then: "now the key space is
  50 million — same answer?"
- *Design:* the end-to-end walk · "Reads are 10,000× writes here — where does that show up in your
  picture?"
- *Deep dives:* **"How do counts expire as the window slides?"** · "Two aggregator nodes each have
  partial counts — how do you get one global top 10, and is it correct?" · "Memory blows up if you
  track every title — what do you do?" · "How fresh is the leaderboard really, and is that okay?"
- *EM bar:* "How would you test that the ranking is correct?" · **"How would you detect that it has
  silently gone stale?"** (a frozen leaderboard looks exactly like a quiet news day — this is the
  operational crux and most candidates miss it) · "What would you cut to ship this in three weeks?"

**Curveball:** *"Now we want top 10 per region, for 200 regions, plus the national one."* Watch for
the realisation that per-region state multiplies memory and that the national list can be derived by
merging regional ones — and whether they check that merging top-K lists is *not* generally exact.

**Weak / Strong / Exceptional.** *Weak* — recomputes a global sort over all events on every page
view. *Strong* — durable stream, windowed counting with explicit expiry, precomputed leaderboard
served from cache, sensible aggregation of partial counts. *Exceptional* — reasons explicitly about
read/write asymmetry and memory, chooses approximate vs exact deliberately with a justification tied
to cardinality, and addresses staleness detection and the freshness SLO.

**Traps.** Merging per-partition top-10 lists and calling it a global top 10 (wrong — a title ranked
11th everywhere can beat one ranked 1st in a single partition; they must aggregate counts, not lists).
Using a cache TTL as the freshness mechanism without noticing that a stalled writer leaves a stale
value that never refreshes visibly.

**Deep reference:** [`guides/interviewer-guide.md`](../guides/interviewer-guide.md) §6
Problem C.

---

### SD-03 · Event counting & billing rollups (ad clicks, views, API usage)   [T1 · G★ M★ A]

**Read aloud:** *"Design the system that counts ad impressions and clicks. Advertisers watch their numbers live on a
dashboard, and they are billed on the hourly totals."*

**Generic form.** This is the bank's one question for **counting events that are money**: ad impressions and clicks, video
views paid per play, API calls billed per request, metered cloud usage. The company variants change the nouns, never the crux.
The Google-style phrasing (*"billions of events a minute, sub-second dashboards and exact billing-grade hourly rollups"*) is
this question; so is *"usage metering for a cloud API"*. SD-01 is the approximate-only sibling (no money), SD-02 the top-K one.

**Crux.** These counts are **money**, so "approximate is fine" is wrong for the bill, and yet the volume forbids a synchronous
transactional write per event. The design must run a fast, provisional path for the dashboards and an exact, reproducible one
for the bill, from **one** immutable log, and must stay correct under retries, late events, replays and retroactive
invalidation.

**If they ask:**

| Question | Answer |
|---|---|
| Volume? | 25 trillion impressions and 250 billion clicks a month (about 10M events/s on average); 30M/s in the evening peak; one prime-time ad can take 2M impressions a second |
| Freshness for advertiser dashboards? | Within about 10 seconds. If they ask for sub-second: "for one headline number, maybe; not for slice-and-dice" — a strong candidate prices it |
| Freshness for billing? | Hourly totals, final within two days; must be **exact and auditable** |
| Duplicates? | The SDK retries on network failure; the same event can arrive several times |
| Late data? | Mobile clients buffer offline; events arrive hours late, occasionally days. Client clocks are skewed |
| Retention? | Raw events 6 months (the dispute window is 90 days), aggregates 7 years |
| Fraud? | Out of scope: a separate system flags invalid traffic and can **retroactively invalidate** events, after invoices went out |
| Unique reach? | Advertisers want "unique users reached" on the dashboard; approximate is fine there, never on the bill |

**Listen for:**
- An **event ID minted where the event happens** (the SDK, the ad server), and dedup on it somewhere durable — with a stated
  window and what happens outside it. Strong: the billable-click key is the **impression ID** (one billable click per impression).
- Durable, partitioned log first, aggregation second. Never "increment a counter in the DB per click".
- **Event time vs processing time**, made explicit: watermarks, allowed lateness, a cutoff, and what happens after it.
- **Two runs with different guarantees**: provisional for dashboards, an authoritative re-run for billing — ideally **one
  aggregation code run twice** (streaming, then bounded over the closed hour), not two codebases (the Lambda-vs-Kappa trade).
- Idempotent, **replayable** aggregation: outputs keyed and overwritten, never incremented in place.
- **Hot keys**: one ad at 2M/s must not stall the job — two-stage (combine, then merge) aggregation, sharded counters summed on read.
- An **immutable audit trail** and **versioned** hourly totals: corrections become new versions and adjustment lines.
- **← The senior insight:** "exactly once" end-to-end does not exist; **at-least-once delivery plus idempotent, deterministic
  aggregation over an immutable log** is effectively once. A candidate who says "exactly-once semantics" and cannot unpack it is
  name-dropping.

**Probe ladder:**
- *Requirements:* "Which of these numbers has to be exact, and which doesn't? Why is that worth two runs?"
- *Estimation:* "30M events a second — what does that rule out, and how much dedup state is that for ten minutes?"
  (6 GB/s; a database write per event and a global Redis set are out; ~1.8 × 10¹⁰ IDs, ~0.7 TB of keyed state.)
- *Design:* the end-to-end walk · "What's the primary key of your billing table, and why does it carry a version?"
- *Deep dives:* **"The same click arrives three times, two seconds apart, from a retrying client. Walk me through it."** ·
  "A batch of yesterday's events shows up at 6 a.m. today — which hour gets billed?" · "One ad takes 2 million impressions a
  second during a sports break. What happens to your job?" · "Your stream job crashes and you replay four hours. Is the
  advertiser double-billed?" · "Fraud invalidates 2% of last month's clicks after invoices went out — what happens?"
- *EM bar:* **"An advertiser says our number is 3% higher than theirs. What do you do, and what did you build in advance to
  make that answerable?"** · "What's the alert that fires when the two runs diverge?" · "Who is on call, and what wakes them?"

**Curveball:** *"Finance wants to re-run any historical day and get bit-identical numbers, two years later."* Tests whether the
aggregation is a pure function of pinned, immutable inputs (event snapshot, rate card version, invalidation list, code
version), or depends on mutable config.

**Weak / Strong / Exceptional.** *Weak* — `UPDATE counters SET n = n + 1` per click; no dedup; processing time; one path for
everything. *Strong* — event IDs and dedup, durable log, event-time windows, an authoritative re-run, replay-safe writes, a
plan for the hot ad. *Exceptional* — one aggregation code run twice and says why, versions and adjustments for corrections,
pins every input so history is reproducible, treats reconciliation and canaries as product features, and prices duplicates
in money.

**Traps.** Deduping in memory only (lost on restart, exactly when a replay makes duplicates likely). Trusting the client
timestamp (skewed and attacker-controlled: clamp it against server time). "Exactly-once" from the broker's transactions
mistaken for end-to-end exactly-once. HyperLogLog on the bill.

**Reference solution:** [`solutions/SD-03-ad-click-aggregation/`](../solutions/SD-03-ad-click-aggregation/) (booklet and video).


---

### SD-04 · Metrics & monitoring pipeline   [T2 · G M A MS]

**Read aloud:** *"Design the metrics system for a company running ten thousand services — ingest,
storage, querying, dashboards and alerting."*

**Crux.** **Cardinality**, not volume. A single badly-labelled metric can multiply series count by
millions, and the design must make that structurally impossible or at least survivable.

**Numbers if asked:** 10k services, ~1M active time series per service tier, 10-second scrape
interval, 100M data points/minute ingest, queries mostly over the last hour but retention 13 months,
p99 dashboard query under 2 s, alerting evaluation every 30 s.

**Listen for:** pull (scrape) vs push and the trade-off named · a time-series store with **delta and
timestamp compression**, not rows in a relational DB · **downsampling / rollup tiers** by age with
retention per tier · **cardinality limits enforced at ingest** with per-tenant quotas and a way to
find the offender · aggregation at the edge for high-frequency series · separate alerting evaluation
path so a dashboard query storm can't stop pages firing · **alert on symptoms, page on burn rate,
not on every threshold** · the meta-problem: monitoring the monitoring, without a circular dependency.

**Probes:** *"A team ships a metric labelled with user ID. What happens, and how does your design
survive it?"* · *"Why not store this in a relational database — be specific about what breaks?"* ·
*"How do you serve a 13-month query in under two seconds?"* · *"Your alerting pipeline is down. How
does anyone find out?"* · *(EM bar)* *"What does this cost per service per month, and what's the
conversation you have with the team whose metrics cost the most?"*

**Weak / Strong / Exceptional.** *Weak* — one big database, all metrics kept at full resolution
forever, alerts as DB queries. *Strong* — compressed TSDB, rollup tiers, cardinality quotas,
separate alert path. *Exceptional* — treats cardinality as the primary design constraint, prices
retention tiers, and has an answer for monitoring the monitor.


---

### SD-05 · Log search & distributed tracing backend   [T2 · G A N]

**Read aloud:** *"Design a system where engineers can search across all logs from all services, and
follow a single request's path across fifty services."*

**Crux.** Full-text indexing every log line is unaffordable at this volume, and tracing every request
is unnecessary — so the design lives or dies on **sampling and retention policy**, and on sampling
that still captures the traces you actually need (the slow ones and the failures).

**Numbers if asked:** 5 TB of logs/day, 100k spans/sec, 50 services in a typical request path,
engineers search the last 24 h in 95% of cases, retention 30 days for logs and 7 days for traces,
search p95 under 5 s, ingest must never block the application.

**Listen for:** ingest decoupled from the application (local agent + buffer; never a synchronous
network write in the request path) · **trace context propagation** as the hard cross-cutting problem,
including through queues and third parties · **tail-based sampling** — decide *after* seeing the
whole trace so errors and slow traces are kept, and its cost (buffering all spans until the trace
completes) · **head-based sampling** as the cheap alternative and what it loses · time-partitioned
indexes with hot/warm/cold tiers · indexing only structured fields, storing the raw body in object
storage · linking logs↔traces by trace ID so one query hops to the other.

**Probes:** *"Which traces do you keep, and how do you know a trace is interesting before it's
finished?"* · *"A service in the middle doesn't propagate the trace header. What do you see?"* ·
*"Your log volume triples during an incident — exactly when you need it most. What happens?"* ·
*"Why not index everything?"* · *(EM bar)* *"What's the cost per engineer per month, and would you
buy this instead of building it?"*

**Weak / Strong / Exceptional.** *Weak* — everything into one full-text index, no sampling, ingest
in the request path. *Strong* — buffered agents, structured-field indexing, tiered retention,
deliberate sampling strategy with the trade-off named. *Exceptional* — tail sampling with a costed
buffer, incident-time volume surge handled by shedding low-value data first, and a clear build-vs-buy
position.


---

### SD-06 · A/B experiment platform   [T2 · M★ G N]

**Read aloud:** *"Design the platform teams use to run A/B experiments — assignment, exposure
logging, and the metrics that say whether the experiment won."*

**Crux.** **Assignment must be deterministic, sticky and instant**, computed client- or server-side
without a network call, while the *analysis* side must be trustworthy enough that people accept
losing. Two very different systems sharing one config.

**Numbers if asked:** 2B users, 1,000 concurrent experiments, assignment must add <1 ms and must not
require a network call, exposure events ~50k/sec, metrics refresh daily with a real-time
guardrail check every 15 minutes.

**Listen for:** **hash(user_id + experiment_salt) → bucket** — deterministic, no state, no lookup —
and why a random assignment stored in a database is the wrong answer · config distributed by push or
poll with a bounded staleness and a **kill switch** whose propagation time is stated · **exposure
logging** (log that the user *saw* the treatment, not that they were bucketed — the distinction is
the single most common real-world bug in these systems) · mutual exclusion / layering so overlapping
experiments don't confound each other · sample ratio mismatch detection as a correctness alarm ·
guardrail metrics that auto-halt a harmful experiment · the statistics honestly bounded: fixed
horizons or sequential testing, not peeking daily and stopping on a win.

**Probes:** *"Why hash rather than assign-and-store?"* · *"Two experiments both change the checkout
button. What breaks, and how does your design prevent it?"* · *"An experiment is losing money badly.
How fast can you stop it, and what's the mechanism?"* · *"Your buckets should be 50/50 and they're
52/48. What does that mean and what do you do?"* · *(EM bar)* *"A PM wants to ship on day two
because it's winning. What does the platform do to make that conversation easy?"*

**Weak / Strong / Exceptional.** *Weak* — assignment stored per user in a database, no exposure
logging, no interaction handling. *Strong* — deterministic hashing, layered experiments, exposure
logs, guardrails, kill switch. *Exceptional* — SRM detection, sequential testing to make early
stopping legitimate, and treats the statistical guardrails as a platform responsibility rather than
the analyst's problem.


---

### SD-07 · Event-driven platform / durable log (Kafka-like)   [T2 · G A MS]

**Read aloud:** *"Design a durable, partitioned event log as a platform service — the thing other
teams publish to and consume from."*

**Crux.** The **ordering and delivery guarantees you offer**, stated precisely, and what they cost
you in the replication and commit path. Everything else in the design follows from that contract.

**Numbers if asked:** 10 GB/s aggregate write, 5× that read (multiple consumer groups), 7-day
retention default with per-topic override, publish p99 under 10 ms, no data loss on single-node
failure, thousands of topics and tens of thousands of partitions.

**Listen for:** **partition as the unit of ordering and parallelism** — ordering within a partition
only, and the consequence that a global ordering requirement means one partition means no scaling ·
append-only segment files, sequential I/O and page cache as the reason this is fast · replication
with a leader per partition, an in-sync-replica set, and a **stated acknowledgement policy**
(ack=leader vs ack=quorum) with its durability-vs-latency trade-off · consumer groups, offsets and
rebalancing, with the rebalance storm as a known failure mode · **delivery semantics stated
honestly** — at-least-once by default, at-most-once, and "exactly once" as
idempotent-producer-plus-transactional-commit within the system only, never end-to-end into an
external side effect · consumer lag as the primary SLI · retention by time/size, compaction as a
distinct mode and what it is for · the **outbox pattern** for the write-to-DB-and-publish problem if
they raise dual writes.

**Probes:** *"A consumer needs strict global ordering across all events. What do you tell them?"* ·
*"The leader for a partition dies mid-write with acks outstanding. Walk me through it."* · *"A
consumer group is 6 hours behind. What's happening to the cluster and what do you do?"* · *"A team
says they need exactly-once into their database. Is that possible? Be precise."* · *(EM bar)*
*"You're running this for 200 teams. What's the quota model, and what stops one team taking the
cluster down?"*

**Weak / Strong / Exceptional.** *Weak* — "I'd use Kafka" with no mechanism, or a queue with no
ordering story. *Strong* — partitions, replication with an explicit ack policy, consumer groups,
honest delivery semantics, lag monitoring. *Exceptional* — treats the guarantee contract as the
product, prices the replication factor, designs the multi-tenant quota model, and names build-vs-buy
explicitly.

---

### SD-97 · Device telemetry & live location map (fleet tracking)   [T2 · G U A]

**Read aloud:** *"Millions of vehicles report their position and health every few seconds. Design the system behind a live
fleet map for operations, plus a history that can be audited and replayed."*

**Generic form.** A **combination** question, and it is asked that way (autonomous-vehicle fleets, delivery and ride-hailing
fleets, trackers, phones). It is SD-03's hot/cold split + SD-39's geo index + SD-29's store-and-forward devices, put on one
board. Run it after those three; it grades whether the candidate can **compose** known parts and say where each seam is.

**Crux.** Two different products off one stream: a **live view that only needs the latest state per device** (overwrite,
in memory, indexed by space) and an **immutable history** (append, columnar, replayable). Treating the history as the live
store, or the live store as the history, is the weak answer. The geo index must be bucketed so a dense downtown is many
cells, not one hot partition.

**Numbers if asked:** 2M vehicles, a position every 2 s while moving (1M updates/s at peak), ~300 B per message plus a
sensor-health summary every 30 s; the map shows any area with ≤ 2 s staleness; vehicles lose coverage for minutes (tunnels)
and buffer locally; history kept 2 years for audits and offline replay.

**Listen for:** device → gateway over **MQTT or gRPC streams** with per-device identity · a **durable log keyed by device ID**
(per-device order), never keyed by area · **latest-state store** (one row per device, overwrite with a sequence number so an
old buffered fix never overwrites a newer one) · **geo cells** (S2 or H3) as the index, with cell level chosen by density and
a cell → shard map that splits hot cells · map tiles or viewport queries served from the index, with **server-side
thinning** at low zoom · the **reconnect flush**: buffered, sequence-numbered batches, deduplicated and applied **in order per
device**, sent to history at once but to the live view only if newer · cold path: Parquet by day and device-hash for replay
and ML · backpressure: the device drops or summarises low-value telemetry first, never the safety events.

**Probes:** *"A vehicle leaves a tunnel with three minutes of buffered positions. What does the map show, and what does the
history get?"* · *"Ten thousand vehicles are downtown at 6 p.m. Where is the hot spot in your design?"* · *"Why not key the
log by geo cell?"* · *"How do you replay one vehicle's last hour exactly as it happened?"* · *(EM bar)* *"What does the map
cost per vehicle per month, and what would you cut first?"*

**Weak / Strong / Exceptional.** *Weak* — every update written to one database table and queried by bounding box; history
and live view the same table. *Strong* — log keyed by device, latest-state overwrite with sequence numbers, a cell index,
a separate columnar history, an explicit reconnect path. *Exceptional* — sizes cells by density and splits hot ones, thins
at low zoom, makes reconnect idempotent and order-preserving per device, separates safety events from bulk telemetry, and
can say which part reuses SD-03, SD-39 and SD-29.

**Reference solution:** [`solutions/SD-97-fleet-telemetry/`](../solutions/SD-97-fleet-telemetry/) (booklet and compact video).

### SD-101 · Universal reporting: permission-aware dashboards over a work graph   [T2 · MS G]

**Read aloud:** *"Design universal reporting for a work-management product: people build their own charts and dashboards
over tasks, custom fields, projects and portfolios across their whole organisation, on web, desktop and mobile, and other
product teams embed the same charts in their own pages."*

**Generic form.** Asked by work-management and collaboration SaaS companies (Asana-, Jira-, Monday-class) and by any
product with "dashboards over our own data": the CRM, the help desk, the ticket tracker. It is SD-03's hot/cold split
read the other way round (a change stream feeding a store built for scans) plus SD-27's permission graph, on one board.
It is often run as a 35-minute round with check-ins: *"does this match where you'd like to go deeper?"* is graded.

**Crux.** **A chart is a query, and it must run inside the viewer's permissions.** Two people opening the same shared
dashboard can see different numbers; a result computed or cached once per chart leaks the count, the group labels and the
drill-down of tasks one of them cannot see. The permission scope has to be compiled *into* the query and *into* the cache
key (scope fingerprint plus a data epoch), never applied after aggregation.

**Numbers if asked:** 150 k organisations, 5 B tasks, 3 B task changes a month (≈ 1,150/s, ≈ 5 k/s at the Monday peak);
1.3 B chart loads a month (≈ 500/s, ≈ 4,000/s on Monday at 9 a.m.); the largest organisation holds 40 M tasks and 400 k
projects; a task sits in 1.3 projects on average; about six custom-field values a task; charts over two years of history.
Targets: project chart p95 < 800 ms, org-wide < 2.5 s; a task edit visible in a project chart within 5 s, org-wide within
15 s and labelled; zero leakage of private work, counts and labels included.

**Listen for:** reads moved off the transactional store: **change data capture → a durable log → a columnar store**
partitioned by organisation · a **declarative chart spec** (entity, filters, group-by, metric, time) separated from how it
is drawn, so dashboards, embedded widgets, mobile and an assistant all compile through **one** engine · the viewer's
**scope compiled to a compact predicate** (org-visible, teams, explicit private memberships, assignee) and **pushed into
the WHERE clause** · a **result cache keyed by (org, spec hash, scope fingerprint, data epoch)** · **multi-homing**: a task
in three projects counted once (distinct by task ID), and **the drill-down list built from the same predicate** as the bar
· history as **validity intervals** (a transition log), not daily snapshots · freshness by **epochs pushed to open
dashboards** for small scopes, **bounded staleness, labelled**, for org-wide ones · per-tenant cost guards and caps.

**Probes:** *"Two VPs open the same dashboard URL; one is in a private project. Walk me through what each sees."* ·
*"Monday 9 a.m., 4,000 chart loads a second. Where does that land?"* · *"A task is in three projects of one portfolio. How
many times is it counted, and what does the drill-down show?"* · *"How many tasks were open on 1 October?"* · *(curveball)*
*"Now a VP types 'overdue Q4 launch tasks by department, highlight blockers'. How does your design draw that, safely?"* ·
*(EM bar)* *"How would you know you leaked a number, before a customer tells you? How does this split across two teams?"*

**Weak / Strong / Exceptional.** *Weak* — GROUP BY on the transactional database, or one pre-aggregated result per
chart, cached by chart ID; filters applied in the client. *Strong* — CDC into a columnar store, a spec compiled per viewer
with the scope pushed into the query, distinct counts across projects, a scope-aware cache. *Exceptional* — sizes the
scope predicate and the history (intervals vs snapshots), makes the drill-down and the bar one predicate, separates
project-level freshness from org-level bounded staleness, has the assistant emit the spec (never SQL) through the same
engine, and tests "no leakage" with canaries of known answers.

**Reference solution:** [`solutions/SD-101-universal-reporting/`](../solutions/SD-101-universal-reporting/).
