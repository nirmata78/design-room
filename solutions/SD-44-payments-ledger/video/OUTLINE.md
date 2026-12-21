# SD-44 · Payment processing & double-entry ledger — reference-solution outline (six-chapter, C4-first format)

Format: derivation-first (GUIDELINES 2026-12-01) · Target level: staff (EM layer in challenge 6 push and recap) ·
Target length: 85–105 min (60–120 typical, hard limit 300) · Words: ~10,000–12,500 · 6 challenges, 2 runner-ups on the crux.
Worked example: `solutions/SD-39-ride-matching/video/OUTLINE.md` and `solutions/SD-77-card-authorisation/video/OUTLINE.md`.
Format: `.claude/skills/reference-solution/GUIDELINES.md` (§3.3–§3.7, §4.2). Every number is illustrative. Generic content only;
not legal, accounting or compliance advice. Re-cut of the 2026-11-22 ten-chapter version (git keeps history).

## Thesis and hook

- **Thesis** (one sentence, key-line voice): *Exactly-once does not exist across a network boundary. So the design is at-least-once
  delivery, one effect per intent, a state for not knowing yet, and a reconciliation that finds what the rest missed, on an
  append-only double-entry journal.*
- **Hook** (figure `hook`): One $50 payment across three moments — at `14:00:00` the bank call times out with a 2 s answer due,
  at `14:00:05` the client retries twice concurrently, and on Day 14 a chargeback arrives when history cannot be edited.
  *The truth about a payment arrives over months; the answer is due in two seconds.*

## Scale line (GUIDELINES §3.1)

Volume per month: **9 billion payments/month** (~290 M/day, ~3,300/s average), **50 currencies** · Total over the retention
period: **7 years** of immutable entries (~2.9 × 10¹² entries at ~4 entries per payment lifecycle) · Peak and its cause:
**10,000 payments/s** on a sale-day evening, with one large marketplace merchant taking **5,000 writes/s**.
(Every number below starts from one of these.)

## 1 · Prompt, clarifying Q&A and C4 context

- **Before you watch** (GUIDELINES §3.7): assumed: C4 diagrams, SQL transactions and unique constraints, write-ahead logs and
  Kafka basics, HTTP retries, envelope arithmetic · explained here: double-entry bookkeeping and the payment lifecycle
  (authorise, capture, void, settle, refund, chargeback, balanced journal entries, integer minor units) — 3 primer slides at the
  end of chapter 1; deeper in `theory/18-double-entry-ledgers-and-payments.md` and `theory/07-correctness-under-failure.md`.
- **What this question grades** (weak · strong):
  - Requirements: "charge the card and save it" · what must never happen in priority order; how external banks time out and diverge.
  - Correctness: mutable `balance` column, floats, "retries are safe" · append-only double-entry journal, minor units, insert-first idempotency keys.
  - Trade-offs: "a distributed transaction with the bank" · why 2PC is unavailable across boundaries; `UNKNOWN` state and gateway vs direct break-even.
  - Depth: "retry with backoff" · timeout walk, unique-constraint race, WAL outbox, merchant partition key, hot-account projection.
  - Operations: HTTP uptime and CPU · `UNKNOWN` count and age, WAL slot lag, zero-sum check, unmatched settlement breaks with owners.
- **Clarifying questions** (6):
  1. Volume & currencies? → 9 B/month, 10,000/s peak, one merchant at 5,000/s, 50 currencies (same-currency payments; no FX engine). Moves sharding and hot-account design.
  2. Latency? → Authorisation decision inside 2 s p99; external processors take ~0.5–1.5 s and sometimes time out or go down. Moves latency budget and async boundary.
  3. Who moves the money — gateway or direct processor? → Candidate's call, justify with numbers. Moves adapter architecture and chapter 5 crossover (~$10 M/month).
  4. Consistency & auditability? → Ledger must always balance (zero-sum, no exceptions); every balance explainable from immutable records for 7 years. Moves append-only journal and cold archive.
  5. Refunds, partial refunds, chargebacks? → Yes, all three, arriving days to months later. Moves immutable adjusting entries and remaining-refundable invariant.
  6. Client retries & priority order? → Clients retry freely with an idempotency key; priority: zero double charges > ledger always balances > 2 s answer or explicit pending. Moves idempotency contract and `UNKNOWN` state.
