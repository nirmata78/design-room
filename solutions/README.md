# Reference solutions — how a strong candidate runs the round

Stage-by-stage answer keys for the problems you are most likely to face. Each one is written the way
a strong candidate would run a 45–60-minute round: **what to ask, which numbers to compute and what
they decide, the API and data model, the design and its walk-through, the deep dives, the mid-round
curveball, failure modes, SLOs and cost, what changes by level, and the four-sentence close.**

{: .spoiler }
> **Run the round first.** A solution read before a mock turns the mock into a recital and the score
> into fiction. The loop that works: run the question cold in the simulator → get the report → read the
> solution at the stages the report flagged → re-run weeks later.

## The five most-asked

| ID | Problem | The insight in one line | Asked most at | Theory it leans on |
|---|---|---|---|---|
| [SD-25](SD-25-rate-limiter/SD-25_Rate_Limiter_Reference_Design.md) | Distributed rate limiter | the limiter's availability and latency matter more than its accuracy — decide in memory, lease the budget by demand | Google, Meta, Amazon, Microsoft | [8](../theory/08-reliability-and-operations.md), [7](../theory/07-correctness-under-failure.md) |
| [SD-08](SD-08-news-feed/SD-08_News_Feed_Reference_Design.md) | News feed / home timeline | hybrid fan-out with a threshold: push for normal accounts, pull for celebrities | Meta, Google | [11](../theory/11-feeds-and-fan-out.md), [5](../theory/05-caching.md), [6](../theory/06-messaging-and-streams.md) |
| [SD-09](SD-09-chat-messaging/SD-09_Chat_Messaging_Reference_Design.md) | Chat / messaging | mailbox first, socket second: durable sequenced log + per-device cursors | Meta, Microsoft | [9](../theory/09-real-time-and-connections.md), [6](../theory/06-messaging-and-streams.md) |
| [SD-15](SD-15-distributed-kv-store.md) | Globally distributed KV store | consistency is a per-operation product choice; say what each level costs | Google, Amazon, Microsoft | [4](../theory/04-replication-and-consistency.md), [3](../theory/03-partitioning-and-storage.md) |
| [SD-44](SD-44-payments-ledger/SD-44_Payments_Ledger_Reference_Design.md) | Payments & double-entry ledger | exactly-once doesn't exist across the bank boundary — idempotency, pending states, reconciliation | Amazon, fintech, Google | [18](../theory/18-double-entry-ledgers-and-payments.md), [7](../theory/07-correctness-under-failure.md) |

**Why these five.** Between them they are the flagship question at every major company class in the
[bank](../Question-Bank.md), and they cover the five recurring hard problems of system design:
**fan-out** (SD-08), **real-time delivery and ordering** (SD-09), **distributed consistency** (SD-15),
**correctness under failure** (SD-44) and **hot-path protection** (SD-25). Master these and most other
questions are recombinations.

**Mock-round videos:** [VIDEOS.md](VIDEOS.md) lists each problem published so far.

## How every solution is laid out

| Stage | Clock (60 min) | Section |
|:-:|---|---|
| 1 | 0:00–0:06 | Clarify — *I ask / they answer / why it matters*, scope, non-functional numbers |
| 2 | 0:06–0:11 | Estimation — three numbers, each with its consequence |
| 3 | 0:11–0:17 | API and data model |
| 4 | 0:17–0:27 | High-level design (diagram) and the end-to-end walk-through |
| 5 | anywhere | Technology choices — mechanism and trade-off |
| 6 | 0:27–0:45 | Deep dives — the crux first |
| 7 | as given | The mid-round requirement, as a delta |
| 8 | 0:45–0:50 | Failure modes |
| 9 | 0:50–0:54 | SLOs, observability, cost |
| 10 | when asked | The level layer — Staff vs EM vs Director |
| 11 | 0:55–0:57 | The close — four sentences |
| 12 | after | Self-check |

