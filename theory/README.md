# Theory — the building blocks under every round

Eighteen short chapters covering what system-design interviews actually test. They are written for the
moment an interviewer asks *"why?"* or *"what is that?"* — **mechanisms, trade-offs and the numbers
that change decisions**, not product tours. The [reference solutions](../solutions/README.md) link
into these pages instead of re-teaching.

| # | Chapter | Read it for |
|:-:|---|---|
| 1 | [The interview method](01-interview-method.md) | the twelve stages and their clock, what each proves, the four-sentence close |
| 2 | [Estimation](02-estimation.md) | the number kit, latency orders of magnitude, numbers that kill designs |
| 3 | [Storage & partitioning](03-partitioning-and-storage.md) | picking a store from the access pattern, partition keys, hot keys, indexes |
| 4 | [Replication & consistency](04-replication-and-consistency.md) | leaders, quorums, consensus, consistency models, CAP/PACELC, clocks, conflicts |
| 5 | [Caching](05-caching.md) | cache patterns, invalidation, stampedes, hot keys, hit-ratio economics |
| 6 | [Messaging & streams](06-messaging-and-streams.md) | queues vs logs, ordering, delivery semantics, the outbox, backpressure |
| 7 | [Correctness under failure](07-correctness-under-failure.md) | the unknown outcome, idempotency keys, state machines, sagas, reconciliation |
| 8 | [Reliability & operations](08-reliability-and-operations.md) | SLIs/SLOs, overload control, blast radius, observability, cost |
| 9 | [Real-time & connections](09-real-time-and-connections.md) | WebSockets vs push, the connection tier, reconnect storms, cursor sync |
| 10 | [Geospatial indexing](10-geospatial-indexing.md) | geohash vs S2 vs H3, hexagon cells and resolutions, k-rings, the in-memory location index |
| 11 | [Feeds and fan-out](11-feeds-and-fan-out.md) | push vs pull, the derived hybrid line, timelines as sorted sets of IDs, hydration, cursors |
| 12 | [Feature flags and config delivery](12-feature-flags-and-config-delivery.md) | local evaluation, sticky hash bucketing, versioned delta streams, static stability, guarded rollouts |
| 13 | [Short codes and redirects](13-short-codes-and-redirects.md) | base-62 code space, the key as the authority, counter ranges and keyed shuffles, 301 vs 302, hot keys, takedowns through every copy |
| 14 | [Local-first sync](14-local-first-sync.md) | the optimistic overlay and rebase, named mutations, one ordered feed and a cursor, partial replicas, revocation as eviction |
| 15 | [Stream processing and time](15-stream-processing-time.md) | bounded vs unbounded, Lambda vs Kappa vs one code run twice, event/server/processing time, clamping, watermarks and firings, exactly-once precisely |
| 16 | [Columnar storage and table formats](16-columnar-storage-and-table-formats.md) | rows vs columns, Parquet row groups and min/max pruning, partitions, small files, Iceberg snapshots and the catalog swap, write-audit-publish, reproducible backfills, completeness watermarks |
| 17 | [Card authorisation lifecycle](17-card-authorisation-lifecycle.md) | the parties, authorisation vs clearing vs settlement, holds and available balance, ISO 8583 message types, incrementals, reversals and advices, stand-in, the deadline as a budget with a fail table, fraud signals at two speeds |
| 18 | [Double-entry ledgers and payments](18-double-entry-ledgers-and-payments.md) | why a mutable balance column fails, zero-sum journal postings, integer minor units, the payment lifecycle across time, payment vs attempt, gateway vs direct processor break-even |

## Concept → where it is decisive

| Concept | Chapter | Decisive in |
|---|---|---|
| One aggregation run twice, event time clamped, watermarks, dedup by a source-minted ID | 15, 6, 7 | [SD-03 Ad click aggregation](../solutions/SD-03-ad-click-aggregation/SD-03_Ad_Click_Aggregation_Reference_Design.md) |
| Fan-out on write vs read, the hybrid line, timelines as sorted sets | 11, 5, 6 | [SD-08 News feed](../solutions/SD-08-news-feed/SD-08_News_Feed_Reference_Design.md) |
| Flags evaluated in process, delivered as versioned deltas, a kill faster than any cache | 12, 9, 8 | [SD-26 Feature flags](../solutions/SD-26-feature-flags/SD-26_Feature_Flags_Reference_Design.md) |
| Query-shaped replicas, mutations rebased on the server's order, access as data evicted by scope | 14, 9, 6 | [SD-102 Object sync engine](../solutions/SD-102-object-sync-engine/SD-102_Object_Sync_Engine_Reference_Design.md) |
| Store-before-deliver, cursors, sequence numbers | 6, 9 | [SD-09 Chat](../solutions/SD-09-chat-messaging.md) |
| Quorums, consensus, PACELC, conflict resolution | 4 | [SD-15 Distributed KV store](../solutions/SD-15-distributed-kv-store.md) |
| Token bucket, local vs shared state, fail-open | 8 | [SD-25 Rate limiter](../solutions/SD-25-rate-limiter/SD-25_Rate_Limiter_Reference_Design.md) |
| Code space, the PK as authority, keyed shuffles, 301 vs 302, takedown budgets | 13, 5 | [SD-96 URL shortener](../solutions/SD-96-url-shortener/SD-96_URL_Shortener_Reference_Design.md) |
| Static stability, versioned config push, kill switches | 8 | [SD-26 Feature flags](../solutions/SD-26-feature-flags/SD-26_Feature_Flags_Reference_Design.md) |
| Idempotency keys, sagas, double entry, reconciliation | 18, 7 | [SD-44 Payments & ledger](../solutions/SD-44-payments-ledger/SD-44_Payments_Ledger_Reference_Design.md) |
| Holds not debits, one effect per network reference, stand-in advices, clearing match | 17, 7, 8 | [SD-77 Card authorisation](../solutions/SD-77-card-authorisation/SD-77_Card_Authorisation_Reference_Design.md) |
| H3 cells, k-rings, hot-cell splits, fenced claims | 10, 4 | [SD-39 Ride matching](../solutions/SD-39-ride-matching/SD-39_Ride_Matching_Reference_Design.md) |

## How to study with it

1. **Before a first round**, read chapters 1 and 2 — the method and the numbers are worth more than
   any single technology.
2. **After a round**, the report names your weakest dimension; read the chapter that covers it, not the
   model answer to the question you just did.
3. **Before a loop**, re-read the *Traps* at the end of each chapter — they are the claims that break
   under a follow-up question.

**Video course.** [`video/`](video/README.md) is a twenty-four-part narrated course that takes the
concepts behind these chapters to Staff depth (parts 18 to 24 follow chapters 10 to 16); its `INDEX.md` maps each concept to a part and a timestamp.