- **FR1** Pay: authorise and capture (or void) a payment, returning the stored result on retry · **FR2** Adjust: full/partial
  refunds and late chargebacks as new balanced entries · **FR3** Notify: deliver payment state changes reliably via signed
  webhooks · **FR4** Reconcile: match daily processor settlement files against ledger expectations and surface owned breaks ·
  **FR5** Explain: query an account's balance and immutable entry history for 7-year audit.
- **NFRs** (initial targets): 0 double charges · ledger always sums to zero at commit · p99 ≤ 2 s synchronous answer (or explicit
  `UNKNOWN`) · 99 % of `UNKNOWN` outcomes resolved within 15 min · 99.99 % payment-path availability · 7-year immutable retention ·
  reconciliation breaks owned within 1 business day.
- **Properties**: safety `S1-no-double-charge`, `S2-ledger-always-balances`, `S3-no-lost-event`; liveness
  `L1-answer-within-deadline`, `L2-every-unknown-resolves`.
- **IN**: authorise, capture, void, full/partial refunds, chargebacks, idempotency, double-entry ledger, outbox & webhooks,
  inquiry job, daily reconciliation, 50 currencies (minor units).
  **OUT**: raw card PAN storage / PCI vault (tokenised at edge), fraud ML scoring, FX conversion, merchant KYC/onboarding, bank
  payout disbursement rails.
- **C4 context (L1)** (`c4-context`): Merchant app → Payments & ledger `[HTTPS]` (sync pay, refund, query); Payments & ledger →
  Merchant app `[Webhook]` (async notifications); Payments & ledger → Card processors `[HTTPS]` (sync auth, capture, inquire) and
  `[SFTP]` (daily batch settlement files); Finance ops → Payments & ledger `[HTTPS]` (break queue, adjustments, audit).
- **Background primer** (`Background · Double-entry ledger 1 of 3` .. `3 of 3`):
  1. `primer-de`: Double-entry in one picture ($100 capture + $3 fee → 3 balanced legs summing to 0, integer minor units, derived balance).
  2. `primer-life`: One payment across time (authorise → capture → next-day settlement → days-later refund / 90-day chargeback as new entries).
  3. Vocabulary table (account, journal entry, posting, minor units, attempt reference, settlement file, break) with *where used*.
  Public sources named aloud: double-entry bookkeeping principles, Stripe public engineering posts on idempotency and ledgers,
  TigerBeetle and Modern Treasury public ledger design notes.
- **The core is four things**: one effect per intent, an explicit state for unknown outcomes, an append-only double-entry journal
  keyed by merchant, and daily reconciliation that proves our books match the bank's.

## 2 · Back-of-the-envelope — the causal chain (GUIDELINES §3.3)