The boxes: **Say it in the room** — words you can use nearly verbatim · **Why?** — the reasoning
behind a term or decision · **The number that matters** · **Trap** — what breaks under a follow-up ·
**Level lens** — how the bar shifts by level. Method in full: [The interview method](../theory/01-interview-method.md).

## Videos

**Reference-solution videos** exist for SD-02, SD-03, SD-08, SD-11, SD-12, SD-21, SD-25, SD-26, SD-39, SD-44, SD-47, SD-77, SD-96, SD-101, SD-102, SD-103 and SD-104 in the **current format** (2026-11-28: six chapters, the design as a
C4 container view that evolves through interviewer challenges; SD-39, SD-08, SD-12, SD-21, SD-26, SD-44, SD-77, SD-96, SD-101, SD-102, SD-103 and SD-104 are in the 2026-12-01 **derivation-first** format, 60–120 min) and, in the older ten-chapter format (60–100 min), for SD-29,
SD-97, SD-98, SD-24, SD-82, SD-94, SD-95, SD-99 and SD-59; see [VIDEOS.md](VIDEOS.md).
Each is rebuilt with `/reference-solution SD-NN`.

**Mock-round videos.** A narrated mock round per solution at the **L6 Engineering Manager** bar (1080p, interviewer, candidate, key lines
spoken slower, coach, burned-in captions, chapters): the design, then four manager follow-ups. Each lives in
`SD-NN-<name>/video/` with its slides, C4 and sequence diagrams and script, and rebuilds with `video/build-video.sh`.
The MP4s and frames are gitignored. Built with the `system-design-video` skill.

| ID | Video folder | The four follow-ups |
|---|---|---|
| SD-09 | `SD-09-chat-messaging/video/` | encryption announced on stage · a deploy restarts a zone · a burning on-call · storage cost −40% |
| SD-15 | `SD-15-distributed-kv-store/video/` | build or buy · a region goes dark · "strong everywhere" · the transfer bill |

## Booklet-length solutions

Longer, illustrated answer keys, built to PDF. Same stage layout, more depth per stage, plus an
internals appendix for the "how does that tool actually work?" probe.