| Ref | Number | From (scale line) | Arithmetic | Threshold (labelled) | Naive design and how it breaks | Forces | Used in |
|---|---|---|---|---|---|---|---|
| E-writes | 40,000 journal entries/s (10,000 commits/s) | peak | 10,000 payments/s × 4 entries per payment | one PostgreSQL primary: ~1,200 durable multi-row commits/s with sync standby (illustrative) | single primary saturates at ~12 % of peak; commits queue past 2 s | 64 logical partitions on ~10 primaries, keyed by `merchant_id` | V1, C4, ch5 |
| E-hot | 5,000 writes/s on one merchant; ~300 retries/s (`contention`) | peak | one marketplace at 5,000/s; 3 % retry rate = 300/s (~15/s concurrent within 50 ms) | one updated `balance` row lock: ~1.5 ms → ~670 updates/s max (illustrative); `S1` allows 0 races | `UPDATE account SET balance = ...` stalls at 7.5× capacity; check-then-insert double-charges | append-only journal + async balance projector; unique insert-first idempotency key | C1, C2, C4, R2 |
| E-unknown | 10 unknown outcomes/s (~290,000/day) | peak, monthly | 10,000/s × 0.1 % processor timeout = 10/s; 290 M/day × 0.1 % = 290 k/day | human ops handles tens/hour; `L2` target 99 % resolved in 15 min | treating timeouts as declines double-charges up to 290 k/day; manual triage falls months behind | durable attempt row before call + `UNKNOWN` state + automated inquiry job | C1, R1, C6 |
| E-budget | 2,000 ms latency budget, derived (`budget`) | NFR | 2,000 ms − 1,500 ms processor p99 = 500 ms; ours: 10 edge + 15 pre-commit + 50 adapter + 15 post-commit = 90 ms; 410 ms spare | 2,000 ms client deadline (initial target) | sync webhooks, sync balance sum, or sync Kafka acks breach 2 s and trigger client retry storms | two tiny single-partition commits around one bounded processor call; webhooks & balances async | V1, C1, C3 |
| E-storage | 580 TB entries (7 yr); 600 GB keys (7 d) | monthly, retention | 290 M/day × 4 × 2,555 d ≈ 2.9 × 10¹² × 200 B ≈ 580 TB; keys: 290 M × 7 × 300 B ≈ 600 GB | practical hot B-tree index per primary: ~2–4 TB (illustrative) | keeping 7 years and unbounded keys in live primaries bloats indexes and stalls vacuum | 90-day hot time-partitions + S3 Parquet 7-year archive; 7-day TTL on idempotency keys | V1, C2, C5 |
| E-recon | 290 M settlement lines/day (~58 GB/day) | monthly | 9 B ÷ 31 ≈ 290 M/day × 200 B ≈ 58 GB/day; at 1 M lines/s ≈ 5 min | daily close SLA: breaks owned within 1 business day (initial target) | joining 290 M lines inside live PostgreSQL locks the ledger; amount+time match collides | offline Spark batch join by `attempt_ref` against ledger expectations; owned break queue | C5, C6 |
| E-gateway | ~$10 M/month gateway break-even | monthly | ~$80 k/mo direct team & PCI ÷ 0.7 % blended gateway premium ≈ $11.4 M/mo (~$10 M/mo) | 9 B/mo × $30 avg ≈ $270 B/mo vs $10 M/mo crossover (illustrative) | gateway-only at our volume burns hundreds of millions/yr; direct at startup delays launch 6 mo | direct processor adapters behind one canonical port (gateway as another adapter); chapter 5 crossover | V1, ch5 |

Budget bar (`budget.svg`): 10 edge/auth · 15 pre-commit · 1,500 processor p99 · 50 adapter/net · 15 post-commit · 410 spare = 2,000 ms.
Summary table: the 7 numbers in compact `number · arithmetic · decision` form for the recap sheet.

## 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5)

### 3.1 Journeys → API (one journey per core FR)

| Journey (FR) | Actor steps (what is known at each) | Endpoint and why (NFR or number) | Fields, each with its tag | Cut aloud |
|---|---|---|---|---|
| FR1 Pay | Merchant knows order, merchant ID, minor amount, currency, payment token, client idempotency key | `POST /v1/payments` sync HTTPS (2 s budget; `200`/`201` final or `202` pending) | `Idempotency-Key` S1 · `merchant_id` FR1 · `amount_minor`, `currency` S2 · `payment_token` FR1 · `capture_mode` FR1 → `payment_id` FR1 · `status` L1 · `created_at` audit | raw card PAN/CVV, float `amount`, client-supplied `balance` |
| FR2 Adjust | Merchant knows original `payment_id`, partial or full minor amount, reason, new idempotency key | `POST /v1/payments/{id}/refunds` sync HTTPS | `Idempotency-Key` S1 · `amount_minor` S2 · `reason` audit → `refund_id` FR2 · `txn_id` ledger · `remaining_minor` S2 | editing/deleting the original capture |
| FR3 Notify | System commits state change; merchant needs signed event with dedup ID | `POST <merchant_webhook_url>` async (outbox, never on 2 s path) | `event_id` S3 · `payment_id` FR3 · `event_type` FR3 · `occurred_at` audit | synchronous webhook wait |
| FR4 Reconcile | Processor uploads daily SFTP file; Finance ops reviews breaks & posts adjustments | Daily SFTP batch + `POST /v1/adjustments` (C5 delta) | `attempt_ref` recon · `settled_minor` recon · `fee_minor` recon | matching by amount + timestamp alone |
| FR5 Explain | Merchant or auditor queries account balance and immutable entry history | `GET /v1/accounts/{id}/entries` paginated HTTPS | `account_id` FR5 · `cursor`, `limit` FR5 → `entries[]` S2 · `balance_minor`, `as_of_entry_id` FR5 | mutable balance write endpoint |

| Field | Needed by (FR / property / consumer) | Introduced in (3.1 / challenge n, NEW) |
|---|---|---|
| `Idempotency-Key`, `merchant_id`, `amount_minor`, `currency`, `payment_token`, `capture_mode` | FR1, S1, S2 | 3.1 |
| `attempt_ref`, `202 Accepted` with `status: "UNKNOWN"`, `GET /v1/payments/{id}` | L1, L2, recon | challenge 1, NEW |
| `409 Conflict` (`Retry-After`), `422 Unprocessable` (hash mismatch), `Idempotency-Replayed` | S1 | challenge 2, NEW |
| `X-Webhook-Signature` (HMAC + timestamp), `event_id` dedup contract | S3, webhooks | challenge 3, NEW |
| `POST /v1/adjustments` (`original_txn_id`, `reason_code`, `break_id`) | FR2, FR4, S2, audit | challenge 5, NEW |

Closing slide: table of all interfaces (FR1–FR5).

### 3.2 Entities and names

Conceptual (Chen `erd-concept.svg`): `MERCHANT` owns `ACCOUNT`; `PAYMENT` posts `JOURNAL_TXN`; `JOURNAL_TXN` contains `JOURNAL_ENTRY` (2..N, sum = 0); `JOURNAL_ENTRY` touches `ACCOUNT`; `PAYMENT` makes `ATTEMPT`; `SETTLEMENT_LINE` matches `ATTEMPT`.
Protected cardinality: one `PAYMENT` intent → at most one captured `ATTEMPT`, and every `JOURNAL_TXN` has `SUM(signed_minor) = 0`.
Naming and boundaries:
- **Payment vs Attempt**: business intent (one per checkout) vs one external call to a processor (1..N attempts, each with its own `attempt_ref`).
- **Journal Entry vs Account Balance**: immutable append-only source of truth vs derived asynchronous read projection.
- **Account vs Merchant (partition key)**: an account is a row (~100 B), not a partition; partitioning by `merchant_id` keeps every 3-account capture in one single-partition transaction and handles 1 million one-time accounts effortlessly.

### 3.3 Physical model, column group by column group

Stages (`ERD(stages=…)`): `3a 3b C1 C2 C3 C4 C5 C6`.

| Step | Slide / figure | Adds (≤ 3 columns or one table) | Because (use case, transition, idempotency rule, failure) |
|---|---|---|---|
| 3a | `erd-3a` | `payment` (`payment_id`, `merchant_id`, `amount_minor`, `currency`, `state`) · `account` (`account_id`, `merchant_id`, `type`, `currency`) | FR1, FR5: merchant-partitioned core identity and minor-unit amounts |
| 3b | `erd-3b` | `journal_txn` (`txn_id`, `merchant_id`, `payment_id`, `kind`, `created_at`) · `journal_entry` (`entry_id`, `txn_id`, `account_id`, `signed_minor`) | S2: immutable double-entry postings, deferred zero-sum check at commit |
| C1 | `erd-c1` | `payment_attempt` (`attempt_ref`, `payment_id`, `processor`, `state`, `next_inquire_at`) · `payment.version` | S1, L2: durable attempt before external call, conditional transitions, `UNKNOWN` inquiry |
| C2 | `erd-c2` | `idempotency_key` (`merchant_id`, `idem_key`, `request_hash`, `state`, `response_body`, `expires_at`) | S1: unique insert-first gate, 409/422/replay, 7-day TTL |
| C3 | `erd-c3` | `outbox_event` (`event_id`, `merchant_id`, `payment_id`, `event_type`, `payload`) | S3: atomic event persistence in payment transaction, WAL CDC |
| C4 | `erd-c4` | `account_balance` (`account_id`, `merchant_id`, `available_minor`, `as_of_entry_id`) | L1: async balance projection off the hot capture path |
| C5 | `erd-c5` | `recon_break` (`break_id`, `attempt_ref`, `break_type`, `ledger_minor`, `bank_minor`, `owner`, `status`) · `payment_attempt.settled_at` | FR4, L2: line-by-line settlement match and owned exceptions |
| C6 | `erd-c6` | `payment_attempt.resolved_at` · `recon_break.sla_due_at` | Observability SLIs: `UNKNOWN` resolution age and break aging |