| ID | Problem | Source | What's in it |
|---|---|---|---|
| [SD-47](SD-47-ticket-booking/SD-47_Ticket_Booking_Reference_Design.md) | Ticket booking under contention, Staff bar | `SD-47-ticket-booking/` | Re-cut 2026-12-01 in the six-chapter C4-first format (generated from the video sources): sorted `FOR UPDATE NOWAIT` conditional claims with lazy and sweeper expiry, fenced `PAYMENT_PENDING` freezes with `UNKNOWN` reconciliation, a Redis `ZADD NX` lobby lottery and Little's-law AIMD admission controller behind a 1 s CDN cache, a 6.25 KB versioned availability bitmap with HTTP 304, mid-sale releases and a log-driven waitlist, conservation probing; six challenges |
| [SD-101](SD-101-universal-reporting/SD-101_Universal_Reporting_Reference_Design.md) | Universal reporting: permission-aware dashboards over a work graph, Staff bar | `SD-101-universal-reporting/` | New 2026-12-04 in the six-chapter C4-first format (generated from the video sources): Debezium change capture into ClickHouse by org, one query service compiling a declarative chart spec with the viewer's scope in the WHERE clause, a Redis cache keyed by org + spec + scope fingerprint + epoch, distinct counts with one predicate for bar and drill-down, history as intervals, epochs pushed through a live hub, an assistant that emits specs not SQL, leak canaries; six challenges |
| [SD-102](SD-102-object-sync-engine/SD-102_Object_Sync_Engine_Reference_Design.md) | Reactive multi-platform object sync engine: local-first state sync for a work graph, Staff bar | `SD-102-object-sync-engine/` | New 2026-12-05 in the six-chapter derivation-first format (generated from the video sources): query-shaped replicas with an optimistic overlay, one ordered change feed per workspace from PostgreSQL logical decoding into one Kafka topic keyed by workspace, sync servers that own its partitions and coalesce per object against held versions in memory, named mutators applied once by ID with the client and server rebase, access as data with evictions by scope and purge before render, brokers split from stateless loaders with cursor resume and drains, divergence audits and revocation canaries; re-cut 2026-12-21 at spec 3.1: two derived numbers, AsyncAPI/OpenAPI, a mature V1 and three challenges |
| [SD-103](SD-103-client-portal-approvals/SD-103_Client_Portal_Approvals_Reference_Design.md) | External client portal with deliverable approvals: agencies share live work with clients, Staff bar | `SD-103-client-portal-approvals/` | New 2026-12-16 in the six-chapter derivation-first format (generated from the video sources): a guest principal accepted only by a separate portal API, one deny-by-default projector for every client channel (pages, live feed, email, export, assistant), approvals as compare-and-set on a version hash into an insert-only ledger, revocation by guest epoch pushed on a priority lane, pre-signed URLs with quarantine and scanner release, change capture → project → hash → push so internal edits produce no signal, and canary tokens on every channel; six challenges |
| [SD-104](SD-104-work-graph-inbox/SD-104_Work_Graph_Inbox_Reference_Design.md) | Work-graph inbox & activity notifications: the inbox as a product, Staff bar | `SD-104-work-graph-inbox/` | New 2026-12-21 as a **short cut (40–50 min)** in the derivation-first format (generated from the video sources): async generation from the change log, recipients from the work graph minus the actor, re-keying by recipient so one writer folds one story per (user, task) in a 90 s window with urgent bypass, fold on read deep-dived as the runner-up, ranking into urgent/normal/digest, presence-aware push decided at send time, unread count and sequence synced to every device with collapsed silent pushes, access re-checked at send and retraction on removal, conservation and a canary mention; four challenges. Cuts and the expansion plan: `CUTS.md` |
| [SD-09](SD-09-chat-messaging/SD-09_Chat_Messaging_Reference_Design.md) | Chat / messaging (1:1 and groups), Staff bar | `SD-09-chat-messaging/` | **Derivation-first re-cut** (2026-12-05; generated from the video sources): mailbox-cursor primer; 7 causal-chain estimates; journeys → WS/REST API & staged ScyllaDB/Redis ERD; runner-ups Snowflake & Redis `INCR` deep-dived before Multi-Raft per-conversation sequencer + dedup-before-numbering; Kafka shared log + Edit/Delete; aggregated group receipts > 50; 500 k reconnect storm hardening; synthetic E2E probes; five challenges |
| [SD-24](SD-24-distributed-lock/SD-24_Distributed_Lock_Reference_Design.md) | Distributed lock service, Staff bar | `SD-24-distributed-lock/` | The written companion to the reference-solution video: 43 figures shared with it where possible, seven deep dives (the paused holder and the fencing token, a resource that cannot check, clocks and leases, partition and disaster recovery, the top of the hour, a hot name, observability), each with what the first draft glosses over, five worked deltas, consensus / leases and clocks / coordination-store / conditional-write / idempotency / linearizability-testing internals, build cost in engineer-months, a one-page cheat card |
| [SD-25](SD-25-rate-limiter/SD-25_Rate_Limiter_Reference_Design.md) | Rate limiter (distributed), Staff bar | `SD-25-rate-limiter/` | Re-cut 2026-11-28 in the six-chapter C4-first format (generated from the video sources): token bucket in one atomic script, leases sized by demand (quota service), static stability to a bounded floor, regional budgets, scheduled and staged policies, a false-limit SLI; six challenges. The older L6 EM mock video was retired (git history) |
| [SD-03](SD-03-ad-click-aggregation/SD-03_Ad_Click_Aggregation_Reference_Design.md) | Event counting & billing rollups (ad clicks, usage metering), Staff bar | `SD-03-ad-click-aggregation/` | **Derivation-first re-cut** (2026-12-05; generated from the video sources): primers on batch vs stream, Lambda vs Kappa, the three clocks and watermarks; the Kafka log (1,024 partitions, key by event ID, `min.insync.replicas` 2) and the Iceberg lake one level down; the Flink pipeline from three angles and in batch mode; runner-ups Lambda, Kappa, Redis `SET NX`, Kafka exactly-once; event IDs and dedup, clamped event time and a 48-hour cutoff, replace-not-increment, versioned corrections, reconciliation; six challenges |
| [SD-26](SD-26-feature-flags/SD-26_Feature_Flags_Reference_Design.md) | Feature flags & config delivery, Staff bar | `SD-26-feature-flags/` | Re-cut 2026-12-02 in the **derivation-first** format (issue #18): seven estimates as causal chains (including the version-counter contention and the 5 s kill budget), four journeys → contracts field by field, the sticky hash derived in 3.1 so V1 already has it, the data model column by column, ETag polling (R1) and a consensus-store watch (R2) deep-dived on the V1 whiteboard before the pick, a flags-and-SSE primer; a versioned delta stream through relays, static stability (snapshot, disk, defaults), client rulesets on phones behind a CDN, guarded staged rollouts with pre-approved kills, delivery measured at the receiver; five challenges |
| [SD-11](SD-11-photo-sharing/SD-11_Photo_Sharing_Reference_Design.md) | Photo & video sharing (Instagram-like), Staff bar | `SD-11-photo-sharing/` | New 2026-11-29 in the six-chapter C4-first format (generated from the video sources): bytes straight to object storage with signed resumable uploads, idempotent sessions and an outbox, sizes made off a log and published on ready, two work lanes and resize on miss at an image origin, storage classes by age, delete as a tombstone plus purge by key, the image the device drew as the SLI; six challenges |
| [SD-02](SD-02-trending-leaderboard/SD-02_Trending_Leaderboard_Reference_Design.md) | Trending now / Top-K leaderboard, Staff bar | `SD-02-trending-leaderboard/` | New 2026-12-01 in the six-chapter C4-first format (generated from the video sources): 60 × 10-s circular ring buffers with 2-min UUIDv7 dedup, 1-s local combining before title-keyed sums and disjoint Top-K heaps, ClickHouse 7-day damped velocity z-scores, windowed Count-Min Sketches with Top-1,000 exact promotion for 50M clips, `NATIONAL` as virtual region 201, immutable Top-25 blobs behind a 2-s CDN, pulsed canary probing; six challenges |
| [SD-12](SD-12-notification-platform/SD-12_Notification_Platform_Reference_Design.md) | Notification & push platform, Staff bar | `SD-12-notification-platform/` | Re-cut 2026-12-05 as **derivation-first** (generated from the video sources): a central policy gate running one atomic script per user for the retry key, consent, quiet hours and caps, with sharded SQL and a per-user stream consumer deep-dived as runner-ups; three priority lanes with a template-locked class, a chunked-release halt barrier, receipt-gated fallback with SMS money limits, token and bounce hygiene, receipt-level indicators; seven estimates, six challenges |
| [SD-29](SD-29-device-fleet/SD-29_Device_Fleet_Reference_Design.md) | Device-fleet control plane (IoT), Staff bar | `SD-29-device-fleet/` | Compact-cut companion: desired vs reported state, cohort waves with automatic halt, A/B slots and a watchdog, jittered reconnects, fleet census |
| [SD-08](SD-08-news-feed/SD-08_News_Feed_Reference_Design.md) | News feed / home timeline, Staff bar | `SD-08-news-feed/` | Re-cut 2026-12-02 in the **derivation-first** format (issue #18): seven estimates as causal chains, four journeys → contracts field by field, the data model column by column, pure push (R1) and cached pull (R2) deep-dived on the V1 whiteboard before the pick, a timelines primer; hybrid fan-out pushing 16-byte post IDs below the line and pulling celebrities on read, three tiers (10k / 100k with hysteresis) and active-only filtering with zero backfill, isolated Memcached post hydration and read-time visibility filtering, idempotent sorted sets and `(score, post_id)` session cursors, singleflight + 500/s rebuild token bucket and an 80 ms ranking deadline, per-tier synthetic freshness probes; six challenges |
| [SD-94](SD-94-denylist-system/SD-94_Denylist_System_Reference_Design.md) | Blocking / denylist system, Staff bar | `SD-94-denylist-system/` | The written companion to the reference-solution video: figures shared with it, seven deep dives (a node that was offline, order and overlap, the bad push, stale or no control plane, a list that does not fit, a slow external source, observability), each with what the first draft glosses over (version order against commit order, a state digest, drain flapping, the gate's blind spot, filter rebuilds), five worked deltas, versioned-distribution / prefix-trie / Bloom-filter / staged-rollout internals, build cost in engineer-months, a one-page cheat card |
| [SD-44](SD-44-payments-ledger/SD-44_Payments_Ledger_Reference_Design.md) | Payments & double-entry ledger, Staff bar | `SD-44-payments-ledger/` | Re-cut 2026-12-12 as **derivation-first** (generated from the video sources): double-entry primer, seven causal-chain estimates, journeys → API & staged ERD, bank-timeout crux with backup-failover and Redis-lock runner-ups deep-dived before durable `payment_attempt` + `UNKNOWN` + inquiry, insert-first idempotency keys (`409`/`422`), Debezium WAL outbox + slot cap, merchant sharding + async balance projector + TigerBeetle upgrade, Spark reconciliation by `attempt_ref` + 40k double-post curveball, invariant SLIs & EM bar; six challenges |
| [SD-96](SD-96-url-shortener/SD-96_URL_Shortener_Reference_Design.md) | URL shortener, Staff bar | `SD-96-url-shortener/` | Re-cut 2026-12-02 in the **derivation-first** format (issue #18): seven estimates as causal chains (code length, the alias race, the hot key, the 20 ms redirect budget), four journeys → contracts field by field, code generation derived in 3.1 so V1 already has random codes with the primary key as the authority, the data model column by column, more copies in the shared cache (R1) and an hour at the edge (R2) deep-dived on the V1 whiteboard before the pick, a base-62 and redirect primer; in-process copies with single flight, 302 with a purgeable 60 s edge, clicks counted after the answer, a takedown through every copy with a lifetime budget, counter ranges per region with a keyed Feistel shuffle, create-follow-block probes; six challenges |
| [SD-39](SD-39-ride-matching/SD-39_Ride_Matching_Reference_Design.md) | Nearby drivers & ride matching, Staff bar | `SD-39-ride-matching/` | Re-cut 2026-12-01 as the **derivation-first pilot** (issue #18): estimates as causal chains, the API derived from journeys field by field, the data model column by column, two runner-ups deep-dived before the pick; an in-memory H3 index per city as soft state, one matcher per city with fenced conditional claims, offer and heartbeat leases, k-rings with hot-cell splits, a 2 s min-cost batch on road ETA, probe trips and per-pod conservation; six challenges |
| [SD-21](SD-21-data-warehouse/SD-21_Data_Warehouse_Reference_Design.md) | Data warehouse / batch analytics platform, Staff bar | `SD-21-data-warehouse/` | New 2026-12-05 in the **derivation-first** format: CDC into immutable raw Parquet, a data-aware DAG of per-day builds with pinned inputs, write-audit-publish on Iceberg branches (late beats wrong), contracts at ingest, first-class backfills, a plan-time scan guard, completeness watermarks and a projected-finish page; the alternate is one columnar database with dbt below ~0.75 TB a day. Theory: [16](../theory/16-columnar-storage-and-table-formats.md) |
| [SD-97](SD-97-fleet-telemetry/SD-97_Fleet_Telemetry_Reference_Design.md) | Device telemetry & live location map, Staff bar | `SD-97-fleet-telemetry/` | Compact-cut companion, a combination of SD-03, SD-39 and SD-29: one log by vehicle, two views, lanes, cell subscriptions, a history laid out for replay |
| [SD-98](SD-98-replay-platform/SD-98_Replay_Platform_Reference_Design.md) | Reproducible replay & regression-gate platform, Staff bar | `SD-98-replay-platform/` | The written companion to the compact-cut video: pinned manifests, a deterministic harness, Merkle stage keys and a content-addressed cache, Kueue quotas, open against closed loop, paired-interval gates, a gate auditor; six deep dives |
| [SD-82](SD-82-credit-decisioning/SD-82_Credit_Decisioning_Reference_Design.md) | Instant credit at the point of sale, Staff bar | `SD-82-credit-decisioning/` | The written companion to the reference-solution video: components and technologies (PostgreSQL, etcd, Redis Cluster, ristretto, Kafka, Flink, ClickHouse, each against named alternatives), eight deep dives (a slow bureau, a bureau down for everyone, a dropped phone, funding after booking, explaining a decline later, a new model, the identity vault, observability), the missing-data policy table, the decision record and replay, champion and challenger, a one-page cheat card |
| [SD-95](SD-95-loan-servicing/SD-95_Loan_Servicing_Reference_Design.md) | Instalment loan servicing, Staff bar | `SD-95-loan-servicing/` | The written companion to the reference-solution video: double entry with a balance projection, UNKNOWN and RETURNED payment states, the rail budget on the 1st, refunds mid-loan, three-way reconciliation, build cost, a one-page cheat card |
| [SD-99](SD-99-webhook-delivery/SD-99_Webhook_Delivery_Reference_Design.md) | Outbound webhooks and partner event delivery, Staff bar with the EM layer | `SD-99-webhook-delivery/` | The written companion to the reference-solution video: an outbox, a queue per endpoint as rows claimed under a cap, full jitter with a breaker and a ramp, signing and egress control, versioned public events and the team seams that own them, buy against build, a one-page cheat card |
| [SD-59](SD-59-team-decomposition/SD-59_Team_Decomposition_Reference_Design.md) | Multi-team decomposition and API contracts, Principal / senior EM bar | `SD-59-team-decomposition/` | The written companion to the reference-solution video (compact cut, 2026-11-25 format): domain seams against layers, versioned contracts with consumer-driven tests, one owner per shared thing, an end-to-end skeleton by week four, split-health indicators. GitHub Markdown only; its SVGs were drawn by the retired PlantUML pipeline (re-cut pending). |
| [SD-77](SD-77-card-authorisation/SD-77_Card_Authorisation_Reference_Design.md) | Card authorisation & issuer processing, Staff bar | `SD-77-card-authorisation/` | Re-cut 2026-12-10 as **derivation-first** (generated from the video sources): holds not debits, one conditional write per network reference with tombstones for early reversals (a Redis lock and a per-account Kafka writer as runner-ups), a 300 ms budget with a model cut-off and a signed fail table, inline burst counters and an outbox decision log, stand-in advices as facts, clearing match by reference then fuzzy, decision SLIs and staged rule versions |

Rebuild a solution in the current format (issue #5: six chapters, C4 from one `workspace.dsl` via `c4-diagrams@dev-standards`, the Markdown design
generated from the video sources; no PDF):

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-03           # every gate, about 1 s: layout, Markdown, publish data
python3 .claude/skills/reference-solution/scripts/ref_solution.py batch SD-03 SD-25      # the narrated MP4s + .srt/.vtt (local only); or --all-ready
```

Solutions not yet re-cut keep their committed Markdown and SVGs; their old build scripts (PlantUML, booklet PDFs) were removed on
2026-11-28 and they are rebuilt only by re-cutting them in the new format (`/reference-solution SD-NN`).

For a guide in the *style* of the URL-shortener and notification-platform reference interviews (cover
band, coloured callouts, hand-drawn SVG diagrams), use the HTML kit in [`../pdf-kit/`](../pdf-kit/README.md).

**In a practice session** (`CLAUDE.md` §16) the coach reads these one stage at a time and scaffolds
from them. In a certifying session they stay closed until the debrief.

## Coming next

The next solutions in the queue, by how often they're asked: SD-20
distributed cache · SD-18 file sync ·
SD-42 LLM inference serving · SD-55 design review (inverted) · SD-58 SLO design. Contributions
welcome — follow this layout ([CONTRIBUTING](../CONTRIBUTING.md)).