Lifecycle (`state-payment-v1.svg`): `CREATED` → `AUTHORIZED` → `CAPTURED` → `REFUNDED` (partial/full); `AUTHORIZED` → `VOIDED`; `CREATED` → `DECLINED`. `UNKNOWN` and `DISPUTED` arrive in challenges 1 and 5 (`state-payment.svg`).

## 4 · The design, driven by challenges

**V1** (`v1`): Merchant app → Payment service (Go) → Ledger database (PostgreSQL 16, 64 partitions by merchant) & Processor adapter (Go) → Card processors. Already correct on the core ledger model: append-only double-entry postings partitioned by `merchant_id` (no mutable balance on the payment table, no floats). Happy-path flow `flow-v1`. Tech cards shown with V1: `runtime` (Go vs Java 21+ virtual threads, Spring WebFlux, Python, Rust) and `payments-db` (PostgreSQL by merchant vs by account, TigerBeetle, KV/log + partition-key table).

### Challenges

#### Challenge 1 · The bank timed out — now what?   (crux, race)
- **Question**: *"You call the bank. It times out. You do not know whether the customer was charged. Walk me through the next ten minutes and the next ten days."*
- **Case**: `seq-c1-timeout` (P-4401, $50, timeout at 1,500 ms; naive retry charges $100).
- **Break**: `v1-break` (`pay` and `adp` marked BREAKS).
- **Options matrix**: 5 options — A. Distributed 2PC across DB and bank (impossible); B. Blind retry with backoff (double-charges); C. **Runner-up R1**: Fail over to backup processor on timeout (`ru-failover`); D. **Runner-up R2**: Hold a Redis lock and retry in-request (`ru-lock`); E. Durable attempt reference + `UNKNOWN` state + async inquiry job (to be earned).
- **Runner-ups**: R1 (`ru-failover`, `seq-ru1-how`, `seq-ru1-breaks`, `E-unknown`) and R2 (`ru-lock`, `seq-ru2-how`, `seq-ru2-breaks`, `E-budget`).
- **Mechanism (M1)**: Durable `payment_attempt` committed BEFORE the network call + `UNKNOWN` state via conditional update + async inquiry/reversal by `attempt_ref` (protects `S1-no-double-charge`, `L2-every-unknown-resolves`).
- **Fix**: Show `comp-pay` whole once, zoom `pay-c1-fix` (`fsm`, `pcli`, `cb`), **V2 (`v2`)** adds `inq` (Inquiry job), protocol `seq-c1-fix`, pseudocode, lifecycle with `UNKNOWN` (`state-payment.svg`), ERD delta `erd-c1`, API delta (`202` + `UNKNOWN` + `GET`), tech card `adapter` (direct processor vs gateway break-even, 3 error classes). Rejected: treating a timeout as a decline.
- **Push**: *"Processor A is down for 20 minutes — inquiry calls time out too, and your circuit breaker opens."* → Second fix: breaker routes NEW payments to Processor B, never fails over existing `UNKNOWN` attempts; inquiry backs off up to 24 h then hands off to daily settlement reconciliation.
- **If asked, I'd say** + bridge to Challenge 2.

#### Challenge 2 · Three retries at once — and a fourth with a different amount
- **Question**: *"The client retries the same payment three times concurrently with the same idempotency key — and once with a different amount. What happens?"*
- **Case**: `seq-c2-retries` (3 concurrent requests with `K-9`, plus `K-9` with `$75`).
- **Break**: `zoom` on `pay-c2-break` (`idem` + `db`: check-then-insert race).
- **Mechanism (M2)**: Unique-constraint insert-first idempotency row with SHA-256 request fingerprint in the same merchant partition (protects `S1-no-double-charge`).
- **Fix**: `zoom` on `pay-c2-fix` (`idem`, `fsm`), protocol `seq-c2-fix`, pseudocode (`INSERT ... ON CONFLICT DO NOTHING`, `409 Retry-After` if `IN_PROGRESS`, replay stored response if `COMPLETED`, `422` on hash mismatch), ERD delta `erd-c2`, API delta (`409`/`422`/`Idempotency-Replayed`). Rejected: check, then insert.
- **Push**: *"The pod crashes after inserting `IN_PROGRESS`, before calling the processor — or the client retries on day 8 after the key expires."* → Second fix: `IN_PROGRESS` lease expiry routes recovery through `payment_attempt` (if never sent → fail cleanly; if sent → inquire); 7-day TTL contract documented + order-ID natural uniqueness where merchants supply it.
- **If asked, I'd say** + bridge to Challenge 3.

#### Challenge 3 · A crash between the ledger and the event
- **Question**: *"Your service crashes right between committing the ledger entry and publishing the webhook event. What is the state?"*
- **Case**: `seq-c3-crash` (capture commits, pod crashes before Kafka produce → merchant never ships order).
- **Break**: `zoom` on `pay-c3-break` (`jpost`, `obx`: dual write is not atomic).
- **Mechanism (M3)**: Transactional outbox committed with the journal, tailed from PostgreSQL WAL by Debezium into Kafka, delivered by Webhook sender (protects `S3-no-lost-event`, `L1-answer-within-deadline`).
- **Fix**: **V3 (`v3`)** adds `log` (Outbox & event log: Debezium + Kafka) and `wh` (Webhook sender), `zoom` `pay-c3-fix`, protocol `seq-c3-fix`, ERD delta `erd-c3`, API delta (webhook `event_id` + HMAC signature), tech card `outbox-log` (Debezium vs polling `<1,000/s`, custom pgoutput, DMS/Datastream, `LISTEN/NOTIFY`). Rejected: publish to Kafka after the commit.
- **Push**: *"Debezium stalls for 4 hours — your PostgreSQL replication slot retains 200 GB of WAL and threatens to fill disk."* → Second fix: `max_slot_wal_keep_size` cap + slot-lag alert; drop slot and fall back to indexed outbox polling until caught up; webhook consumers dedup by `event_id`.
- **If asked, I'd say** + bridge to Challenge 4.

#### Challenge 4 · The hot merchant, and a million one-time accounts
- **Question**: *"One marketplace merchant hits 5,000 captures a second during a flash sale — and also creates a million one-time escrow accounts. Does your ledger hold?"*
- **Case**: `seq-c4-hot` (5,000/s hitting one `merchant.balance` row against ~670/s row-lock ceiling).
- **Break**: `v3-break` (`db` marked BREAKS).
- **Mechanism (M4)**: Append-only journal writes on the hot path + asynchronous balance projector from Kafka + merchant-keyed partitioning where accounts are rows (protects `S2-ledger-always-balances`, `L1-answer-within-deadline`).
- **Fix**: **V4 (`v4`)** adds `proj` (Balance projector, Go), partition-key comparison table (`account` vs `payment` vs `merchant` vs `time` + 1 M accounts ≈ 100 MB rows), ERD delta `erd-c4` (`account_balance` with `as_of_entry_id`). Rejected: updating one balance row per payment.
- **Push**: *"What when a merchant needs synchronous available-balance checks at 5,000/s — or total ledger volume outgrows PostgreSQL primaries?"* → Second fix: sharded sub-accounts (N hot buckets summed on read) for synchronous spend checks, and **TigerBeetle** as the ledger-core upgrade past PostgreSQL primaries (strict serialisability, batched 128-byte transfers, keeping PostgreSQL for state/keys/outbox).
- **If asked, I'd say** + bridge to Challenge 5.

#### Challenge 5 · 999,998 against 1,000,000
- **Question**: *"The bank's daily settlement file says 999,998 dollars and your ledger says 1,000,000. What now?"*
- **Case**: `seq-c5-mismatch` (daily totals hide offsetting errors and cannot locate the 2 missing lines in 290 M rows).
- **Break**: Show `comp-rec` whole once, `zoom` `rec-c5-break` (`match`, `brk`).
- **Mechanism (M5)**: Expectation-based line-by-line reconciliation by `attempt_ref` + owned break workflow + immutable adjusting entries (protects `S2-ledger-always-balances`, `L2-every-unknown-resolves`).
- **Fix**: **V5 (`v5`)** adds `rec` (Reconciliation, Spark) + `fin` (Finance ops), `zoom` `rec-c5-fix`, protocol `seq-c5-fix` (raw file immutable → expectations → Spark join → 4 break types: missing at processor, missing in ledger, amount differs, duplicate), ERD delta `erd-c5`, API delta (`POST /v1/adjustments`), tech card `reconciliation`. Rejected: matching on amount and time alone / comparing totals.
- **Push (Curveball)**: *"A bad release double-posted 40,000 entries last night — and some merchants were already paid out."* → Second fix: never `UPDATE` or `DELETE`; halt payout sweep, post deterministic reversing transactions (`kind='REVERSAL'`) linked to original `txn_id`s, record negative receivable to offset next payout, notify affected merchants with full audit trail.
- **If asked, I'd say** + bridge to Challenge 6.

#### Challenge 6 · How would you know it is broken before finance does?   (observability, always last)
- **Question**: *"HTTP 5xx is zero and latency is 180 ms, yet money is silently drifting. How do you know at 3 a.m. before finance calls?"*
- **Case**: `seq-c6-silent` (processor adapter misclassifies a decline code as `UNKNOWN` + Debezium stalls; infra dashboards stay green).
- **Break**: `v5-break` (`pay`, `log`, `rec` marked BREAKS).
- **Mechanism (M6)**: Business-invariant SLIs (`UNKNOWN` count & age, WAL slot lag, unmatched break rate & age, zero-sum ledger invariant, approval rate by processor/MCC) + synthetic $0.01 canary probe (protects `S2-ledger-always-balances`, `L2-every-unknown-resolves`).
- **Fix**: `v5-fix` (`pay`, `log`, `rec` fixed), symptom-pair diagnosis table (6 pairs), ERD delta `erd-c6` (`resolved_at`, `sla_due_at`), synthetic probe. Rejected: alerting on HTTP error rate alone.
- **Push (EM layer)**: *"Payments are failing at 3 a.m. — what is your runbook, how do you split this across three teams, and what are the one-way doors?"* → Second fix: 3-step incident runbook (breaker/processor check → DB locks/WAL slot → never retry unknowns); 3 team seams (Payments Core, Ledger Platform, Reconciliation & Finance Ops); two one-way doors (immutable ledger schema and external idempotency contract).
- **If asked, I'd say**.

### Runner-ups (GUIDELINES §4.2: the crux, ≤ 2 per challenge)

| Id | Challenge | Rival | Whiteboard view (`from` + `runner_up`) | How it works (`how_seq`) | Where it breaks (`breaks_seq`) | Number (`number_ref`) | The pick keeps / adds |
|---|---|---|---|---|---|---|---|
| R1 | 1 | Fail over to a backup processor on timeout | `ru-failover` (`board` with Backup processor) | `seq-ru1-how` | `seq-ru1-breaks` | E-unknown | keeps multi-processor adapters behind one port; adds never fail over an ambiguous attempt — only definite pre-send/decline errors |
| R2 | 1 | Hold a Redis lock and retry synchronously in-request | `ru-lock` (`board2` with Lock store) | `seq-ru2-how` | `seq-ru2-breaks` | E-budget | keeps one attempt reference per intent; adds durable attempt row before call + `UNKNOWN` state + async inquiry outside the 2 s window |

## 5 · When you don't need all this

Simpler design (`alt`, ALTERNATE): **Payment gateway + one PostgreSQL primary (with sync standby) + polled outbox (`SELECT ... FOR UPDATE SKIP LOCKED`)**. No Kafka, no Debezium, no 64 partitions, no Spark cluster, no direct PCI certification.
What it gives up: ~0.7 % blended gateway fee above interchange, single-primary commit ceiling (~1,200 commits/s → ~300 payments/s), ~200 ms webhook polling lag, single gateway outage dependency.
Crossover from chapter 2 (`E-writes` and `E-gateway`): **below ~300 payments/s and ~$10 M/month card volume**, ship this — keeping the double-entry journal and idempotency key from day one because the schema is a one-way door.

## 6 · Recap

- Final container view `recap` (mechanism badges on all 8 containers)
- Badged component views: `recap-pay` (Payment service) and `recap-rec` (Reconciliation)
- Full physical ERD `erd-physical` (once, `reveal="none"`)
- Stack table from `stack.json` (5 rows)
- Common mistakes table (6 mistakes)
- Follow-ups (`followups()`): multi-currency & FX; payouts & rolling reserves; multi-PSP smart routing (SD-45); digital wallet P2P transfers (SD-46); PCI-DSS vaults & network tokenisation
- Closing thesis.

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported (master, `video: false`) | — | — |
| board, board2 | exported (`video: false`) | runner-up boards | — |
| v1, flow-v1, v1-break, v2, v3, v3-break, v4, v5, v5-break, v5-fix | containers | hide / new / flow / breaks / fix | ch4 |
| ru-failover, ru-lock | board, board2 | hide + runner_up | ch4.1 |
| comp-pay, comp-rec | exported | grouped steps | ch4.1, ch4.5 |
| pay-c1-fix, pay-c2-break, pay-c2-fix, pay-c3-break, pay-c3-fix | comp-pay | keep + breaks / fix | ch4.1–4.3 zooms |
| rec-c5-break, rec-c5-fix | comp-rec | keep + breaks / fix | ch4.5 zooms |
| recap, recap-pay, recap-rec | containers, comp-pay, comp-rec | badges | ch6 |
| alt | exported | alternate | ch5 |

## Canon check

| Point the standard treatments make | Covered where (slide) / dismissed why |
|---|---|
| Double-entry immutable journal, derived balances, minor units | primer, 3.2–3.3, V1, C4 |
| Client-supplied idempotency keys, stored result, hash mismatch (409/422), TTL | 3.1, E-hot, E-storage, C2 |
| Authorisation / capture / void / refund / chargeback state machine | primer, 3.3 (`state-payment-v1`), C1 (`state-payment`), C5 |
| Ambiguous timeout (`UNKNOWN` state + inquiry + reversal; no 2PC across bank) | E-unknown, C1 (crux + R1/R2) |
| Transactional outbox + WAL CDC (Debezium + Kafka) + webhook signing | C3 |
| Daily settlement reconciliation as permanent component + owned breaks | E-recon, C5 |
| Hot merchant contention + partition key (`merchant_id`) + 1 M one-time accounts | E-writes, E-hot, 3.2, C4 |
| Curveball: bad release double-posted 40k entries, some paid out | C5 push |
| Gateway vs direct processor break-even (~$10 M/mo) | Q&A, E-gateway, C1 tech card, ch5 |
| Runtime choice (Go vs Java virtual threads / WebFlux / Python / Rust) | V1 tech card |
| TigerBeetle as ledger-core upgrade | V1 tech card, C4 push |
| EM bar: SLIs, 3 a.m. runbook, 3 team seams, one-way doors | C6, C6 push |
| PCI-DSS raw PAN storage, fraud ML, FX conversion, KYC, payouts | dismissed aloud in ch1 scope; FX/payouts/PCI in ch6 follow-ups |

## Budget

Guidance, not caps: never cut a derivation step to save minutes.

| Chapter | Minutes | Words | Logical slides |
|---|---|---|---|
| 1 · Prompt + context (incl. primer) | 9–12 | ~1,450 | ~20 |
| 2 · Estimates (7 causal chains + bar + summary) | 10–13 | ~1,300 | ~10 |
| 3 · API + data (3.1 · 3.2 · 3.3) | 15–19 | ~1,750 | ~24 |
| 4 · Design + challenges (6 challenges + 2 runner-ups) | 48–60 | ~6,200 | ~96 |
| 5 · Alternate | 3–4 | ~350 | ~3 |
| 6 · Recap | 6–7 | ~750 | ~9 |
| **Total** | **91–115** | **~11,800** | **~162** |
